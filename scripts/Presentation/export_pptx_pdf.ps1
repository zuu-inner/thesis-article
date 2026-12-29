<#
.SYNOPSIS
    Export a PowerPoint presentation to PDF with Microsoft PowerPoint (COM).

.DESCRIPTION
    Uses the same cold-start workaround as the figure export scripts:
    Office Click-to-Run can reject direct DCOM activation (0x800700c1), so the
    executable is started once in /Automation mode and COM attaches normally.

.EXAMPLE
    pwsh -File article/scripts/Presentation/export_pptx_pdf.ps1
#>
param(
    [string]$Pptx = "",
    [string]$Pdf = ""
)

$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent (Split-Path -Parent (Split-Path -Parent $PSScriptRoot))
if (-not $Pptx) { $Pptx = Join-Path $root "article\presentation\ze-thinking-flow.pptx" }
if (-not $Pdf)  { $Pdf  = Join-Path $root "article\presentation\ze-thinking-flow.pdf" }

$app = $null
$launcher = $null
$previousPids = @(Get-Process POWERPNT -ErrorAction SilentlyContinue | Select-Object -ExpandProperty Id)
try {
    try {
        $app = New-Object -ComObject PowerPoint.Application
    }
    catch {
        $exe = (Get-ItemProperty `
            'HKLM:\SOFTWARE\Microsoft\Windows\CurrentVersion\App Paths\POWERPNT.EXE' `
            -ErrorAction SilentlyContinue).'(default)'
        if (-not $exe) { $exe = (Get-Command POWERPNT.EXE -ErrorAction SilentlyContinue).Source }
        if (-not $exe) { throw }
        $launcher = Start-Process -FilePath $exe -ArgumentList '/Automation' -PassThru
        Start-Sleep -Seconds 4
        $app = New-Object -ComObject PowerPoint.Application
    }
    $presentation = $app.Presentations.Open($Pptx, $true, $false, $false)
    # ppSaveAsPDF = 32
    $presentation.SaveAs($Pdf, 32)
    $presentation.Close()
    if ($launcher) {
        Stop-Process -Id $launcher.Id -Force -ErrorAction SilentlyContinue
    }
}
finally {
    if ($app) {
        try { $app.Quit() } catch {}
        [System.Runtime.InteropServices.Marshal]::ReleaseComObject($app) | Out-Null
    }
}
Write-Output "exported $Pdf"
