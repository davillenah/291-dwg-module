# Renders pages of a private PDF to PNG with the engine built into Windows. Run with Windows PowerShell 5.1.
# Usage: powershell.exe -File tools/render_pdf_pages.ps1 -Pdf <full path> -Out <folder> -Pages 1,2,3
param([string]$Pdf, [string]$Out, [int[]]$Pages, [int]$Width = 1400)
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Runtime.WindowsRuntime
[Windows.Storage.StorageFile,Windows.Storage,ContentType=WindowsRuntime] | Out-Null
[Windows.Data.Pdf.PdfDocument,Windows.Data.Pdf,ContentType=WindowsRuntime] | Out-Null
[Windows.Storage.Streams.InMemoryRandomAccessStream,Windows.Storage.Streams,ContentType=WindowsRuntime] | Out-Null
$gen = ([System.WindowsRuntimeSystemExtensions].GetMethods() | Where-Object { $_.Name -eq 'AsTask' -and $_.GetParameters().Count -eq 1 -and $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncOperation`1' })[0]
function Wait-Result($op, $type) { $t = $gen.MakeGenericMethod($type).Invoke($null, @($op)); $t.Wait(); $t.Result }
$act = ([System.WindowsRuntimeSystemExtensions].GetMethods() | Where-Object { $_.Name -eq 'AsTask' -and $_.GetParameters().Count -eq 1 -and $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncAction' })[0]
function Wait-Done($op) { $t = $act.Invoke($null, @($op)); $t.Wait() }
$file = Wait-Result ([Windows.Storage.StorageFile]::GetFileFromPathAsync($Pdf)) ([Windows.Storage.StorageFile])
$doc = Wait-Result ([Windows.Data.Pdf.PdfDocument]::LoadFromFileAsync($file)) ([Windows.Data.Pdf.PdfDocument])
foreach ($n in $Pages) {
  $page = $doc.GetPage($n - 1)
  $stream = New-Object Windows.Storage.Streams.InMemoryRandomAccessStream
  $opt = New-Object Windows.Data.Pdf.PdfPageRenderOptions
  $opt.DestinationWidth = $Width
  Wait-Done ($page.RenderToStreamAsync($stream, $opt))
  $net = [System.IO.WindowsRuntimeStreamExtensions]::AsStreamForRead($stream.GetInputStreamAt(0))
  $fs = [System.IO.File]::Create((Join-Path $Out ('p{0:d3}.png' -f $n)))
  $net.CopyTo($fs); $fs.Close(); $page.Dispose()
}
"rendered $($Pages.Count) of $($doc.PageCount) pages"
