$ErrorActionPreference = 'Stop'
$root = Split-Path $PSScriptRoot -Parent
$docx = (Get-ChildItem (Join-Path $root 'documents') -Filter $args[0])[0].FullName
$pdf = [IO.Path]::ChangeExtension($docx, '.pdf')
$w = New-Object -ComObject Word.Application
try {
    $w.Visible = $false
    $w.DisplayAlerts = 0
    $d = $w.Documents.Open($docx)
    [void]$d.Fields.Update()
    foreach ($t in $d.TablesOfContents) { $t.Update() }
    foreach ($t in $d.TablesOfFigures) { $t.Update() }
    $d.Repaginate()
    foreach ($t in $d.TablesOfContents) { $t.UpdatePageNumbers() }
    $d.Save()
    $d.ExportAsFixedFormat($pdf, 17)
    "TOC: $($d.TablesOfContents.Count) pages: $($d.ComputeStatistics(2))"
    $d.Close($false)
} finally { $w.Quit() }
