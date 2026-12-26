# YC Study Desk · 智能资料库源码版

面向 Windows x64 的本地资料管理桌面应用。Electron 承载 React 和 TypeScript 界面，Python 后台负责文件归档、SQLite 索引、PDF 读取和 Windows OCR。主进程通过标准输入输出与后台通信，日常使用无需启动浏览器或单独部署网站。

## 品牌定制

默认示例品牌为「拾页资料库」。按 Ctrl + 逗号打开设置，进入「品牌定制」。顶部的预览会随输入改变。点击「保存并应用」后，应用会更新界面、窗口、托盘及已有的本应用快捷方式。Windows 可能缓存旧图标。如果同名快捷方式已存在，应用会保留它。

- 支持分别选择品牌 Logo 和应用图标。推荐正方形的透明 PNG，支持 JPG 和 WebP，单张不超过 8 MB。仅上传自己有权使用的素材。
- 可更改应用名、窗口标题、栏目与表头、对话示例、通知前缀、颜色、缩放、圆角、字体、侧栏宽度和启动图尺寸。
- 「导出」生成带内嵌图片的 JSON。发布自己的版本前，可用导出的文件替换仓库根目录的 `brand-defaults.json`。先检查文字和图片，勿在其中填写个人信息。导入后要保存才生效。
- 「恢复默认」会读取项目的默认品牌。固定的内部进程名、数据库字段、系统权限说明和风险提示不会随品牌设置改写。更多界面文字可在 studio 下的 TSX 组件和后端模块中维护。
- 签名更新默认关闭。不同发行者应使用各自的签名密钥，切勿把私钥放进仓库。

## 从源码安装

使用 Windows 10/11 x64 普通用户账户，先准备以下工具。

