<#
.SYNOPSIS
    Starts the MarketMind backend and frontend and opens the app in the browser.
.DESCRIPTION
    The first run creates the Python environment and installs all dependencies. Later runs
    install again only when a dependency file changed. Press Ctrl+C to stop both servers.
.EXAMPLE
    powershell -ExecutionPolicy Bypass -File .\start.ps1
#>
param(
    # Install dependencies and stop without starting the servers.
    [switch]$SetupOnly,
    # Do not open the browser.
    [switch]$NoBrowser
)

$ErrorActionPreference = 'Stop'
$backend = Join-Path $PSScriptRoot 'backend'
$frontend = Join-Path $PSScriptRoot 'frontend'
$venv = Join-Path $backend '.venv'
$python = Join-Path $venv 'Scripts\python.exe'
$backendUrl = 'http://127.0.0.1:8000/api/health'
$appUrl = 'http://localhost:3000'

function Find-Python {
    # A missing Python can print errors here. They must not stop the search.
    $ErrorActionPreference = 'Continue'
    foreach ($candidate in @(@('py', '-3'), @('python'))) {
        $exe = $candidate[0]
        $arguments = @($candidate | Select-Object -Skip 1)
        if (-not (Get-Command $exe -ErrorAction SilentlyContinue)) { continue }
        & $exe @arguments -c 'import sys; sys.exit(sys.version_info < (3, 12))' 2>$null
        if ($LASTEXITCODE -eq 0) { return $candidate }
    }
    # uv keeps its Python versions off the PATH. Prefer 3.13, then accept any newer one.
    $uv = Get-Command uv, (Join-Path $HOME '.local\bin\uv.exe') -ErrorAction SilentlyContinue |
        Select-Object -First 1
    if ($uv) {
        foreach ($request in @('3.13', '>=3.12')) {
            $found = & $uv.Source python find --system --no-python-downloads $request 2>$null
            if ($LASTEXITCODE -eq 0 -and $found) { return $found }
        }
    }
    throw 'Python 3.12 or newer was not found. Install it with: winget install Python.Python.3.13'
}

function Assert-Node {
    if (-not (Get-Command node -ErrorAction SilentlyContinue)) {
        throw 'Node.js was not found. Install it with: winget install OpenJS.NodeJS.LTS'
    }
    $version = [version]((node --version).TrimStart('v') -replace '-.*$', '')
    if ($version -lt [version]'20.9.0') {
        throw "Node.js 20.9 or newer is needed, but version $version is installed."
    }
}

function Invoke-Checked([string]$What, [scriptblock]$Command) {
    & $Command
    if ($LASTEXITCODE -ne 0) { throw "$What failed. See the messages above." }
}

# Run an installation only if its dependency files changed since the last successful run.
function Install-IfChanged([string]$Name, [string[]]$Files, [string]$Marker, [scriptblock]$Install) {
    $hash = ($Files | ForEach-Object { (Get-FileHash $_).Hash }) -join ' '
    if ((Test-Path $Marker) -and (Get-Content $Marker -Raw).Trim() -eq $hash) { return }
    Write-Host "Installing $Name dependencies. This can take a few minutes."
    & $Install
    Set-Content -Path $Marker -Value $hash
}

function Assert-PortFree([int]$Port) {
    $client = New-Object System.Net.Sockets.TcpClient
    try {
        $client.Connect('127.0.0.1', $Port)
    } catch {
        return
    } finally {
        $client.Dispose()
    }
    throw "Port $Port is already in use. Close the program that uses it. It may be MarketMind itself."
}

function Wait-ForUrl([string]$Url, [string]$Name, $Process) {
    $deadline = (Get-Date).AddSeconds(90)
    while ((Get-Date) -lt $deadline) {
        if ($Process.HasExited) { throw "The $Name stopped unexpectedly. See the messages above." }
        try {
            Invoke-WebRequest -Uri $Url -UseBasicParsing -TimeoutSec 30 | Out-Null
            return
        } catch {
            Start-Sleep -Milliseconds 500
        }
    }
    throw "The $Name did not answer within 90 seconds."
}

$processes = @()
$exitCode = 0
try {
    Assert-Node
    if (-not (Test-Path $python)) {
        # @() keeps a single result an array.
        $launcher = @(Find-Python)
        $exe = $launcher[0]
        $arguments = @($launcher | Select-Object -Skip 1)
        Invoke-Checked 'Creating the Python environment' { & $exe @arguments -m venv $venv }
    }
    $requirements = @('requirements.txt', 'requirements-dev.txt') | ForEach-Object { Join-Path $backend $_ }
    Install-IfChanged 'backend' $requirements (Join-Path $venv 'installed.txt') {
        Invoke-Checked 'pip install' {
            & $python -m pip install --disable-pip-version-check -r $requirements[1]
        }
    }
    $lockFile = Join-Path $frontend 'package-lock.json'
    Install-IfChanged 'frontend' @($lockFile) (Join-Path $frontend 'node_modules\.installed') {
        Push-Location $frontend
        try { Invoke-Checked 'npm ci' { npm.cmd ci } } finally { Pop-Location }
    }
    $envFile = Join-Path $backend '.env'
    if (-not (Test-Path $envFile)) { Copy-Item (Join-Path $backend '.env.example') $envFile }

    if ($SetupOnly) {
        Write-Host 'Setup is complete.'
    } else {
        Assert-PortFree 8000
        Assert-PortFree 3000

        $server = Start-Process $python -ArgumentList '-m uvicorn app.main:app --reload --port 8000' `
            -WorkingDirectory $backend -NoNewWindow -PassThru
        $processes += $server
        Wait-ForUrl $backendUrl 'backend' $server

        $web = Start-Process 'npm.cmd' -ArgumentList 'run dev' `
            -WorkingDirectory $frontend -NoNewWindow -PassThru
        $processes += $web
        Wait-ForUrl $appUrl 'frontend' $web

        Write-Host ''
        Write-Host "MarketMind is running at $appUrl" -ForegroundColor Green
        Write-Host 'Press Ctrl+C to stop it.'
        if (-not $NoBrowser) { Start-Process $appUrl }

        while (-not ($server.HasExited -or $web.HasExited)) { Start-Sleep -Seconds 1 }
        throw 'One of the servers stopped. See the messages above.'
    }
} catch {
    Write-Host $_.Exception.Message -ForegroundColor Red
    $exitCode = 1
} finally {
    # Both servers start child processes, so stop the whole process tree.
    $ErrorActionPreference = 'Continue'
    foreach ($process in $processes) {
        if (-not $process.HasExited) { taskkill.exe /PID $process.Id /T /F 2>&1 | Out-Null }
    }
}
exit $exitCode
