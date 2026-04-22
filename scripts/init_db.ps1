# Применяет schema.sql (и опционально data.sql) к PostgreSQL вручную — не при старте контейнеров.
# Требуется клиент psql в PATH. Переменные по умолчанию читаются из config/postgres/.env_example.

param(
    [string]$PostgresEnvFile = (Join-Path $PSScriptRoot "..\config\postgres\.env_example"),
    [switch]$WithData
)

$ErrorActionPreference = "Stop"

function Import-DotEnvFile {
    param([string]$Path)
    if (-not (Test-Path -LiteralPath $Path)) {
        throw "Env file not found: $Path"
    }
    Get-Content -LiteralPath $Path | ForEach-Object {
        $line = $_.Trim()
        if (-not $line -or $line.StartsWith("#") -or $line -notmatch "=") {
            return
        }
        $pair = $line.Split("=", 2)
        $name = $pair[0].Trim()
        $value = $pair[1].Trim().Trim('"').Trim("'")
        if (-not [string]::IsNullOrEmpty($name)) {
            Set-Item -Path "Env:$name" -Value $value
        }
    }
}

Import-DotEnvFile -Path $PostgresEnvFile

$pgHost = if ($env:POSTGRES_HOST) { $env:POSTGRES_HOST } else { "127.0.0.1" }
$pgPort = if ($env:POSTGRES_PORT) { $env:POSTGRES_PORT } else { "15432" }
$user = $env:POSTGRES_USER
$db = $env:POSTGRES_DB

if (-not $user -or -not $db -or -not $env:POSTGRES_PASSWORD) {
    throw "POSTGRES_USER, POSTGRES_DB и POSTGRES_PASSWORD должны быть заданы (см. $PostgresEnvFile)."
}

$schemaPath = Join-Path $PSScriptRoot "..\schema.sql"
$dataPath = Join-Path $PSScriptRoot "..\data.sql"

$env:PGPASSWORD = $env:POSTGRES_PASSWORD

Write-Host "Applying schema: $schemaPath"
& psql -h $pgHost -p $pgPort -U $user -d $db -v ON_ERROR_STOP=1 -f $schemaPath

if ($WithData) {
    Write-Host "Applying data: $dataPath"
    & psql -h $pgHost -p $pgPort -U $user -d $db -v ON_ERROR_STOP=1 -f $dataPath
}

Write-Host "Done."
