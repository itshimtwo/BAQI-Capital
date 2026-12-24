$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot
if (!(Test-Path .venv\Scripts\python.exe)) {
    py -3 -m venv .venv
}
& .venv\Scripts\python.exe -m pip install -r requirements.txt
if (!(Test-Path .env)) {
    $bytes = New-Object byte[] 32
    $rng = [Security.Cryptography.RandomNumberGenerator]::Create()
    $rng.GetBytes($bytes)
    $rng.Dispose()
    Set-Content -Path .env -Encoding ascii -Value ("BAQI_KEY=" + [Convert]::ToBase64String($bytes))
}
$env:BAQI_KEY = (Get-Content .env | Where-Object { $_ -match '^BAQI_KEY=' }) -replace '^BAQI_KEY=', ''
Start-Process -FilePath (Resolve-Path .venv\Scripts\python.exe) -ArgumentList 'store.py' -WorkingDirectory $PSScriptRoot
Start-Process -FilePath (Resolve-Path .venv\Scripts\python.exe) -ArgumentList 'app.py' -WorkingDirectory $PSScriptRoot
Write-Host 'BAQI Capital is running at http://127.0.0.1:8000'
Write-Host 'Sign in as admin using the value after BAQI_KEY= in .env'
Start-Process 'http://127.0.0.1:8000'
