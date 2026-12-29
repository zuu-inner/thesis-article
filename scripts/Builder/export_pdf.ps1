<#
.SYNOPSIS
    Export the AVITEC manuscript DOCX to PDF with Microsoft Word (COM).

.DESCRIPTION
    The AVITEC build chain is: build_docx.py -> this script -> finalize_pdf.py.
    Word is used because it is the reference renderer for the official
    template (article/article.docx); the exported PDF is afterwards finalized
    by finalize_pdf.py (metadata + restoring the source figure resolution,
    which Word lowers to ~200 ppi during export).

.EXAMPLE
    pwsh -File article/scripts/Builder/export_pdf.ps1
#>
param(
    [string]$Docx = "",
    [string]$Pdf = ""
)

$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent (Split-Path -Parent (Split-Path -Parent $PSScriptRoot))
if (-not $Docx) { $Docx = Join-Path $root "article\drafts\article-draft.docx" }
if (-not $Pdf)  { $Pdf  = Join-Path $root "article\drafts\article-draft.pdf" }
# Word COM resolves relative paths against the process directory rather than
# the PowerShell location, so make both paths absolute before opening.
if (-not [System.IO.Path]::IsPathRooted($Docx)) {
    $Docx = Join-Path (Get-Location).Path $Docx
}
if (-not [System.IO.Path]::IsPathRooted($Pdf)) {
    $Pdf = Join-Path (Get-Location).Path $Pdf
}

$word = $null
$launcher = $null
$ownsWord = $false
$existingWordPids = @(
    Get-Process WINWORD -ErrorAction SilentlyContinue |
        Select-Object -ExpandProperty Id
)
try {
    try {
        $word = New-Object -ComObject Word.Application
    }
    catch {
        # Some recent Office Click-to-Run updates reject direct DCOM
        # activation (0x800700c1). Starting the same executable in automation
        # mode registers it in the Running Object Table, after which COM can
        # attach to that instance normally.
        $wordPath = (Get-ItemProperty `
            'HKLM:\SOFTWARE\Microsoft\Windows\CurrentVersion\App Paths\WINWORD.EXE' `
            -ErrorAction SilentlyContinue).'(default)'
        if (-not $wordPath) {
            $wordPath = (Get-Command WINWORD.EXE -ErrorAction SilentlyContinue).Source
        }
        if (-not $wordPath) {
            throw
        }
        $launcher = Start-Process -FilePath $wordPath `
            -ArgumentList '/Automation' -PassThru
        Start-Sleep -Seconds 3
        $word = New-Object -ComObject Word.Application
    }

    $currentWordPids = @(
        Get-Process WINWORD -ErrorAction SilentlyContinue |
            Select-Object -ExpandProperty Id
    )
    $newWordPids = @(
        $currentWordPids | Where-Object {
            $existingWordPids -notcontains $_
        }
    )
    $ownsWord = $newWordPids.Count -gt 0

    $word.Visible = $false
    $word.DisplayAlerts = 0
    $doc = $word.Documents.Open($Docx, $false, $true)
    # wdExportFormatPDF = 17, wdExportOptimizeForPrint = 0, wdExportAllDocument = 0,
    # wdExportDocumentContent = 0, wdExportCreateHeadingBookmarks = 1
    $doc.ExportAsFixedFormat($Pdf, 17, $false, 0, 0, 1, 1, 0, $true, $true, 1, $true, $true, $false)
    $doc.Close(0)
}
finally {
    if ($word) {
        if ($ownsWord) {
            $word.Quit()
        }
        [System.Runtime.InteropServices.Marshal]::ReleaseComObject($word) | Out-Null
    }
    if ($launcher) {
        Stop-Process -Id $launcher.Id -Force -ErrorAction SilentlyContinue
    }
}
Write-Output "exported $Pdf"
