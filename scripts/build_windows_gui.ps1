$ErrorActionPreference = "Stop"

$ProjectRoot = Split-Path -Parent $PSScriptRoot
Set-Location $ProjectRoot

python -m PyInstaller `
  --noconfirm `
  --clean `
  --windowed `
  --onedir `
  --collect-data customtkinter `
  --name EmailSummaryAgent `
  gui.py

if ($LASTEXITCODE -ne 0) {
  throw "PyInstaller build failed with exit code $LASTEXITCODE"
}

$AppDir = Join-Path $ProjectRoot "dist\EmailSummaryAgent"
Copy-Item -LiteralPath (Join-Path $ProjectRoot "config.example.yaml") -Destination (Join-Path $AppDir "config.yaml") -Force

$TestEmailsSource = Join-Path $ProjectRoot "test_emails"
$TestEmailsDest = Join-Path $AppDir "test_emails"
if (Test-Path -LiteralPath $TestEmailsDest) {
  Remove-Item -LiteralPath $TestEmailsDest -Recurse -Force
}
Copy-Item -LiteralPath $TestEmailsSource -Destination $TestEmailsDest -Recurse -Force

$OutputsDir = Join-Path $AppDir "outputs"
if (-not (Test-Path -LiteralPath $OutputsDir)) {
  New-Item -ItemType Directory -Path $OutputsDir | Out-Null
}

Write-Host "Built GUI app:"
Write-Host (Join-Path $AppDir "EmailSummaryAgent.exe")
