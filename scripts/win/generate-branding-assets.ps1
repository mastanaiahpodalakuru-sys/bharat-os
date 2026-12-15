<#
.SYNOPSIS
    Generate BHARAT OS high-resolution PNG wallpapers, logo PNGs, Plymouth assets, and SDDM assets.
.DESCRIPTION
    Uses .NET System.Drawing directly on Windows with BHARAT OS official color tokens
    (Midnight Navy #0B132B, Deep Indigo #1C2541, Saffron #FF9933, Indian Green #138808, Ivory #F4F6F9).
#>
$ErrorActionPreference = "Stop"
Add-Type -AssemblyName System.Drawing

$RepoRoot = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)

function New-Color($hex, [int]$alpha = 255) {
    $hex = $hex.TrimStart('#')
    $r = [Convert]::ToInt32($hex.Substring(0,2), 16)
    $g = [Convert]::ToInt32($hex.Substring(2,2), 16)
    $b = [Convert]::ToInt32($hex.Substring(4,2), 16)
    return [System.Drawing.Color]::FromArgb($alpha, $r, $g, $b)
}

function Draw-BharatMark {
    param(
        [System.Drawing.Graphics]$g,
        [float]$cx,
        [float]$cy,
        [float]$size,
        [bool]$drawBadge = $true
    )
    $scale = $size / 512.0
    $state = $g.Save()
    $g.TranslateTransform($cx - ($size / 2.0), $cy - ($size / 2.0))
    $g.ScaleTransform($scale, $scale)

    if ($drawBadge) {
        $badgePath = New-Object System.Drawing.Drawing2D.GraphicsPath
        $r = 104
        $x = 24; $y = 24; $w = 464; $h = 464; $d = $r * 2
        $badgePath.AddArc($x, $y, $d, $d, 180, 90)
        $badgePath.AddArc($x + $w - $d, $y, $d, $d, 270, 90)
        $badgePath.AddArc($x + $w - $d, $y + $h - $d, $d, $d, 0, 90)
        $badgePath.AddArc($x, $y + $h - $d, $d, $d, 90, 90)
        $badgePath.CloseFigure()

        $bgBrush = New-Object System.Drawing.Drawing2D.LinearGradientBrush(
            ([System.Drawing.PointF]::new(24, 24)),
            ([System.Drawing.PointF]::new(488, 488)),
            (New-Color "#1C2541"),
            (New-Color "#0B132B")
        )
        $g.FillPath($bgBrush, $badgePath)
        $borderPen = New-Object System.Drawing.Pen((New-Color "#33416B"), 8)
        $g.DrawPath($borderPen, $badgePath)
        $bgBrush.Dispose(); $borderPen.Dispose(); $badgePath.Dispose()
    }

    # Saffron top arc & Indian Green bottom arc
    $saffronPen = New-Object System.Drawing.Pen((New-Color "#FF9933"), 24)
    $saffronPen.StartCap = [System.Drawing.Drawing2D.LineCap]::Round
    $saffronPen.EndCap = [System.Drawing.Drawing2D.LineCap]::Round
    $g.DrawArc($saffronPen, 98, 98, 316, 316, 207, 126)

    $greenPen = New-Object System.Drawing.Pen((New-Color "#138808"), 24)
    $greenPen.StartCap = [System.Drawing.Drawing2D.LineCap]::Round
    $greenPen.EndCap = [System.Drawing.Drawing2D.LineCap]::Round
    $g.DrawArc($greenPen, 98, 98, 316, 316, 27, 126)

    $saffronPen.Dispose(); $greenPen.Dispose()

    # Side Ivory dots
    $ivoryBrush = New-Object System.Drawing.SolidBrush((New-Color "#F4F6F9"))
    $g.FillEllipse($ivoryBrush, 88, 246, 20, 20)
    $g.FillEllipse($ivoryBrush, 404, 246, 20, 20)

    # Central ring
    $centerBg = New-Object System.Drawing.SolidBrush((New-Color "#0B132B"))
    $centerPen = New-Object System.Drawing.Pen((New-Color "#F4F6F9"), 6)
    $g.FillEllipse($centerBg, 168, 168, 176, 176)
    $g.DrawEllipse($centerPen, 168, 168, 176, 176)
    $centerBg.Dispose(); $centerPen.Dispose()

    # Geometric petals
    $saffronBrush = New-Object System.Drawing.SolidBrush((New-Color "#FF9933"))
    $greenBrush   = New-Object System.Drawing.SolidBrush((New-Color "#138808"))
    $softSaffron  = New-Object System.Drawing.SolidBrush((New-Color "#FFB366" 225))
    $brightGreen  = New-Object System.Drawing.SolidBrush((New-Color "#1EA83C" 225))

    $g.FillPolygon($saffronBrush, [System.Drawing.PointF[]]@([System.Drawing.PointF]::new(256,188), [System.Drawing.PointF]::new(278,238), [System.Drawing.PointF]::new(256,250), [System.Drawing.PointF]::new(234,238)))
    $g.FillPolygon($greenBrush,   [System.Drawing.PointF[]]@([System.Drawing.PointF]::new(256,324), [System.Drawing.PointF]::new(278,274), [System.Drawing.PointF]::new(256,262), [System.Drawing.PointF]::new(234,274)))
    $g.FillPolygon($ivoryBrush,   [System.Drawing.PointF[]]@([System.Drawing.PointF]::new(188,256), [System.Drawing.PointF]::new(238,234), [System.Drawing.PointF]::new(250,256), [System.Drawing.PointF]::new(238,278)))
    $g.FillPolygon($ivoryBrush,   [System.Drawing.PointF[]]@([System.Drawing.PointF]::new(324,256), [System.Drawing.PointF]::new(274,234), [System.Drawing.PointF]::new(262,256), [System.Drawing.PointF]::new(274,278)))

    $g.FillPolygon($softSaffron, [System.Drawing.PointF[]]@([System.Drawing.PointF]::new(210,210), [System.Drawing.PointF]::new(248,236), [System.Drawing.PointF]::new(236,248)))
    $g.FillPolygon($softSaffron, [System.Drawing.PointF[]]@([System.Drawing.PointF]::new(302,210), [System.Drawing.PointF]::new(276,248), [System.Drawing.PointF]::new(264,236)))
    $g.FillPolygon($brightGreen, [System.Drawing.PointF[]]@([System.Drawing.PointF]::new(210,302), [System.Drawing.PointF]::new(236,264), [System.Drawing.PointF]::new(248,276)))
    $g.FillPolygon($brightGreen, [System.Drawing.PointF[]]@([System.Drawing.PointF]::new(302,302), [System.Drawing.PointF]::new(264,276), [System.Drawing.PointF]::new(276,264)))

    $g.FillEllipse($ivoryBrush, 242, 242, 28, 28)

    $saffronBrush.Dispose(); $greenBrush.Dispose(); $softSaffron.Dispose(); $brightGreen.Dispose(); $ivoryBrush.Dispose()
    $g.Restore($state)
}

