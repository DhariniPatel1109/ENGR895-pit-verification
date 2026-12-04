# Fill the table of contents of the final report and export it to PDF, using Word.
# Run after: python tools/make_report.py
# Safe with Word already open: it only ever closes the Word process it started itself.
$root = Split-Path -Parent $PSScriptRoot
$docx = Join-Path $root "docs\report\KF8253_Final_Report.docx"
$pdf  = Join-Path $root "docs\report\KF8253_Final_Report.pdf"
$tmp  = Join-Path $env:TEMP "KF8253_Final_Report_tmp.docx"
$log  = Join-Path $env:TEMP "update_report.log"
function Step($m) { Add-Content $log ("{0:HH:mm:ss} {1}" -f (Get-Date), $m) }
Set-Content $log ""
Copy-Item $docx $tmp -Force
$before = @(Get-Process WINWORD -ErrorAction SilentlyContinue | ForEach-Object Id)
$w = New-Object -ComObject Word.Application
$mine = @(Get-Process WINWORD -ErrorAction SilentlyContinue | Where-Object { $before -notcontains $_.Id } | ForEach-Object Id)
Step "word started, new pid(s): $mine"
try {
    $w.Visible = $false
    $w.DisplayAlerts = 0
    Step "open"
    $d = $w.Documents.Open($tmp, $false, $false, $false)
    Step "update toc"
    $d.TablesOfContents.Item(1).Update()
    Step "save docx"
    $d.SaveAs2($docx, 16)          # 16 = wdFormatXMLDocument (.docx)
    Step "export pdf"
    $d.ExportAsFixedFormat($pdf, 17)
    Step ("done, pages: " + $d.ComputeStatistics(2))
    $d.Close($false)
} finally {
    if ($mine.Count -gt 0) { $w.Quit(); Start-Sleep -Seconds 2; $mine | ForEach-Object { Stop-Process -Id $_ -Force -ErrorAction SilentlyContinue } }
    else { Step "attached to an existing Word; not quitting it" }
    Remove-Item $tmp -ErrorAction SilentlyContinue
}
Get-Content $log
