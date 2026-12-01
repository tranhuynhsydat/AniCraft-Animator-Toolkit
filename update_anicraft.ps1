param(
    [switch]$Force
)

$ErrorActionPreference = "Stop"
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8

$RootDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$AppDir  = Join-Path $RootDir "app"
$RepoDir = Join-Path $RootDir "repo"
$CliExe  = Join-Path $AppDir "anicraft-cli.exe"
$GuiExe  = Join-Path $AppDir "anicraft.exe"

Write-Host "==========================================" -ForegroundColor Cyan
Write-Host "   ANICRAFT AUTO-UPDATER (GitHub Release) " -ForegroundColor Cyan
Write-Host "==========================================" -ForegroundColor Cyan
Write-Host ""

# 1. Check if AniCraft GUI is currently running
$running = Get-Process -Name "anicraft" -ErrorAction SilentlyContinue
if ($running) {
    Write-Host "[!] AniCraft dang mo. Vui long luu file va dong AniCraft truoc khi cap nhat!" -ForegroundColor Yellow
    exit 1
}

# 2. Read current local version
$localVer = "unknown"
if (Test-Path $CliExe) {
    $verOut = (& $CliExe --version 2>$null | Out-String).Trim()
    if ($verOut -match '(\d+\.\d+\.\d+)') {
        $localVer = $Matches[1]
    }
}
Write-Host "Phien ban app hien tai : v$localVer"

# 3. Check latest stable release from GitHub API
$apiUrl = "https://api.github.com/repos/storytold/anicraft/releases/latest"
Write-Host "Dang kiem tra GitHub   : storytold/anicraft ..."
$release = Invoke-RestMethod -Uri $apiUrl -Headers @{ "User-Agent" = "AniCraft-Updater/1.0" }
$remoteTag = $release.tag_name
$remoteVer = $remoteTag -replace '^v', ''
Write-Host "Phien ban moi nhat     : $remoteTag ($($release.published_at))"

if ((-not $Force) -and ($localVer -eq $remoteVer)) {
    Write-Host "[OK] Ban dang dung phien ban on dinh moi nhat ($remoteTag)!" -ForegroundColor Green
} else {
    $asset = $release.assets | Where-Object { $_.name -match 'windows-x64-portable\.zip$' } | Select-Object -First 1
    if (-not $asset) {
        throw "Khong tim thay goi 'windows-x64-portable.zip' trong release $remoteTag!"
    }

    $tmpDir = Join-Path $env:TEMP ("anicraft_update_" + [guid]::NewGuid().ToString("N"))
    New-Item -ItemType Directory -Force -Path $tmpDir | Out-Null
    $zipFile = Join-Path $tmpDir $asset.name
    $extDir  = Join-Path $tmpDir "extracted"

    try {
        Write-Host "Dang tai $($asset.name) ($([math]::Round($asset.size / 1MB, 2)) MB)..."
        Invoke-WebRequest -Uri $asset.browser_download_url -OutFile $zipFile -UseBasicParsing

        # Verify SHA256 if SHA256SUMS.txt is included in release assets
        $shaAsset = $release.assets | Where-Object { $_.name -eq "SHA256SUMS.txt" } | Select-Object -First 1
        if ($shaAsset) {
            $shaResp = Invoke-WebRequest -Uri $shaAsset.browser_download_url -UseBasicParsing
            $shaTxt = if ($shaResp.Content -is [byte[]]) { [System.Text.Encoding]::UTF8.GetString($shaResp.Content) } else { [string]$shaResp.Content }
            $expected = $null
            foreach ($line in ($shaTxt -split "`r?`n")) {
                if ($line -match "([0-9a-fA-F]{64})\s+\*?$([regex]::Escape($asset.name))") {
                    $expected = $Matches[1].ToLower()
                    break
                }
            }
            if ($expected) {
                $actual = (Get-FileHash -Path $zipFile -Algorithm SHA256).Hash.ToLower()
                if ($actual -ne $expected) {
                    throw "SHA256 khong khop! Expected=$expected Actual=$actual"
                }
                Write-Host "[OK] Xac thuc SHA256 khop chinh xac." -ForegroundColor Green
            }
        }

        Write-Host "Dang giai nen va cap nhat vao $AppDir (giu nguyen thu muc data/)..."
        New-Item -ItemType Directory -Force -Path $AppDir | Out-Null
        Expand-Archive -Path $zipFile -DestinationPath $extDir -Force

        # Copy updated files safely without deleting portable data/ folder
        Get-ChildItem -Path $extDir | ForEach-Object {
            if ($_.Name -ne "data") {
                Copy-Item -Path $_.FullName -Destination $AppDir -Recurse -Force
            }
        }
        Write-Host "[OK] Da cap nhat AniCraft app len $remoteTag!" -ForegroundColor Green
    } finally {
        if (Test-Path $tmpDir) {
            Remove-Item -Path $tmpDir -Recurse -Force -ErrorAction SilentlyContinue
        }
    }
}

# 4. Also update cloned GitHub repo if git is available
if ((Test-Path (Join-Path $RepoDir ".git")) -and (Get-Command git -ErrorAction SilentlyContinue)) {
    Write-Host ""
    Write-Host "Dang cap nhat source repo (D:\AniCraft\repo)..."
    git -C $RepoDir pull --ff-only 2>&1 | Out-String | Write-Host
}

Write-Host "Hoan tat!" -ForegroundColor Cyan
