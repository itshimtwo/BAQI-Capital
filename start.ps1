$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot
if (!(Test-Path .env)) {
    $bytes = New-Object byte[] 32
    $rng = [Security.Cryptography.RandomNumberGenerator]::Create()
    $rng.GetBytes($bytes)
    $rng.Dispose()
    Set-Content -Path .env -Encoding ascii -Value ("BAQI_KEY=" + [Convert]::ToBase64String($bytes))
}
docker compose up -d --build --wait
if ($LASTEXITCODE -ne 0) { throw 'Check Docker Desktop and docker compose logs.' }
Write-Host 'Sign in as admin using the value after BAQI_KEY= in .env'
Start-Process 'http://127.0.0.1:8000'
