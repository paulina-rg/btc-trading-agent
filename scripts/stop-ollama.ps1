$ErrorActionPreference = 'Stop'
$state011 = 'D:\AI-Dev\ollama\logs\btc-agent-process.json'
if (-not (Test-Path -LiteralPath $state011)) { throw 'No project process record' }
$record011 = Get-Content -Raw -LiteralPath $state011 | ConvertFrom-Json
$expected011 = 'D:\AI-Dev\ollama\app\ollama.exe'
if ($record011.executable -ne $expected011) { throw 'Unexpected executable in record' }
$process011 = Get-Process -Id $record011.pid -ErrorAction SilentlyContinue
if ($process011) {
    if ($process011.Path -ne $expected011 -or $process011.StartTime.ToUniversalTime().ToString('O') -ne $record011.started_utc) {
        throw 'PID identity mismatch; refusing to stop'
    }
    Stop-Process -Id $process011.Id
    $process011.WaitForExit(10000) | Out-Null
    if (-not $process011.HasExited) { throw 'Process still active; record retained' }
}
# Solo registro propio, ruta literal comprobada; no pesos, logs ni archivos personales.
Remove-Item -LiteralPath $state011
Write-Output 'Project Ollama process stopped. Model files retained.'
