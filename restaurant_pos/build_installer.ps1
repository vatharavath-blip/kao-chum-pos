# Build RestaurantPOS.exe (PyInstaller) and setup.exe installer (Inno Setup)
$ErrorActionPreference = "Stop"

Set-Location -Path $PSScriptRoot

$PythonExe = "C:\Users\vatha\AppData\Local\Programs\Python\Python311\python.exe"
if (-not (Test-Path $PythonExe)) {
    $PythonExe = "python"
}

Write-Host "1/3 Building RestaurantPOS.exe with PyInstaller..." -ForegroundColor Cyan
& $PythonExe -m PyInstaller --clean --noconfirm RestaurantPOS.spec
if ($LASTEXITCODE -ne 0) {
    throw "PyInstaller build failed with exit code $LASTEXITCODE"
}

# Keep installer clean so upgrades never overwrite existing live databases
$DistDbDir = Join-Path $PSScriptRoot "dist\RestaurantPOS\database"
if (Test-Path $DistDbDir) {
    Remove-Item -Path $DistDbDir -Recurse -Force
}

$IsccExe = "C:\Users\vatha\AppData\Local\Programs\Antigravity IDE\resources\app\node_modules\innosetup\bin\ISCC.exe"
if (-not (Test-Path $IsccExe)) {
    $IsccExe = "C:\Program Files (x86)\Inno Setup 6\ISCC.exe"
}
if (-not (Test-Path $IsccExe)) {
    throw "Inno Setup compiler (ISCC.exe) not found."
}

Write-Host "2/3 Compiling setup.exe with Inno Setup..." -ForegroundColor Cyan
& $IsccExe installer.iss
if ($LASTEXITCODE -ne 0) {
    throw "Inno Setup compilation failed with exit code $LASTEXITCODE"
}

Write-Host "3/3 Done! Installer ready at: $(Join-Path $PSScriptRoot 'setup.exe')" -ForegroundColor Green
