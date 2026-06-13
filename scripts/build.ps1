$ErrorActionPreference = "Stop"
Set-Location (Join-Path $PSScriptRoot "..")

Write-Host "Installing dependencies..."
uv pip install -r requirements.txt -r requirements-dev.txt

Write-Host "Running tests..."
uv run python -m pytest -q
if ($LASTEXITCODE -ne 0) {
    throw "Tests failed. Aborting build."
}

Write-Host "Building LocalWinClip with PyInstaller..."
uv run pyinstaller LocalWinClip.spec --noconfirm --clean
if ($LASTEXITCODE -ne 0) {
    throw "PyInstaller build failed."
}

Write-Host "Copying installer scripts to dist..."
Copy-Item "scripts\install.ps1" "dist\install.ps1" -Force
Copy-Item "scripts\LocalWinClip-Install.cmd" "dist\LocalWinClip-Install.cmd" -Force

$innoPaths = @(
    "${env:ProgramFiles(x86)}\Inno Setup 6\ISCC.exe",
    "$env:ProgramFiles\Inno Setup 6\ISCC.exe",
    "$env:LOCALAPPDATA\Programs\Inno Setup 6\ISCC.exe"
)
$inno = $innoPaths | Where-Object { Test-Path $_ } | Select-Object -First 1

if (-not $inno) {
    Write-Host "Inno Setup not found. Trying winget install..."
    winget install --id JRSoftware.InnoSetup -e --accept-package-agreements --accept-source-agreements 2>$null
    $inno = $innoPaths | Where-Object { Test-Path $_ } | Select-Object -First 1
}

if ($inno) {
    Write-Host "Building installer with Inno Setup..."
    & $inno "installer\LocalWinClip.iss"
    if ($LASTEXITCODE -ne 0) {
        throw "Inno Setup build failed."
    }
    Write-Host "Done: dist\LocalWinClip-Setup.exe"
} else {
    Write-Host "Inno Setup not available. Use dist\LocalWinClip-Install.cmd instead."
    Write-Host "Portable build ready: dist\LocalWinClip\LocalWinClip.exe"
}
