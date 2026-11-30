param([ValidateSet('compatibility','known','new')][string]$Suite = 'compatibility')
$ErrorActionPreference = 'Stop'
$root0112 = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot '..'))
$stamp0112 = [DateTime]::UtcNow.ToString('yyyyMMddTHHmmssfff')
$runtimePath0112 = Join-Path $root0112 "docs\evidence\llm-011.7-runtime-$stamp0112.json"
$outputPath0112 = Join-Path $root0112 "docs\evidence\llm-011.7-$Suite.json"
$samples0112 = @()
1..3 | ForEach-Object {
    $samples0112 += @{utc=[DateTime]::UtcNow.ToString('O'); available_kib=(Get-CimInstance Win32_OperatingSystem).FreePhysicalMemory}
    if ($_ -lt 3) { Start-Sleep -Seconds 1 }
}
$report0112 = @{suite=$Suite; preflight_samples=$samples0112; inference_started=$false; download_performed=$false; incident=$null}
$serverRecord0112 = $null
$child0112 = $null
$watch0112=@()
$startAttempted0112=$false
$previousEnvironment0112=@{}
foreach ($name0112 in @('TEMP','TMP','OLLAMA_HOST')) { $previousEnvironment0112[$name0112]=[Environment]::GetEnvironmentVariable($name0112,'Process') }
function Test-OwnServer0112 {
    if (-not $serverRecord0112 -or -not (Test-Path D:\AI-Dev\ollama\logs\btc-agent-process.json)) { return $false }
    $current0112=Get-Content -Raw D:\AI-Dev\ollama\logs\btc-agent-process.json | ConvertFrom-Json
    return ($current0112.pid -eq $serverRecord0112.pid -and $current0112.started_utc -eq $serverRecord0112.started_utc -and $current0112.executable -eq 'D:\AI-Dev\ollama\app\ollama.exe')
}
try {
    $minimum0112=($samples0112 | ForEach-Object { [long]$_.available_kib } | Measure-Object -Minimum).Minimum
    if ($minimum0112 -lt (5100273664/1KB)) {
        $report0112.incident='precondition_below_4_75_GiB_physical_memory'
        throw 'Resource precondition failed: no server, download or inference started'
    }
    if ([IO.DriveInfo]::new('C:\').AvailableFreeSpace -lt 4GB) { throw 'C below minimum' }
    if ([IO.DriveInfo]::new('D:\').AvailableFreeSpace -lt 5GB) { throw 'D insufficient for approximately 2.5 GB download plus temporary margin' }
    if (-not (Test-Path -LiteralPath D:\AI-Dev\ollama\models)) { throw 'Required D: model directory missing' }
    if (Get-Process *ollama*,llama-server -ErrorAction SilentlyContinue) { throw 'Existing Ollama process: do not reuse or stop another process' }
    if (Get-NetTCPConnection -LocalPort 11434 -State Listen -ErrorAction SilentlyContinue) { throw 'Port in use' }
    if (Test-Path -LiteralPath $outputPath0112) { throw 'Evidence already exists; no automatic retries or overwrite' }
    if (Test-Path -LiteralPath D:\AI-Dev\ollama\logs\btc-agent-process.json) { throw 'Existing process record: inspect ownership first' }
    $profile0112=Get-Content -Raw -Encoding UTF8 (Join-Path $root0112 'config\llm-qwen3-4b-2048-grounded-v1.json') | ConvertFrom-Json
    if ($profile0112.tag -ne 'qwen3:4b-instruct-2507-q4_K_M' -or $profile0112.digest -notmatch '^[0-9a-f]{64}$' -or $profile0112.operational_use_authorized -ne $false) { throw 'Installed identity not explicitly pinned; no automatic pull or activation' }
    $startAttempted0112=$true
    & (Join-Path $PSScriptRoot 'start-ollama.ps1')
    $serverRecord0112=Get-Content -Raw D:\AI-Dev\ollama\logs\btc-agent-process.json | ConvertFrom-Json
    $report0112.server_pid=$serverRecord0112.pid
    $report0112.server_record=$serverRecord0112
    $report0112.effective_options=$profile0112.generation
    $env:TEMP='D:\AI-Dev\temp'
    $env:TMP=$env:TEMP
    $python0112=Join-Path $root0112 '.venv\Scripts\python.exe'
    $out0112="D:\AI-Dev\ollama\logs\0117-$stamp0112.out.log"
    $err0112="D:\AI-Dev\ollama\logs\0117-$stamp0112.err.log"
    $child0112=Start-Process -FilePath $python0112 -ArgumentList '-m','app.llm.diagnostics','--profile','qwen3-4b-2048-grounded-v1','--methodology','011.7','--suite',$Suite,'--output',$outputPath0112 -WorkingDirectory (Join-Path $root0112 'backend') -WindowStyle Hidden -PassThru -RedirectStandardOutput $out0112 -RedirectStandardError $err0112
    $handle0112=$child0112.Handle
    $report0112.diagnostic_process_started=$true
    $report0112.inference_started=$null # Consultar evidencia del hijo; arrancarlo no prueba inferencia.
    $watch0112=@()
    while (-not $child0112.HasExited) {
        $free0112=(Get-CimInstance Win32_OperatingSystem).FreePhysicalMemory
        if ($free0112 -lt (1.5GB/1KB)) {
            $watch0112+=@{utc=[DateTime]::UtcNow.ToString('O'); available_kib=$free0112; diagnostic_queries_skipped=$true}
            $report0112.incident='memory_below_1_5_GiB_evaluation_interrupted'
            if (Test-OwnServer0112) { & (Join-Path $PSScriptRoot 'stop-ollama.ps1') }
            if (-not $child0112.WaitForExit(2000)) { $child0112.Kill(); $child0112.WaitForExit() }
            break
        }
        $runner0112=@(Get-CimInstance Win32_Process -Filter "ParentProcessId=$($serverRecord0112.pid)" | Where-Object { $_.ExecutablePath -like 'D:\AI-Dev\ollama\app\*' })
        $pids0112=@($serverRecord0112.pid)+@($runner0112 | ForEach-Object ProcessId)
        $processes0112=@(Get-Process -Id $pids0112 -ErrorAction SilentlyContinue)
        $running0113=$null
        try { $running0113=Invoke-RestMethod -Uri 'http://127.0.0.1:11434/api/ps' -TimeoutSec 1 } catch { }
        $watch0112+=@{utc=[DateTime]::UtcNow.ToString('O'); available_kib=$free0112; working_set_bytes=($processes0112 | Measure-Object WorkingSet64 -Sum).Sum; private_bytes=($processes0112 | Measure-Object PrivateMemorySize64 -Sum).Sum; running_models=$running0113}
        Start-Sleep -Seconds 1
    }
    $child0112.WaitForExit()
    $report0112.native_exit_code=$child0112.ExitCode
    $report0112.watch_samples=$watch0112
} catch {
    if (-not $report0112.incident) { $report0112.incident='precondition_identity_or_execution_failure' }
    Write-Output 'Diagnostic blocked or interrupted; see sanitized runtime evidence.'
} finally {
    # Recuperar identidad si start falló después de crear el proceso/registro propio.
    if ($startAttempted0112 -and -not $serverRecord0112 -and (Test-Path D:\AI-Dev\ollama\logs\btc-agent-process.json)) {
        $created0112=Get-Content -Raw D:\AI-Dev\ollama\logs\btc-agent-process.json | ConvertFrom-Json
        $owner0112=Get-CimInstance Win32_Process -Filter "ProcessId=$($created0112.pid)"
        if ($owner0112.ParentProcessId -eq $PID -and $owner0112.ExecutablePath -eq 'D:\AI-Dev\ollama\app\ollama.exe') { $serverRecord0112=$created0112 }
    }
    if (Test-OwnServer0112) {
        try {
            $env:OLLAMA_HOST='127.0.0.1:11434'
            $cleanupFree0114=(Get-CimInstance Win32_OperatingSystem).FreePhysicalMemory
            if ($null -ne $cleanupFree0114 -and $cleanupFree0114 -ge (1.5GB/1KB)) {
                $unload0112=Start-Process -FilePath D:\AI-Dev\ollama\app\ollama.exe -ArgumentList 'stop','qwen3:4b-instruct-2507-q4_K_M' -WindowStyle Hidden -PassThru -Wait -RedirectStandardOutput "D:\AI-Dev\ollama\logs\0117-$stamp0112-unload.out.log" -RedirectStandardError "D:\AI-Dev\ollama\logs\0117-$stamp0112-unload.err.log"
                $report0112.unload_exit_code=$unload0112.ExitCode
            }
        } finally { & (Join-Path $PSScriptRoot 'stop-ollama.ps1') }
    }
    if ($child0112 -and -not $child0112.HasExited -and -not $child0112.WaitForExit(2000)) { $child0112.Kill(); $child0112.WaitForExit() }
    $report0112.storage_after=@('C:\','D:\' | ForEach-Object { $disk0113=[IO.DriveInfo]::new($_); @{drive=$_;available_bytes=$disk0113.AvailableFreeSpace} })
    $report0112.watch_samples=$watch0112
    $report0112.memory_after_cleanup_kib=(Get-CimInstance Win32_OperatingSystem).FreePhysicalMemory
    foreach ($name0112 in $previousEnvironment0112.Keys) { [Environment]::SetEnvironmentVariable($name0112,$previousEnvironment0112[$name0112],'Process') }
    [IO.File]::WriteAllText($runtimePath0112,($report0112 | ConvertTo-Json -Depth 10),[Text.UTF8Encoding]::new($false))
    Write-Output $runtimePath0112
}
if ($report0112.incident) { exit 1 }
exit $report0112.native_exit_code