function Save-Wallpaper {
    param([int]$w, [int]$h, [string]$outPath, [bool]$darkMode)
    New-Item -ItemType Directory -Force -Path (Split-Path -Parent $outPath) | Out-Null
    $bmp = New-Object System.Drawing.Bitmap($w, $h)
    $g = [System.Drawing.Graphics]::FromImage($bmp)
    $g.SmoothingMode = [System.Drawing.Drawing2D.SmoothingMode]::AntiAlias

    if ($darkMode) {
        $bgBrush = New-Object System.Drawing.Drawing2D.LinearGradientBrush(
            ([System.Drawing.Point]::new(0, 0)),
            ([System.Drawing.Point]::new($w, $h)),
            (New-Color "#080E21"),
            (New-Color "#1C2541")
        )
        $g.FillRectangle($bgBrush, 0, 0, $w, $h)
        $bgBrush.Dispose()

        # Atmospheric radial glows
        $saffronGlowPath = New-Object System.Drawing.Drawing2D.GraphicsPath
        $saffronGlowPath.AddEllipse([int]($w * -0.15), [int]($h * -0.25), [int]($w * 0.75), [int]($h * 0.9))
        $saffronPGB = New-Object System.Drawing.Drawing2D.PathGradientBrush($saffronGlowPath)
        $saffronPGB.CenterColor = New-Color "#FF9933" 42
        $saffronPGB.SurroundColors = @((New-Color "#0B132B" 0))
        $g.FillPath($saffronPGB, $saffronGlowPath)
        $saffronPGB.Dispose(); $saffronGlowPath.Dispose()

        $greenGlowPath = New-Object System.Drawing.Drawing2D.GraphicsPath
        $greenGlowPath.AddEllipse([int]($w * 0.45), [int]($h * 0.35), [int]($w * 0.75), [int]($h * 0.9))
        $greenPGB = New-Object System.Drawing.Drawing2D.PathGradientBrush($greenGlowPath)
        $greenPGB.CenterColor = New-Color "#138808" 42
        $greenPGB.SurroundColors = @((New-Color "#0B132B" 0))
        $g.FillPath($greenPGB, $greenGlowPath)
        $greenPGB.Dispose(); $greenGlowPath.Dispose()

        $ringColor = New-Color "#F4F6F9" 18
        $saffronRibbon = New-Color "#FF9933" 110
        $ivoryRibbon   = New-Color "#F4F6F9" 65
        $greenRibbon   = New-Color "#138808" 110
    } else {
        $bgBrush = New-Object System.Drawing.Drawing2D.LinearGradientBrush(
            ([System.Drawing.Point]::new(0, 0)),
            ([System.Drawing.Point]::new($w, $h)),
            (New-Color "#F4F6F9"),
            (New-Color "#DCE3F0")
        )
        $g.FillRectangle($bgBrush, 0, 0, $w, $h)
        $bgBrush.Dispose()

        $ringColor = New-Color "#0B132B" 20
        $saffronRibbon = New-Color "#FF9933" 120
        $ivoryRibbon   = New-Color "#0B132B" 45
        $greenRibbon   = New-Color "#138808" 110
    }

    # Subtle architectural meridian rings
    $ringPen = New-Object System.Drawing.Pen($ringColor, [float]($w * 0.0012))
    foreach ($factor in @(0.32, 0.48, 0.66)) {
        $rw = $w * $factor
        $g.DrawEllipse($ringPen, ($w - $rw) / 2.0, ($h - $rw) / 2.0, $rw, $rw)
    }
    $ringPen.Dispose()

    # Sweeping tricolor architectural ribbons across lower third
    $penW = [float]($h * 0.007)
    $pS = New-Object System.Drawing.Pen($saffronRibbon, $penW)
    $pI = New-Object System.Drawing.Pen($ivoryRibbon,   $penW * 0.8)
    $pG = New-Object System.Drawing.Pen($greenRibbon,   $penW)

    $g.DrawBezier($pS, 0, $h * 0.72, $w * 0.30, $h * 0.56, $w * 0.68, $h * 0.84, $w, $h * 0.62)
    $g.DrawBezier($pI, 0, $h * 0.75, $w * 0.32, $h * 0.60, $w * 0.66, $h * 0.87, $w, $h * 0.66)
    $g.DrawBezier($pG, 0, $h * 0.78, $w * 0.34, $h * 0.64, $w * 0.64, $h * 0.90, $w, $h * 0.70)
    $pS.Dispose(); $pI.Dispose(); $pG.Dispose()

    # Subtle centered Bharat OS mark
    Draw-BharatMark -g $g -cx ($w / 2.0) -cy ($h * 0.44) -size ($h * 0.22) -drawBadge $true

    $g.Dispose()
    $bmp.Save($outPath, [System.Drawing.Imaging.ImageFormat]::Png)
    $bmp.Dispose()
}

