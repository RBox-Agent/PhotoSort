[CmdletBinding()]
param(
    [ValidateSet('Install', 'Run', 'InstallRun')]
    [string]$Mode = 'InstallRun'
)

$ErrorActionPreference = 'Stop'
Set-StrictMode -Version Latest
[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
$root = $PSScriptRoot
$edition = '0.2'
$port = 8502
$state = Join-Path $root '.install-state'
$runtime = Join-Path $root '.runtime'
$venvPython = Join-Path $root '.venv\Scripts\python.exe'
$marker = Join-Path $state 'installation-complete.txt'
$pythonVersion = '3.11.9'
$pythonUrl = 'https://www.python.org/ftp/python/3.11.9/python-3.11.9-amd64.exe'
$pythonHash = '5ee42c4eee1e6b4464bb23722f90b45303f79442df63083f05322f1785f5fdde'

function Say([string]$message) { Write-Host "[PhotoSort $edition] $message" -ForegroundColor Cyan }
function EnsureDirectory([string]$directory) {
    if (-not (Test-Path -LiteralPath $directory)) {
        New-Item -ItemType Directory -Path $directory -Force | Out-Null
    }
}
function MustExit([int]$code, [string]$context) {
    if ($code -ne 0) { throw "$context exited with code $code. Check the console output." }
}
function VerifyHash([string]$path, [string]$expected) {
    if (-not (Test-Path -LiteralPath $path -PathType Leaf)) { throw "Missing file: $path" }
    $actual = (Get-FileHash -LiteralPath $path -Algorithm SHA256).Hash.ToLowerInvariant()
    if ($actual -ne $expected.ToLowerInvariant()) {
        throw "SHA-256 mismatch for $path. Expected $expected but got $actual"
    }
}
function VerifySource {
    $manifestFile = Join-Path $root 'files.sha256.json'
    $manifest = Get-Content -LiteralPath $manifestFile -Raw | ConvertFrom-Json
    $verified = 0
    foreach ($property in $manifest.PSObject.Properties) {
        $relative = [string]$property.Name
        $expected = [string]$property.Value
        if ($relative -match '(^|/)\.\.?(/|$)' -or [IO.Path]::IsPathRooted($relative)) {
            throw "Unsafe relative path in SHA manifest: $relative"
        }
        $target = Join-Path $root ($relative.Replace('/', '\'))
        VerifyHash $target $expected
        $verified += 1
    }
    Say "Verified $verified bundled source files (SHA-256)."
}
function TestPython([string]$candidate) {
    if ([string]::IsNullOrWhiteSpace($candidate) -or -not (Test-Path -LiteralPath $candidate -PathType Leaf)) { return $false }
    $probe = Join-Path $root 'python_probe.py'
    # Use a real file, NOT python -c with embedded quotation marks (PS 5.1 strips them).
    $output = & $candidate $probe 2>&1 | Out-String
    if ($LASTEXITCODE -eq 0 -and $output.Contains('PHOTOSORT_PY311_OK')) { return $true }
    return $false
}
function FindPython {
    $possible = New-Object 'System.Collections.Generic.List[string]'
    $possible.Add((Join-Path $env:LOCALAPPDATA 'Programs\Python\Python311\python.exe'))
    $possible.Add((Join-Path $env:ProgramFiles 'Python311\python.exe'))
    if (${env:ProgramFiles(x86)}) {
        $possible.Add((Join-Path ${env:ProgramFiles(x86)} 'Python311\python.exe'))
    }
    foreach ($keyPath in @('HKCU:\Software\Python\PythonCore\3.11\InstallPath',
                            'HKLM:\Software\Python\PythonCore\3.11\InstallPath',
                            'HKLM:\Software\WOW6432Node\Python\PythonCore\3.11\InstallPath')) {
        if (Test-Path $keyPath) {
            $entry = (Get-Item -Path $keyPath).GetValue('')
            if ($entry) { $possible.Add((Join-Path ([string]$entry) 'python.exe')) }
            $explicitExe = (Get-Item -Path $keyPath).GetValue('ExecutablePath')
            if ($explicitExe) { $possible.Add([string]$explicitExe) }
        }
    }
    # PATH/py launcher are optional; skip Store execution aliases that are not real Python.
    foreach ($commandName in @('python.exe','py.exe')) {
        $commands = @(Get-Command $commandName -ErrorAction SilentlyContinue)
        foreach ($command in $commands) {
            if ($command.Source -and $command.Source -notlike '*\WindowsApps\*' -and $commandName -eq 'python.exe') {
                $possible.Add([string]$command.Source)
            }
        }
    }
    foreach ($candidate in $possible) {
        if (TestPython $candidate) { return [string]$candidate }
    }
    return $null
}
function DownloadChecked([string]$url, [string]$destination, [string]$expected) {
    EnsureDirectory (Split-Path -Parent $destination)
    if (Test-Path -LiteralPath $destination -PathType Leaf) {
        try { VerifyHash $destination $expected; Say "Reusing verified download $(Split-Path -Leaf $destination)"; return }
        catch { Remove-Item -LiteralPath $destination -Force }
    }
    for ($attempt = 1; $attempt -le 5; $attempt++) {
        $partial = $destination + '.partial'
        try {
            Say "Downloading $(Split-Path -Leaf $destination), attempt $attempt/5..."
            Invoke-WebRequest -Uri $url -OutFile $partial -UseBasicParsing -TimeoutSec 1200 -ErrorAction Stop
            VerifyHash $partial $expected
            Move-Item -LiteralPath $partial -Destination $destination -Force
            return
        }
        catch {
            Remove-Item -LiteralPath $partial -Force -ErrorAction SilentlyContinue
            if ($attempt -eq 5) { throw }
            Start-Sleep -Seconds (5 * $attempt)
        }
    }
}
function EnsurePython {
    $candidate = FindPython
    if ($candidate) { Say "Found usable Python 3.11 x64: $candidate"; return $candidate }
    $installer = Join-Path $state 'downloads\python-3.11.9-amd64.exe'
    DownloadChecked $pythonUrl $installer $pythonHash
    $installDir = Join-Path $env:LOCALAPPDATA 'Programs\Python\Python311'
    Say "Installing Python 3.11.9 for current user at $installDir"
    $logPath = Join-Path $state 'python-install.log'
    $installerOptions = @('/quiet','InstallAllUsers=0','PrependPath=0','Include_launcher=0',
                           'Include_pip=1','Include_test=0',('TargetDir="' + $installDir + '"'),'/log', ('"' + $logPath + '"'))
    $process = Start-Process -FilePath $installer -ArgumentList $installerOptions -PassThru -Wait
    MustExit $process.ExitCode 'Python installer'
    $candidate = FindPython
    if (-not $candidate) {
        throw "Python installer finished, but 3.11 x64 could not be run. See $logPath and run DIAGNOSE-PYTHON.cmd."
    }
    Say "Python verified: $candidate"
    return $candidate
}
function EnsureVenv([string]$pythonExe) {
    if (-not (Test-Path -LiteralPath $venvPython)) {
        Say 'Creating independent virtual environment...'
        & $pythonExe -m venv (Join-Path $root '.venv')
        MustExit $LASTEXITCODE 'Python virtual environment creation'
    }
    & $venvPython (Join-Path $root 'python_probe.py')
    MustExit $LASTEXITCODE 'Virtual environment Python verification'
}
function EnsureWheels {
    $wheelhouse = Join-Path $state 'wheels'
    $cacheDir = Join-Path $state 'pypi-metadata-cache'
    $lock = Join-Path $state 'wheelhash-lock.txt'
    EnsureDirectory $wheelhouse
    EnsureDirectory $cacheDir
    Say 'Downloading Python binary wheels (retries enabled; existing wheelhouse retained)...'
    & $venvPython -m pip download --only-binary=:all: --prefer-binary --index-url https://pypi.org/simple `
        --timeout 90 --retries 6 -r (Join-Path $root 'requirements.txt') --dest $wheelhouse
    MustExit $LASTEXITCODE 'Python package download'
    Say 'Checking each wheel against PyPI publisher SHA-256 metadata...'
    & $venvPython (Join-Path $root 'verify_wheels.py') --wheels $wheelhouse --cache $cacheDir --lock $lock
    MustExit $LASTEXITCODE 'PyPI wheel verification'
    Say 'Installing only verified wheels, offline, with --require-hashes...'
    & $venvPython -m pip install --no-index --no-deps --find-links $wheelhouse --require-hashes -r $lock
    MustExit $LASTEXITCODE 'Hash-locked Python package installation'
    & $venvPython -m pip check
    MustExit $LASTEXITCODE 'Python dependency compatibility check'
}
function OllamaExe {
    $existing = Join-Path $runtime 'ollama\ollama.exe'
    if (Test-Path $existing) { return $existing }
    $found = @(Get-ChildItem -Path (Join-Path $runtime 'ollama') -Filter ollama.exe -Recurse -ErrorAction SilentlyContinue)
    if ($found.Count -gt 0) { return $found[0].FullName }
    return $null
}
function EnsureOllamaRuntime {
    $existing = OllamaExe
    if ($existing) { Say "Ollama runtime found: $existing"; return $existing }
    Say 'Locating current Ollama Windows standalone release and its GitHub-published hash...'
    $headers = @{'User-Agent'='PhotoSortAgent/1.0'; 'Accept'='application/vnd.github+json'}
    $release = Invoke-RestMethod -Uri 'https://api.github.com/repos/ollama/ollama/releases/latest' `
                   -Headers $headers -TimeoutSec 120
    $asset = @($release.assets | Where-Object { $_.name -eq 'ollama-windows-amd64.zip' }) | Select-Object -First 1
    if (-not $asset) { throw 'Official Ollama GitHub release has no ollama-windows-amd64.zip asset.' }
    $digest = [string]$asset.digest
    if ($digest -match '^sha256:([a-fA-F0-9]{64})$') {
        $expected = $Matches[1]
    }
    else {
        throw 'GitHub release API did not publish a valid SHA-256 digest; refusing unverified download.'
    }
    $archive = Join-Path $state 'downloads\ollama-windows-amd64.zip'
    DownloadChecked ([string]$asset.browser_download_url) $archive $expected
    $target = Join-Path $runtime 'ollama'
    EnsureDirectory $target
    Say 'Extracting local Ollama runtime...'
    Expand-Archive -LiteralPath $archive -DestinationPath $target -Force
    $exe = OllamaExe
    if (-not $exe) { throw 'Ollama archive verified but ollama.exe was not found after extraction.' }
    return $exe
}
function OllamaAvailable {
    try {
        $null = Invoke-RestMethod -Uri 'http://127.0.0.1:11434/api/tags' -TimeoutSec 3
        return $true
    }
    catch { return $false }
}
function StartOllama([string]$exe) {
    $env:OLLAMA_HOST = '127.0.0.1:11434'
    $env:OLLAMA_MODELS = Join-Path $runtime 'ollama-models'
    EnsureDirectory $env:OLLAMA_MODELS
    if (OllamaAvailable) { Say 'Ollama local server already running.'; return }
    Say 'Starting local Ollama server...'
    $stdout = Join-Path $state 'ollama-stdout.log'
    $stderr = Join-Path $state 'ollama-stderr.log'
    $null = Start-Process -FilePath $exe -ArgumentList 'serve' -PassThru -WindowStyle Hidden `
             -RedirectStandardOutput $stdout -RedirectStandardError $stderr
    for ($attempt = 1; $attempt -le 75; $attempt++) {
        if (OllamaAvailable) { Say 'Ollama local API is ready.'; return }
        Start-Sleep -Seconds 2
    }
    throw "Ollama local server failed to start. See $stderr"
}
function EnsureOllamaModel([string]$exe) {
    StartOllama $exe
    Say 'Pulling Gemma 3 4B vision model (model manager validates its downloaded blobs)...'
    & $exe pull gemma3:4b
    MustExit $LASTEXITCODE 'Ollama model download'
    & $exe show gemma3:4b | Out-Null
    MustExit $LASTEXITCODE 'Ollama model verification'
    Say 'Ollama model ready: gemma3:4b'
}
function InstallApp {
    VerifySource
    EnsureDirectory $state
    EnsureDirectory $runtime
    $pythonExe = EnsurePython
    EnsureVenv $pythonExe
    if (-not (Test-Path -LiteralPath $marker -PathType Leaf)) {
        EnsureWheels
        Say 'Fetching/verifying local OpenCLIP model usability...'
        & $venvPython (Join-Path $root 'preflight_openclip.py')
        MustExit $LASTEXITCODE 'OpenCLIP model initialization'
        if ($edition -eq '0.2') {
            $ollama = EnsureOllamaRuntime
            EnsureOllamaModel $ollama
        }
        Set-Content -LiteralPath $marker -Value ("PhotoSort edition $edition installed " + (Get-Date -Format s)) -Encoding UTF8
        Say 'Installation finished. RUN.cmd will not repeat downloads.'
    }
    else {
        Say 'Previous complete installation detected; setup downloads skipped.'
    }
}
function RunApp {
    VerifySource
    if (-not (Test-Path -LiteralPath $marker -PathType Leaf) -or -not (Test-Path -LiteralPath $venvPython)) {
        throw 'Not installed yet. Double-click INSTALL.cmd first, or START.cmd for installation plus launch.'
    }
    if ($edition -eq '0.2') {
        $ollama = OllamaExe
        if (-not $ollama) { throw 'Ollama runtime missing. Delete installation-complete.txt and rerun INSTALL.cmd.' }
        StartOllama $ollama
    }
    $env:PHOTOSORT_EDITION = $edition
    Say "Opening local UI at http://127.0.0.1:$port (Ctrl+C to stop)."
    & $venvPython -m streamlit run (Join-Path $root 'app.py') --server.address 127.0.0.1 `
        --server.port $port --server.headless false --browser.gatherUsageStats false
    MustExit $LASTEXITCODE 'PhotoSort interface'
}

try {
    Say 'Windows PowerShell 5.1-safe installer loaded (no admin privileges required).'
    if ($Mode -eq 'Install' -or $Mode -eq 'InstallRun') { InstallApp }
    if ($Mode -eq 'Run' -or $Mode -eq 'InstallRun') { RunApp }
    exit 0
}
catch {
    Write-Host ('[FAILED] ' + $_.Exception.Message) -ForegroundColor Red
    Write-Host ('[DETAIL] ' + $_.ScriptStackTrace) -ForegroundColor Yellow
    exit 1
}
