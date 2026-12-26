"""Offline study-document extraction. Only reads files; never opens Office apps."""
from pathlib import Path
import atexit, base64, html, io, os, queue, re, subprocess, tempfile, threading, zipfile
from xml.etree import ElementTree as ET
import pymupdf as pdf
from PIL import Image, ImageOps

_HOME = Path(__file__).resolve().parent
_OCR = _HOME / 'ocr.ps1'
_LIMIT = 1_500_000
_MEDIA = {'.jpg','.jpeg','.png','.bmp','.webp','.tif','.tiff','.gif'}
_guard = threading.RLock()
_worker = None
_output = None
pdf.TOOLS.mupdf_display_errors(False)
pdf.TOOLS.mupdf_display_warnings(False)

def _pump(proc, replies):
    try:
        for line in proc.stdout:
            replies.put(line.strip())
    finally:
        replies.put(None)

def close():
    global _worker, _output
    proc = _worker
    _worker = _output = None
    if proc is not None:
        try:
            proc.stdin.close()
            proc.wait(timeout=1)
        except Exception:
            try:
                proc.kill()
                proc.wait(timeout=2)
            except OSError:
                pass
        finally:
            proc.stdout.close()

atexit.register(close)

def _recognize(png):
    global _worker, _output
    if _worker is None or _worker.poll() is not None:
        close()
        # The script is fixed local source; filenames go through stdin, never PowerShell evaluation.
        exe = Path(os.environ['SystemRoot'])/'System32'/'WindowsPowerShell'/'v1.0'/'powershell.exe'
        _worker = subprocess.Popen(
            [str(exe), '-NoProfile', '-NonInteractive', '-Command', _OCR.read_text('utf-8-sig')],
            cwd=_HOME, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
            creationflags=subprocess.CREATE_NO_WINDOW)
        _output = queue.Queue()
        threading.Thread(target=_pump,args=(_worker,_output),daemon=True).start()
    with tempfile.TemporaryDirectory(prefix='yc-ocr-') as td:
        f = Path(td)/'page.png'
        f.write_bytes(png)
        try:
            _worker.stdin.write(base64.b64encode(str(f).encode('utf-8'))+b'\n')
            _worker.stdin.flush()
            result = _output.get(timeout=35)
            if result is None or result == b'ERROR':
                raise RuntimeError('OCR 识别失败')
            return base64.b64decode(result,validate=True).decode('utf-8')
        except (OSError, queue.Empty, ValueError, RuntimeError) as e:
            close()
            raise RuntimeError('本机文字识别暂不可用') from e

def _tidy(text):
    text = re.sub(r'[\x00-\x08\x0b\x0c\x0e-\x1f\u200b\ufeff\ufffd]', '', text)
    text = re.sub(r'\s+', ' ', text)
    return re.sub(r'(?<=[\u3400-\u9fff]) (?=[\u3400-\u9fff])', '', text).strip()

def _decode(b):
    encodings = ('utf-16','utf-8-sig','gb18030') if b.startswith((b'\xff\xfe',b'\xfe\xff')) else ('utf-8-sig','gb18030')
    for enc in encodings:
        try:
            return b.decode(enc)
        except UnicodeError:
            pass
    return b.decode('utf-8','replace')

def _filtered(rows):
    remain = _LIMIT
    for i, raw in rows:
        s = _tidy(raw[:120000])[:min(50000,remain)]
        if s:
            yield i, s
            remain -= len(s)
            if remain <= 0:
                break

def _pdf(path, deep, progress):
    with pdf.open(path) as doc:
        if not doc.is_pdf:
            raise ValueError('PDF 格式不符')
        if doc.needs_pass:
            raise ValueError('PDF 需要密码')
        count = len(doc)
        if not count:
            raise ValueError('PDF 无页面')
        limit = 50 if deep else 2
        rows, attempts, missing, hits, errors = [],0,0,0,0
        remaining = _LIMIT
        for n in range(count):
            if progress:
                progress(n+1,count)
            page = doc[n]
            text = _tidy(page.get_text('text',flags=pdf.TEXTFLAGS_TEXT & ~pdf.TEXT_PRESERVE_IMAGES))
            # Sparse titles, page numbers and OCR-app footers don't make a useful text layer.
            if len(re.findall(r'[A-Za-z0-9\u3400-\u9fff]',text[:500])) < 45:
                missing += 1
                if attempts < limit and errors < 2:
                    attempts += 1
                    try:
                        rect = page.rect
                        scale = min(4, 1650/max(1,rect.width,rect.height))
                        pix = page.get_pixmap(matrix=pdf.Matrix(scale,scale), colorspace=pdf.csGRAY,alpha=False,annots=False)
                        found = _tidy(_recognize(pix.tobytes('png')))
                        if found:
                            hits += 1
                            text = found if text in found else _tidy(text+' '+found)
                    except (RuntimeError,OSError,ValueError):
                        errors += 1
            if text:
                text = text[:min(50000,remaining)]
                rows.append((n+1,text))
                remaining -= len(text)
                if remaining <= 0:
                    return rows,count,'已达正文长度上限'
        if errors:
            status = '部分识别失败' if rows else '文字识别失败'
        elif missing > attempts:
            status = f'已尝试识别 {attempts}/{missing} 页扫描内容'
        elif hits:
            status = f'已提取含 OCR {hits} 页'
        elif not rows:
            status = '未识别到文字'
        else:
            status = '已提取'
        return rows,count,status

