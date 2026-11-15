#Requires -Version 5.1
# Keep this script ASCII so Windows PowerShell 5.1 reads it consistently.
$ErrorActionPreference = "Stop"

try {
    if ($env:OS -ne "Windows_NT") {
        throw "This script requires Windows. Use setup_macos.sh on Mac."
    }

    $ProjectDir = $PSScriptRoot
    $ExpectedPython = (Get-Content -LiteralPath (Join-Path $ProjectDir ".python-version") -Raw).Trim()
    $Requirements = Join-Path $ProjectDir "requirements.txt"
    $VenvDir = Join-Path $ProjectDir ".venv"
    $VenvPython = Join-Path $VenvDir "Scripts\python.exe"
    $ToolsDir = Join-Path $ProjectDir ".tools"

    # Choose the native 64-bit Windows architecture even from a 32-bit shell.
    $OsArchitecture = $env:PROCESSOR_ARCHITECTURE
    if ($env:PROCESSOR_ARCHITEW6432) {
        $OsArchitecture = $env:PROCESSOR_ARCHITEW6432
    }
    switch ($OsArchitecture) {
        "AMD64" {
            $UvTarget = "x86_64-pc-windows-msvc"
            $UvSha256 = "529e78a9cec6cd7e3e014f7ecd8bda0c113969d4ed0f2efeedb85c30943325b8"
        }
        "ARM64" {
            $UvTarget = "aarch64-pc-windows-msvc"
            $UvSha256 = "59e6d919bed1f72035e622a7c930058f08a8931c4c78ceaf9f56e7fb74dd2c48"
        }
        default { throw "A 64-bit Windows x64 or ARM64 system is required." }
    }

    # uv downloads a managed CPython and synchronizes exact package versions.
    $UvVersion = "0.13.8"
    $UvDir = Join-Path $ToolsDir "uv-$UvVersion-$UvTarget"
    $UvExe = Join-Path $UvDir "uv.exe"
    if (-not (Test-Path -LiteralPath $UvExe)) {
        Write-Host "[1/4] Downloading uv $UvVersion..."
        $DownloadDir = Join-Path ([IO.Path]::GetTempPath()) ("csma-setup-" + [Guid]::NewGuid().ToString("N"))
        New-Item -ItemType Directory -Path $DownloadDir | Out-Null
        try {
            $Archive = Join-Path $DownloadDir "uv.zip"
            $Url = "https://github.com/astral-sh/uv/releases/download/$UvVersion/uv-$UvTarget.zip"
            [Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
            Invoke-WebRequest -Uri $Url -OutFile $Archive -UseBasicParsing
            if ((Get-FileHash -LiteralPath $Archive -Algorithm SHA256).Hash.ToLowerInvariant() -ne $UvSha256) {
                throw "The downloaded uv archive failed SHA-256 verification."
            }
            Expand-Archive -LiteralPath $Archive -DestinationPath $UvDir -Force
        }
        finally {
            Remove-Item -LiteralPath $DownloadDir -Recurse -Force
        }
    }

    & $UvExe --version
    if ($LASTEXITCODE -ne 0) { throw "Unable to run the environment installer." }

    $env:UV_PYTHON_INSTALL_DIR = Join-Path $ToolsDir "python"
    $env:UV_CACHE_DIR = Join-Path $env:LOCALAPPDATA "csma-cd-simulation\uv-cache"

    Write-Host "[2/4] Preparing CPython $ExpectedPython..."
    if (Test-Path -LiteralPath $VenvDir) {
        if (-not (Test-Path -LiteralPath $VenvPython)) {
            throw "Existing .venv is not usable on Windows. Rename it before running setup again."
        }
        $Probe = "import sys, struct, sysconfig; sys.exit(0 if sys.implementation.name == 'cpython' and '.'.join(map(str, sys.version_info[:3])) == '$ExpectedPython' and sys.version_info.releaselevel == 'final' and struct.calcsize('P') == 8 and not sysconfig.get_config_var('Py_GIL_DISABLED') else 1)"
        & $VenvPython -c $Probe
        if ($LASTEXITCODE -ne 0) {
            throw "Existing .venv does not match CPython $ExpectedPython. Rename it before running setup again."
        }
    }
    else {
        & $UvExe venv --python "cpython-$ExpectedPython" --managed-python $VenvDir
        if ($LASTEXITCODE -ne 0) { throw "Failed to download Python or create .venv." }
    }

    Write-Host "[3/4] Installing the team's exact package versions..."
    & $UvExe pip sync --python $VenvPython --only-binary ":all:" $Requirements
    if ($LASTEXITCODE -ne 0) { throw "Package installation failed." }

    # The shared checker uses pip check; ensurepip comes with managed CPython.
    & $VenvPython -m ensurepip --upgrade
    if ($LASTEXITCODE -ne 0) { throw "Failed to prepare pip for environment validation." }

    Write-Host "[4/4] Checking Python, dependencies, CSV and PNG rendering..."
    & $VenvPython (Join-Path $ProjectDir "check_environment.py")
    if ($LASTEXITCODE -ne 0) { throw "Environment validation failed." }

    Write-Host ""
    Write-Host "Setup passed. Select this interpreter in your editor:"
    Write-Host $VenvPython
    exit 0
}
catch {
    [Console]::Error.WriteLine("Setup failed: " + $_.Exception.Message)
    exit 1
}
