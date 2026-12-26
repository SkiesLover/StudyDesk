$ErrorActionPreference='Stop'
Add-Type -AssemblyName System.Runtime.WindowsRuntime
$null=[Windows.Media.Ocr.OcrEngine,Windows.Foundation,ContentType=WindowsRuntime]
$null=[Windows.Storage.StorageFile,Windows.Storage,ContentType=WindowsRuntime]
$null=[Windows.Storage.Streams.IRandomAccessStream,Windows.Storage.Streams,ContentType=WindowsRuntime]
$null=[Windows.Graphics.Imaging.BitmapDecoder,Windows.Graphics.Imaging,ContentType=WindowsRuntime]
$null=[Windows.Graphics.Imaging.SoftwareBitmap,Windows.Graphics.Imaging,ContentType=WindowsRuntime]
$op=[System.WindowsRuntimeSystemExtensions].GetMethods() | Where-Object { $_.Name -eq 'AsTask' -and $_.IsGenericMethod -and $_.GetParameters().Count -eq 1 -and $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncOperation' + [char]96 + '1' } | Select-Object -First 1
function Get-WinResult($async,$type) { $op.MakeGenericMethod($type).Invoke($null,@($async)).GetAwaiter().GetResult() }
$engine=[Windows.Media.Ocr.OcrEngine]::TryCreateFromUserProfileLanguages()
if (!$engine){throw 'OCR not available'}
while (($line=[Console]::ReadLine()) -ne $null) {
 try{
 $path=[Text.Encoding]::UTF8.GetString([Convert]::FromBase64String($line))
 $f=Get-WinResult ([Windows.Storage.StorageFile]::GetFileFromPathAsync($path)) ([Windows.Storage.StorageFile])
 $stream=Get-WinResult ($f.OpenAsync([Windows.Storage.FileAccessMode]::Read)) ([Windows.Storage.Streams.IRandomAccessStream])
 $dec=Get-WinResult ([Windows.Graphics.Imaging.BitmapDecoder]::CreateAsync($stream)) ([Windows.Graphics.Imaging.BitmapDecoder])
 $bmp=Get-WinResult ($dec.GetSoftwareBitmapAsync()) ([Windows.Graphics.Imaging.SoftwareBitmap])
 $out=Get-WinResult ($engine.RecognizeAsync($bmp)) ([Windows.Media.Ocr.OcrResult])
 [Console]::WriteLine([Convert]::ToBase64String([Text.Encoding]::UTF8.GetBytes($out.Text)))
 } catch { [Console]::WriteLine('ERROR') }
 finally { if($bmp){$bmp.Dispose()};if($stream){$stream.Dispose()} }
}