def _image(path):
    with Image.open(path) as image:
        if image.width*image.height > 60_000_000:
            return [],1,'图片过大，未识别'
        image.draft('RGB',(1700,1700))
        image.thumbnail((1850,1850))
        image = ImageOps.exif_transpose(image)
        if 'A' in image.getbands():
            white = Image.new('RGB',image.size,'white')
            white.paste(image,mask=image.getchannel('A'))
            image = white
        out = io.BytesIO()
        image.convert('L').save(out,format='PNG')
    try:
        text = _tidy(_recognize(out.getvalue()))
    except (RuntimeError,OSError):
        return [],1,'文字识别失败'
    return ([(1,text)],1,'已识别图片') if text else ([],1,'未识别到文字')

def _office(path, ext):
    with zipfile.ZipFile(path) as z:
        names = z.namelist()
        if ext == '.zip':
            rows = []
            for n in names[:3000]:
                try:
                    n = n.encode('cp437').decode('gbk')
                except UnicodeError:
                    pass
                if not n.endswith('/'):
                    rows.append(Path(n).name)
            return [(1,' '.join(rows)[:50000])],1,'已读取压缩包目录'
        if ext in ('.docx','.docm'):
            keys = ['word/document.xml']
        elif ext in ('.pptx','.pptm'):
            keys = sorted((n for n in names if re.fullmatch(r'ppt/slides/slide\d+\.xml',n)),key=lambda k:int(re.search(r'\d+',k)[0]))
        else:
            keys = ['xl/sharedStrings.xml'] if 'xl/sharedStrings.xml' in names else sorted(n for n in names if re.fullmatch(r'xl/worksheets/sheet\d+\.xml',n))
        if not keys or keys[0] not in names:
            raise ValueError('Office 文件结构异常')
        total = 0
        def chunks():
            nonlocal total
            for i,k in enumerate(keys,1):
                total += z.getinfo(k).file_size
                if total > 48_000_000:
                    break
                raw = z.read(k)
                if b'<!DOCTYPE' in raw or b'<!ENTITY' in raw:
                    raise ValueError('文档包含不支持的 XML 声明')
                node = ET.fromstring(raw)
                yield i,' '.join(t.text for t in node.iter() if t.text and t.tag.split('}')[-1] in ('t','tab','br'))
        rows = list(_filtered(chunks()))
        state = '已提取' if rows else '仅文件名'
        if total > 48_000_000:
            state = '正文过大，部分读取'
        if not rows and ext=='.docx':
            # Some classroom Word docs consist entirely of pasted screenshots.
            pics=[n for n in names if n.startswith('word/media/') and Path(n).suffix.lower() in _MEDIA]
            for j,k in enumerate(pics[:2],1):
                if z.getinfo(k).file_size < 15_000_000:
                    try:
                        parts,_,_=_image(io.BytesIO(z.read(k)))
                        if parts:
                            rows.append((j,parts[0][1]))
                    except (OSError,ValueError):
                        pass
            if rows:
                state=f'已识别 {len(rows)} 张插图'
        return rows,len(keys),state

def _single(text,status='已提取'):
    rows = list(_filtered([(1,text)]))
    return rows,1,status if rows else '仅文件名'

def _read(path, deep, progress):
    ext=path.suffix.lower()
    if not path.stat().st_size:
        raise ValueError('空文件')
    if ext=='.pdf':
        return _pdf(path,deep,progress)
    if ext in _MEDIA:
        return _image(path)
    if ext in ('.docx','.pptx','.xlsx','.docm','.pptm','.xlsm','.zip'):
        return _office(path,ext)
    if ext in ('.md','.txt','.html','.htm','.csv','.srt'):
        with path.open('rb') as stream:
            text = _decode(stream.read(4_000_000))
        if ext in ('.html','.htm'):
            text = html.unescape(re.sub(r'<[^>]*>', ' ',re.sub(r'<(style|script)\b.*?</\1\s*>',' ',text,flags=re.S|re.I)))
        return _single(text)
    if ext in ('.doc','.wps','.xls'):
        with path.open('rb') as stream:
            raw=stream.read(3_000_000)
        if raw.startswith(b'PK') and zipfile.is_zipfile(path):
            return _office(path,'.xlsx' if ext=='.xls' else '.docx')
        if not raw.startswith(bytes.fromhex('d0cf11e0a1b11ae1')):
            return [],1,'仅文件名'
        # Legacy files have interleaved binary structures. Keep only prose-like fragments.
        text=raw.decode('utf-16le','ignore')
        chunks=re.findall(r'[\u4e00-\u9fffA-Za-z0-9 \t、：；？！“”《》。，,.（）()…\r\n]{10,}',text)
        return _single(' '.join(x for x in chunks if re.search('[的了是和有与在中题文考年学]|[a-zA-Z]+ [a-zA-Z]+',x)),'已提取部分文字')
    return [],1,'仅文件名'

def extract(path:Path,deep=False,progress=None):
    """Return ([(1-based page,text), ...], page_count, status) without modifying path."""
    with _guard:
        try:
            return _read(Path(path),deep,progress)
        except (FileNotFoundError,PermissionError):
            raise
        except (zipfile.BadZipFile,ET.ParseError):
            raise ValueError('文档结构损坏或已加密') from None
        except (pdf.FileDataError,pdf.EmptyFileError):
            raise ValueError('PDF 损坏或无法读取') from None
        except ValueError:
            raise
        except Exception:
            raise ValueError('文件无法解析') from None

