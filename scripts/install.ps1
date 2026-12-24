[CmdletBinding()]
param(
    [string]$Version = $(if ($env:BLOODTTY_VERSION) { $env:BLOODTTY_VERSION } else { "latest" }),
    [string]$InstallRoot = $(if ($env:BLOODTTY_INSTALL_ROOT) { $env:BLOODTTY_INSTALL_ROOT } else { "" }),
    [string]$Repo = "zaghloulme/bloodtty",
    [string]$ArchivePath = $(if ($env:BLOODTTY_ARCHIVE) { $env:BLOODTTY_ARCHIVE } else { "" }),
    [string]$ChecksumsPath = $(if ($env:BLOODTTY_CHECKSUMS) { $env:BLOODTTY_CHECKSUMS } else { "" }),
    [switch]$NoPathUpdate
)

$ErrorActionPreference = "Stop"
Set-StrictMode -Version Latest

function Get-FileSha256([string]$Path) {
    (Get-FileHash -Algorithm SHA256 -LiteralPath $Path).Hash.ToLowerInvariant()
}

if ($ArchivePath) {
    if (-not (Test-Path -LiteralPath $ArchivePath)) { throw "archive not found: $ArchivePath" }
    if (-not $ChecksumsPath -or -not (Test-Path -LiteralPath $ChecksumsPath)) { throw "-ArchivePath requires -ChecksumsPath" }
    if (-not $Version -or $Version -eq "latest") { throw "-ArchivePath requires -Version" }
    $tag = if ($Version.StartsWith("v")) { $Version } else { "v$Version" }
} elseif (-not $Version -or $Version -eq "latest") {
    $release = Invoke-RestMethod -Uri "https://api.github.com/repos/$Repo/releases/latest" -Headers @{ "User-Agent" = "bloodtty-installer" }
    $tag = [string]$release.tag_name
} else {
    $tag = if ($Version.StartsWith("v")) { $Version } else { "v$Version" }
}
$ver = $tag.TrimStart("v")
$asset = "Bloodtty-$ver-windows-x86_64.zip"
$base = "https://github.com/$Repo/releases/download/$tag"
$tmp = Join-Path ([IO.Path]::GetTempPath()) ("bloodtty-install-" + [guid]::NewGuid().ToString("N"))
New-Item -ItemType Directory -Force -Path $tmp | Out-Null

try {
    $zip = Join-Path $tmp $asset
    $sumsPath = Join-Path $tmp "SHA256SUMS.txt"
    if ($ArchivePath) {
        Copy-Item -LiteralPath $ArchivePath -Destination $zip -Force
        Copy-Item -LiteralPath $ChecksumsPath -Destination $sumsPath -Force
    } else {
        Invoke-WebRequest -UseBasicParsing -Uri "$base/$asset" -OutFile $zip
        Invoke-WebRequest -UseBasicParsing -Uri "$base/SHA256SUMS.txt" -OutFile $sumsPath
    }

    $want = $null
    foreach ($line in (Get-Content -LiteralPath $sumsPath)) {
        if ($line -match '^([0-9a-fA-F]{64})\s+\*?(.+?)\s*$' -and $Matches[2] -eq $asset) {
            $want = $Matches[1].ToLowerInvariant()
            break
        }
    }
    if (-not $want) { throw "SHA256SUMS.txt has no entry for $asset" }
    $got = Get-FileSha256 $zip
    if ($got -ne $want) { throw "checksum mismatch for $asset (expected $want, got $got)" }

    Expand-Archive -LiteralPath $zip -DestinationPath $tmp -Force
    $src = Join-Path $tmp "Bloodtty-$ver-windows-x86_64"
    if (-not (Test-Path -LiteralPath (Join-Path $src "bloodtty-gui.exe"))) {
        throw "archive is missing bloodtty-gui.exe"
    }
    $cliOut = & (Join-Path $src "bloodtty.exe") +version
    if ($LASTEXITCODE -ne 0 -or (($cliOut -join "`n") -notmatch [regex]::Escape($ver))) {
        throw "downloaded CLI failed its version check"
    }

    if (-not $InstallRoot) {
        $InstallRoot = Join-Path $env:LOCALAPPDATA "Programs\Bloodtty"
    }
    if (Test-Path -LiteralPath $InstallRoot) {
        Remove-Item -LiteralPath $InstallRoot -Recurse -Force
    }
    New-Item -ItemType Directory -Force -Path $InstallRoot | Out-Null
    Copy-Item -Path (Join-Path $src "*") -Destination $InstallRoot -Recurse -Force
    Get-ChildItem -LiteralPath $InstallRoot -Recurse -File | Unblock-File -ErrorAction SilentlyContinue

    if (-not $NoPathUpdate) {
        $oldPath = [Environment]::GetEnvironmentVariable("Path", "User")
        $entries = @()
        if ($oldPath) { $entries = @($oldPath -split ';' | Where-Object { $_ -ne "" }) }
        $present = $false
        foreach ($entry in $entries) {
            if ($entry.TrimEnd('\') -ieq $InstallRoot.TrimEnd('\')) { $present = $true; break }
        }
        if (-not $present) {
            $newPath = if ($oldPath) { $oldPath.TrimEnd(';') + ";" + $InstallRoot } else { $InstallRoot }
            [Environment]::SetEnvironmentVariable("Path", $newPath, "User")
        }
    }

    $startMenu = [Environment]::GetFolderPath("Programs")
    if ($startMenu -and (Test-Path -LiteralPath $startMenu)) {
        $ws = New-Object -ComObject WScript.Shell
        $lnk = $ws.CreateShortcut((Join-Path $startMenu "Bloodtty.lnk"))
        $lnk.TargetPath = Join-Path $InstallRoot "bloodtty-gui.exe"
        $lnk.WorkingDirectory = $env:USERPROFILE
        $lnk.IconLocation = Join-Path $InstallRoot "bloodtty.ico"
        $lnk.Description = "Bloodtty Terminal"
        $lnk.Save()
    }

    Write-Output "Installed Bloodtty $ver to $InstallRoot"
    Write-Output "Launch Bloodtty from the Start Menu, or run bloodtty in a new terminal."
} finally {
    Remove-Item -LiteralPath $tmp -Recurse -Force -ErrorAction SilentlyContinue
}
