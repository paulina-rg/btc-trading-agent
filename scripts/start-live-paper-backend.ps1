# Deliberate operational factory. Starting this launcher does not press START.
$ErrorActionPreference = 'Stop'
$repo016 = Split-Path -Parent $PSScriptRoot
$python016 = Join-Path $repo016 '.venv\Scripts\python.exe'
$previous016 = @{}
foreach ($name016 in @('AUTH_ENABLED', 'ADMIN_AUTH_SECRET', 'LLM_GATEWAY_API_KEY', 'TEMP', 'TMP')) {
    $previous016[$name016] = [Environment]::GetEnvironmentVariable($name016, 'Process')
}
try {
    $free016 = & $python016 -c "import shutil; print(shutil.disk_usage('C:/').free)"
    if ($LASTEXITCODE -ne 0 -or [long]$free016 -lt 4294967296) {
        throw 'No se pudo verificar el mínimo de 4 GiB libres en C:.'
    }
    $temporary016 = Join-Path $repo016 '.cache\live-paper-local'
    New-Item -ItemType Directory -Path $temporary016 -Force | Out-Null
    $env:TEMP = $temporary016
    $env:TMP = $temporary016
    foreach ($name016 in @('ADMIN_AUTH_SECRET', 'LLM_GATEWAY_API_KEY')) {
        $secure016 = Read-Host "Introducir $name016 (no se guarda)" -AsSecureString
        $ptr016 = [Runtime.InteropServices.Marshal]::SecureStringToBSTR($secure016)
        try {
            [Environment]::SetEnvironmentVariable($name016,
                [Runtime.InteropServices.Marshal]::PtrToStringBSTR($ptr016), 'Process')
        } finally {
            [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($ptr016)
            $secure016.Dispose()
        }
    }
    $env:AUTH_ENABLED = 'true'
    & $python016 -m uvicorn app.agent.live.assembly:create_live_app --factory `
        --app-dir (Join-Path $repo016 'backend') --host 127.0.0.1 --port 8000 `
        --workers 1 --no-proxy-headers --no-access-log
    if ($LASTEXITCODE -ne 0) { throw 'El backend Live Paper terminó con error.' }
} finally {
    foreach ($name016 in $previous016.Keys) {
        [Environment]::SetEnvironmentVariable($name016, $previous016[$name016], 'Process')
    }
}
