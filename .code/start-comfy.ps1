$ErrorActionPreference = 'Stop'
$project = Split-Path -Parent $PSScriptRoot
$portable = if ($env:PROJECT2_COMFY_HOME) { $env:PROJECT2_COMFY_HOME } else { 'D:\ComfyUI\ComfyUI_windows_portable' }
$runtime = Join-Path $project 'data\comfy'
$inputPath = Join-Path $runtime 'input'
$outputPath = Join-Path $runtime 'output'
$tempPath = Join-Path $runtime 'temp'
$userPath = Join-Path $runtime 'user'
New-Item -ItemType Directory -Force -Path $inputPath,$outputPath,$tempPath,$userPath | Out-Null
Push-Location -LiteralPath $portable
try {
    & '.\python_embeded\python.exe' -B -s 'ComfyUI\main.py' --windows-standalone-build --listen 127.0.0.1 --port 8188 --input-directory $inputPath --output-directory $outputPath --temp-directory $tempPath --user-directory $userPath
} finally {
    Pop-Location
}