Write-Host "Generating BHARAT OS Logo PNGs..."
$logoDir = Join-Path $RepoRoot "branding\logo\png"
New-Item -ItemType Directory -Force -Path $logoDir | Out-Null
foreach ($sz in @(16, 24, 32, 48, 64, 128, 256, 512)) {
    $bmp = New-Object System.Drawing.Bitmap($sz, $sz)
    $g = [System.Drawing.Graphics]::FromImage($bmp)
    $g.SmoothingMode = [System.Drawing.Drawing2D.SmoothingMode]::AntiAlias
    $g.Clear([System.Drawing.Color]::Transparent)
    Draw-BharatMark -g $g -cx ($sz / 2.0) -cy ($sz / 2.0) -size $sz -drawBadge $true
    $g.Dispose()
    $bmp.Save((Join-Path $logoDir "bharat-os-mark-$sz.png"), [System.Drawing.Imaging.ImageFormat]::Png)
    $bmp.Dispose()
}

Write-Host "Generating BHARAT OS Wallpapers..."
$midFhd = Join-Path $RepoRoot "branding\wallpapers\BharatMidnight\contents\images\1920x1080.png"
$mid4k  = Join-Path $RepoRoot "branding\wallpapers\BharatMidnight\contents\images\3840x2160.png"
$dayFhd = Join-Path $RepoRoot "branding\wallpapers\BharatDaylight\contents\images\1920x1080.png"
Save-Wallpaper -w 1920 -h 1080 -outPath $midFhd -darkMode $true
Save-Wallpaper -w 3840 -h 2160 -outPath $mid4k  -darkMode $true
Save-Wallpaper -w 1920 -h 1080 -outPath $dayFhd -darkMode $false

