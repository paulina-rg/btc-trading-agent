# Local single-process server. Credentials live only in this child process tree.
$ErrorActionPreference = 'Stop'
$repo012 = Split-Path -Parent $PSScriptRoot
$python012 = Join-Path $repo012 '.venv\Scripts\python.exe'
$previous012 = @{}
foreach ($name012 in @('AUTH_ENABLED', 'ADMIN_AUTH_SECRET', 'LLM_GATEWAY_API_KEY')) {
    $previous012[$name012] = [Environment]::GetEnvironmentVariable($name012, 'Process')
}
try {
    foreach ($name012 in @('ADMIN_AUTH_SECRET', 'LLM_GATEWAY_API_KEY')) {
        $secure012 = Read-Host "Introducir $name012 (no se guarda)" -AsSecureString
        $ptr012 = [Runtime.InteropServices.Marshal]::SecureStringToBSTR($secure012)
        try {
            [Environment]::SetEnvironmentVariable($name012,
                [Runtime.InteropServices.Marshal]::PtrToStringBSTR($ptr012), 'Process')
        } finally {
            [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($ptr012)
            $secure012.Dispose()
        }
    }
    $env:AUTH_ENABLED = 'true'
    & $python012 -m uvicorn app.main:app --app-dir (Join-Path $repo012 'backend') `
        --host 127.0.0.1 --port 8000 --workers 1 --no-proxy-headers --no-access-log
} finally {
    foreach ($name012 in $previous012.Keys) {
        [Environment]::SetEnvironmentVariable($name012, $previous012[$name012], 'Process')
    }
}
