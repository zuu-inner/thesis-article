# Export the PowerPoint diagram sources (Figures 1 and 2) to PNG via PowerPoint COM.
#
# Per supervisor guidance (2026-12-23) the diagrams are authored in PowerPoint
# and exported by PowerPoint at 300 dpi instead of being screen-captured.
# The exported slides are written to article/scripts/Grapher/diagram/.
param(
    [string]$SourceDir = "",
    [string]$OutDir = "",
    [double]$Dpi = 300
)

$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent (Split-Path -Parent (Split-Path -Parent $PSScriptRoot))
if (-not $SourceDir) { $SourceDir = Join-Path $root "article\scripts\Grapher\diagram_src" }
if (-not $OutDir)    { $OutDir    = Join-Path $root "article\scripts\Grapher\diagram" }

$ppt = $null
$launcher = $null
$ownsPpt = $false
$existingPptPids = @(
    Get-Process POWERPNT -ErrorAction SilentlyContinue |
        Select-Object -ExpandProperty Id
)
try {
    try {
        $ppt = New-Object -ComObject PowerPoint.Application
    }
    catch {
        # Some recent Office Click-to-Run updates reject direct DCOM
        # activation (0x800700c1). Starting the executable in automation mode
        # registers it in the Running Object Table, after which COM attaches.
        $pptPath = (Get-ItemProperty `
            'HKLM:\SOFTWARE\Microsoft\Windows\CurrentVersion\App Paths\POWERPNT.EXE' `
            -ErrorAction SilentlyContinue).'(default)'
        if (-not $pptPath) {
            $pptPath = (Get-Command POWERPNT.EXE -ErrorAction SilentlyContinue).Source
        }
        if (-not $pptPath) {
            throw
        }
        $launcher = Start-Process -FilePath $pptPath -ArgumentList '/Automation' -PassThru
        Start-Sleep -Seconds 4
        $ppt = New-Object -ComObject PowerPoint.Application
    }

    $currentPptPids = @(
        Get-Process POWERPNT -ErrorAction SilentlyContinue |
            Select-Object -ExpandProperty Id
    )
    $newPptPids = @(
        $currentPptPids | Where-Object {
            $existingPptPids -notcontains $_
        }
    )
    $ownsPpt = $newPptPids.Count -gt 0

    $ppt.Visible = -1
    $ppt.DisplayAlerts = 1

    $targets = @(
        @{ Name = "fig1-boundaries";        Dpi = 1200 },
        @{ Name = "fig2-measurement-protocol"; Dpi = 1200 }
    )

    foreach ($target in $targets) {
        $src = Join-Path $SourceDir ($target.Name + ".pptx")
        $dst = Join-Path $OutDir ($target.Name + ".png")
        $pres = $ppt.Presentations.Open($src, $true, $false, $false)
        try {
            $slide = $pres.Slides.Item(1)
            $wIn = $pres.PageSetup.SlideWidth / 72.0
            $hIn = $pres.PageSetup.SlideHeight / 72.0
            $pxW = [int][Math]::Round($wIn * $target.Dpi)
            $pxH = [int][Math]::Round($hIn * $target.Dpi)
            $slide.Export($dst, "PNG", $pxW, $pxH)
            Write-Host ("exported {0} -> {1} ({2}x{3} px @ {4} dpi)" -f $target.Name, $dst, $pxW, $pxH, $target.Dpi)
        }
        finally {
            $pres.Close()
        }
    }
}
finally {
    if ($ppt) {
        if ($ownsPpt) {
            $ppt.Quit()
        }
        [void][System.Runtime.InteropServices.Marshal]::ReleaseComObject($ppt)
    }
    if ($launcher -and -not $launcher.HasExited) {
        Stop-Process -Id $launcher.Id -Force
    }
}
