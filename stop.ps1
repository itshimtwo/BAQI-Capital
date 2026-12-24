$ErrorActionPreference = 'SilentlyContinue'
Get-CimInstance Win32_Process | Where-Object {
    $_.CommandLine -match 'BAQI-Capital.*(store\.py|app\.py)'
} | ForEach-Object { Stop-Process -Id $_.ProcessId -Force }
Write-Host 'BAQI Capital processes stopped. The data folder was preserved.'
