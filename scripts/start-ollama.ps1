$ErrorActionPreference = 'Stop'
$app011 = 'D:\AI-Dev\ollama\app\ollama.exe'
$models011 = 'D:\AI-Dev\ollama\models'
$logs011 = 'D:\AI-Dev\ollama\logs'
$temp011 = 'D:\AI-Dev\temp'
$state011 = Join-Path $logs011 'btc-agent-process.json'
foreach ($path011 in @($app011, $models011, $logs011, $temp011)) {
    if (-not (Test-Path -LiteralPath $path011)) { throw "Required path missing: $path011" }
}
foreach ($disk011 in @('C:\', 'D:\')) {
    $drive011 = [System.IO.DriveInfo]::new($disk011)
    if (-not $drive011.IsReady) { throw 'Storage unavailable' }
    if ($disk011 -eq 'C:\' -and $drive011.AvailableFreeSpace -lt 4GB) {
        throw 'C: below authorized 4 GiB minimum'
    }
    Write-Output "$disk011 free bytes: $($drive011.AvailableFreeSpace)"
}
# Socket comprobado sin depender de CIM; no se reutiliza un servidor ajeno.
$probe011 = [System.Net.Sockets.TcpListener]::new([System.Net.IPAddress]::Loopback, 11434)
try { $probe011.Start() } finally { $probe011.Stop() }
if (Test-Path -LiteralPath $state011) { throw 'Process record exists; inspect before starting' }
$variables011 = @{
    OLLAMA_HOST = '127.0.0.1:11434'; OLLAMA_MODELS = $models011
    OLLAMA_NO_CLOUD = '1'; OLLAMA_NUM_PARALLEL = '1'
    OLLAMA_MAX_LOADED_MODELS = '1'; TEMP = $temp011; TMP = $temp011
    OLLAMA_VULKAN = '0'; CUDA_VISIBLE_DEVICES = '-1'
}
$prior011 = @{}
try {
    foreach ($name011 in $variables011.Keys) {
        $prior011[$name011] = [Environment]::GetEnvironmentVariable($name011, 'Process')
        [Environment]::SetEnvironmentVariable($name011, $variables011[$name011], 'Process')
    }
    $stamp011 = [DateTime]::UtcNow.ToString('yyyyMMddTHHmmssfff')
    $out011 = Join-Path $logs011 "serve-$stamp011.out.log"
    $err011 = Join-Path $logs011 "serve-$stamp011.err.log"
    $process011 = Start-Process -FilePath $app011 -ArgumentList 'serve' -WindowStyle Hidden -PassThru -RedirectStandardOutput $out011 -RedirectStandardError $err011
    @{ pid = $process011.Id; executable = $app011
       started_utc = $process011.StartTime.ToUniversalTime().ToString('O')
       stdout = $out011; stderr = $err011 } | ConvertTo-Json | Set-Content -Encoding UTF8 -LiteralPath $state011
} finally {
    foreach ($name011 in $prior011.Keys) {
        [Environment]::SetEnvironmentVariable($name011, $prior011[$name011], 'Process')
    }
}
$ready011 = $false
for ($attempt011 = 0; $attempt011 -lt 30; $attempt011++) {
    if ($process011.HasExited) { throw 'Project Ollama process exited; inspect local logs' }
    try {
        $version011 = Invoke-RestMethod -Uri 'http://127.0.0.1:11434/api/version' -TimeoutSec 1
        $ready011 = $true
        break
    } catch { Start-Sleep -Milliseconds 500 }
}
if (-not $ready011) { throw 'Ollama not ready; process record retained for safe stop' }
$listeners011 = @(Get-NetTCPConnection -LocalPort 11434 -State Listen -ErrorAction Stop)
if ($listeners011.Count -ne 1 -or $listeners011[0].LocalAddress -ne '127.0.0.1' -or $listeners011[0].OwningProcess -ne $process011.Id) {
    throw 'Listening socket does not match project process and loopback'
}
if (-not (Select-String -Quiet -LiteralPath $err011 -SimpleMatch 'Ollama cloud disabled: true')) {
    throw 'Cloud-disabled confirmation missing; inspect and stop project process'
}
Write-Output "Project Ollama PID $($process011.Id), version $($version011.version), http://127.0.0.1:11434"
Write-Output "Models: $models011; cloud disabled by process environment; verify logs and listening socket."
if ([System.IO.DriveInfo]::new('C:\').AvailableFreeSpace -lt 4GB) { throw 'C: below minimum after start; stop project process' }
