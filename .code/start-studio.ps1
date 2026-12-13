$ErrorActionPreference = 'Stop'
$project = Split-Path -Parent $PSScriptRoot
$frontend = Join-Path $project 'frontend'
$logs = Join-Path $project 'data/studio-logs'
$python = if ($env:PROJECT2_PYTHON) { $env:PROJECT2_PYTHON } else { 'D:\Python312\python.exe' }
New-Item -ItemType Directory -Force -Path $logs | Out-Null

function Get-LocalResponse($url) {
    try { Invoke-WebRequest -Uri $url -UseBasicParsing -TimeoutSec 2 -NoProxy } catch { $null }
}

function Start-StudioService($name, $url, $command, $arguments, $directory, $timeout) {
    if (Get-LocalResponse $url) { return }
    $process = Start-Process -FilePath $command -ArgumentList $arguments -WorkingDirectory $directory `
        -WindowStyle Hidden -PassThru -RedirectStandardOutput (Join-Path $logs "$name.stdout.log") `
        -RedirectStandardError (Join-Path $logs "$name.stderr.log")
    $deadline = (Get-Date).AddSeconds($timeout)
    do {
        if (Get-LocalResponse $url) { return }
        $process.Refresh()
        if ($process.HasExited) { break }
        Start-Sleep -Seconds 2
    } while ((Get-Date) -lt $deadline)
    throw "$name did not start. Check $(Join-Path $logs "$name.stderr.log")."
}

if (-not (Test-Path -LiteralPath (Join-Path $frontend 'dist/index.html'))) {
    throw 'Build the frontend first with npm.cmd --prefix frontend run build.'
}

$comfyScript = '"{0}"' -f (Join-Path $PSScriptRoot 'start-comfy.ps1')
Start-StudioService 'comfy' 'http://127.0.0.1:8188/queue' 'pwsh.exe' `
    @('-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', $comfyScript) $project 150
Start-StudioService 'api' 'http://127.0.0.1:8001/api/health' $python `
    @('-B', '-m', 'uvicorn', 'backend.main:app', '--host', '127.0.0.1', '--port', '8001') $project 35
Start-StudioService 'web' 'http://127.0.0.1:5173/' 'node.exe' `
    @('node_modules/vite/bin/vite.js', 'preview') $frontend 25

$health = Invoke-RestMethod 'http://127.0.0.1:5173/api/health' -TimeoutSec 5 -NoProxy
if ($health.comfyui -ne 'connected') { throw 'The website is online but ComfyUI is unavailable.' }
Write-Output 'Jingwu Studio: http://127.0.0.1:5173/'
