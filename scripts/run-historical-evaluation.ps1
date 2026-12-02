param(
    [ValidateSet('Preflight', 'ModelPreflight', 'Start', 'Status', 'Pause', 'Resume', 'Verify', 'Export', 'ResolveUncertain')]
    [string]$Action = 'Preflight',
    [string]$ExperimentId,
    [string]$Authorization,
    [string]$Resolution,
    [string]$Archive = 'D:\AI-Dev\datasets\btc-trading-agent\Avance_1_Capitulo_7.zip',
    [string]$Extended = 'D:\AI-Dev\datasets\btc-trading-agent\BTCUSDT_daily_processed_extended.csv'
)
$ErrorActionPreference = 'Stop'
$projectRoot = Split-Path -Parent $PSScriptRoot
$pythonPath = Join-Path $projectRoot '.venv\Scripts\python.exe'
if (-not (Test-Path -LiteralPath $pythonPath -PathType Leaf)) { throw 'Existing project Python is required' }
$arguments = @('-X', 'utf8', '-m', 'app.replay.manual', $Action, '--archive', $Archive, '--extended', $Extended)
if ($ExperimentId) { $arguments += @('--experiment-id', $ExperimentId) }
if ($Authorization) { $arguments += @('--authorization', [IO.Path]::GetFullPath($Authorization)) }
if ($Resolution) { $arguments += @('--resolution', [IO.Path]::GetFullPath($Resolution)) }
$previousTemp = $env:TEMP
$previousTmp = $env:TMP
$taskTemp = Join-Path $projectRoot '.cache\historical-evaluation'
New-Item -ItemType Directory -Force -Path $taskTemp | Out-Null
try {
    $env:TEMP = $taskTemp
    $env:TMP = $taskTemp
    Push-Location (Join-Path $projectRoot 'backend')
    try { & $pythonPath @arguments; $resultCode = $LASTEXITCODE }
    finally { Pop-Location }
}
finally {
    $env:TEMP = $previousTemp
    $env:TMP = $previousTmp
}
exit $resultCode