- 64 位 Windows PowerShell 5.1 或 PowerShell 7。
- [Python 官方完整安装版](https://www.python.org/downloads/windows/) CPython 3.12 x64，包含 Tcl/Tk、pip、标准库和 Python Launcher。请使用独立的标准安装目录。
- [Node.js](https://nodejs.org/) 22 或更高版本 x64 发行包及 npm，推荐 Node 24。
- Windows 自带的 .NET Framework 4.x C# 编译器、robocopy 和 Windows Script Host。禁用脚本宿主的环境可跳过快捷方式。
- 首次构建需要访问 PyPI、npm 和 GitHub Releases。OCR 识别语言取决于已安装的 Windows 语言包。

将仓库解压至普通工作目录，在含 setup.ps1 的目录打开 PowerShell，先审阅脚本，再执行以下命令。

```powershell
.\setup.ps1
```

可单独指定 Python 解释器、本地 Electron 压缩包或跳过快捷方式。

```powershell
.\setup.ps1 -PythonExe 'C:\Python312\python.exe' -ElectronZip 'D:\Downloads\electron-v45.8.2-win32-x64.zip' -NoShortcuts
```

安装位置固定为当前用户的 `%LOCALAPPDATA%\YCStudyDesk-Source`。不要把仓库解压到该目标目录。脚本遇到已有目标会停止，遇到同名快捷方式会跳过。安装不迁移旧资料库，不写开机自启项，也不会自动启动应用。若构建中断，请先确认目录内容，将未完成的安装目录另行备份或改名后再试。

安装过程复制独立的 Python 核心运行时，排除原环境的 site-packages。脚本按 requirements.txt 安装指定的二进制 wheel，仅使用 PyMuPDF 的核心 API，不安装可选布局分析和模型组件。随后通过 npm ci 和 esbuild 构建界面，下载 [Electron 45.8.2 Windows x64](https://github.com/electron/electron/releases/tag/v45.8.2)，解压前比对固定的 SHA-256，最后编译启动器。源码安装由本机生成，未提供开发者代码签名。

## 首次使用

从桌面或开始菜单的源码版快捷方式启动，或打开安装目录的 YCStudyDesk.exe。

1. 先核对监测目录和文件格式范围，再选择手动扫描或启用实时整理。不要监测完整磁盘、应用目录、资料库目录或不希望被索引的敏感目录。
2. 实时监测和原稿清理默认关闭。启用原稿清理前请先独立备份并用少量测试文件验证。微信原件移走后，聊天中的附件可能无法继续打开。
3. 待分类资料可以手动选择栏目或拒绝收录。已入库文件可在详情中改名和更改学科。关闭窗口后应用仍可能在系统托盘中运行，完全停止请在托盘菜单选择退出。
4. 本地检索无需 API 密钥。需要 DeepSeek 时，在设置中填写自己的密钥并决定是否允许云端处理。云端功能可能发送问题、近期提问、标题或正文片段并产生费用。不要把私密内容写进问题或自定义指令。

## 来源配置

默认读取用户的 Desktop、Documents 下的 ChatGPT 和 Codex 输出文件夹。微信来源可以通过环境变量 `YC_WECHAT_MSG` 指向当前用户自己的 msg 目录，`YC_GPT_OUTPUT` 用于改写 ChatGPT 输出根目录。变更后请完全退出并重新启动。也可在系统管理中添加普通本地文件夹。资料副本放在用户 Desktop 下的「学习资料（按学科整理）-Source」目录。

## 数据和隐私

- 安装目录会生成本机专属的 catalog.sqlite、应用偏好、日志和运行状态。文档副本与数据库分开存放。通过文件详情的定位功能可检查实际资料目录。
- 数据库快照含明文索引及设置，不能恢复丢失的文档。升级或卸载前请完全退出，分别备份应用数据和文档目录。若已启用开机自启，卸载前先在设置中关闭。
- 单独加密归档使用 Windows 当前账户的 DPAPI。原稿、资料库副本和正文索引仍为明文。迁移电脑或账户前请先验证能否解密，勿将加密归档当作唯一副本。
- 只提交源码。不要公开安装目录、数据库、密钥、私钥、真实用户路径、日志或资料截图。
- 本地发布目录需由使用者配置。校验清单只能确认文件与清单一致，不能证明来源。仅在独立核实发布者公钥后启用签名更新。

## 开发入口

| 文件 | 用途 |
| --- | --- |
| desktop-shell/index.js | Electron 应用入口，安装时复制至 shell/resources/app |
| studio/main.cjs、studio/preload.cjs | 窗口、托盘和进程通信 |
| studio/App.tsx、studio/*.tsx | 资料视图、设置和管理面板 |
| bridge.py、api.py | 本机接口和请求调度 |
| library.py、jobs.py、cleanup.py | 数据库、监测和原稿处理 |
| reader.py、ocr.ps1、brain.py | 文本提取、OCR 和云端接入 |
| StudioLauncher.cs | Windows 启动器 |

仅检查前端构建时，可在独立的源码工作副本中执行以下命令。

```powershell
Set-Location studio
npm.cmd ci --include=optional --ignore-scripts --no-audit --no-fund
node node_modules/esbuild/bin/esbuild App.tsx --bundle --minify --outfile=bundle.js
node --check main.cjs
```

发布前建议在干净的 Windows 账户中，用无敏感信息的样例验证安装、重复导入、监测开关、撤销、PDF 预览和再次启动。不要在真实资料目录测试清理或恢复。

## 许可提醒

本 README 未为项目设定开源许可证。公开可见不代表已获得复制、修改或再分发授权。项目代码、名称与图标的授权范围以权利人的明确声明为准。

第三方组件遵循各自许可证。再分发前，请核对 Python、Tcl/Tk、Pillow、Electron/Chromium、React、Lucide、esbuild 和其他依赖的许可证与通知文件。尤其请核对 PyMuPDF 随附的 AGPL 或商业许可条件。请保留适用的版权声明和第三方许可材料。
