$ErrorActionPreference = 'Continue'
$expected = Join-Path $env:LOCALAPPDATA 'Programs\Python\Python311\python.exe'
Write-Host '=== PhotoSort Python diagnostic (read-only) ==='
Write-Host "Expected Python location: $expected"
Write-Host "Exists: $(Test-Path -LiteralPath $expected)"
if (Test-Path -LiteralPath $expected) {
    & $expected (Join-Path $PSScriptRoot 'python_probe.py')
    Write-Host "Exit code: $LASTEXITCODE"
}
Write-Host 'Python executable candidates:'
Get-Command python.exe,py.exe -ErrorAction SilentlyContinue | Select-Object Name, Source | Format-Table
Write-Host 'Python registry:'
foreach ($path in @('HKCU:\Software\Python\PythonCore\3.11\InstallPath',
                    'HKLM:\Software\Python\PythonCore\3.11\InstallPath')) {
    if (Test-Path $path) { Write-Host "$path : $((Get-Item $path).GetValue(''))" }
}
Write-Host '=== End diagnostic ==='