Write-Host "Generating Plymouth Boot Splash Assets..."
$plyDir = Join-Path $RepoRoot "branding\plymouth\bharat-splash"
Copy-Item (Join-Path $logoDir "bharat-os-mark-256.png") (Join-Path $plyDir "logo.png") -Force

# Progress track (320x8) & tricolor fill
$bgBar = New-Object System.Drawing.Bitmap(320, 8)
$gBar = [System.Drawing.Graphics]::FromImage($bgBar)
$gBar.Clear((New-Color "#1C2541"))
$gBar.Dispose()
$bgBar.Save((Join-Path $plyDir "progress_bg.png"), [System.Drawing.Imaging.ImageFormat]::Png)
$bgBar.Dispose()

$fillBar = New-Object System.Drawing.Bitmap(320, 8)
$gFill = [System.Drawing.Graphics]::FromImage($fillBar)
$b1 = New-Object System.Drawing.SolidBrush((New-Color "#FF9933"))
$b2 = New-Object System.Drawing.SolidBrush((New-Color "#F4F6F9"))
$b3 = New-Object System.Drawing.SolidBrush((New-Color "#138808"))
$gFill.FillRectangle($b1, 0, 0, 107, 8)
$gFill.FillRectangle($b2, 107, 0, 106, 8)
$gFill.FillRectangle($b3, 213, 0, 107, 8)
$b1.Dispose(); $b2.Dispose(); $b3.Dispose(); $gFill.Dispose()
$fillBar.Save((Join-Path $plyDir "progress_fill.png"), [System.Drawing.Imaging.ImageFormat]::Png)
$fillBar.Dispose()

# LUKS Password Box (420x84)
$pwBox = New-Object System.Drawing.Bitmap(420, 84)
$gPw = [System.Drawing.Graphics]::FromImage($pwBox)
$gPw.Clear((New-Color "#1C2541"))
$pwPen = New-Object System.Drawing.Pen((New-Color "#FF9933"), 2)
$gPw.DrawRectangle($pwPen, 1, 1, 417, 81)
$pwPen.Dispose(); $gPw.Dispose()
$pwBox.Save((Join-Path $plyDir "password_box.png"), [System.Drawing.Imaging.ImageFormat]::Png)
$pwBox.Dispose()

Write-Host "Populating SDDM Login Assets..."
$sddmDir = Join-Path $RepoRoot "branding\sddm\bharat-sddm"
Copy-Item $midFhd (Join-Path $sddmDir "background.png") -Force
Copy-Item (Join-Path $logoDir "bharat-os-mark-128.png") (Join-Path $sddmDir "logo.png") -Force

Write-Host "Done generating BHARAT OS branding assets."
