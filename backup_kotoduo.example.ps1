# ==============================================================================
# RESPALDO AUTOMÁTICO DE BASE DE DATOS - KOTODUO (POSTGRESQL + DJANGO)
# ==============================================================================

$DB_NAME = "kotoduo_db"
$DB_USER = "postgres"
$DB_HOST = "127.0.0.1"
$DB_PORT = "5432"
$env:PGPASSWORD = "Biaylli20070"

$BackupDir = Join-Path $PSScriptRoot "backups"
if (-not (Test-Path $BackupDir)) {
    New-Item -ItemType Directory -Path $BackupDir | Out-Null
}

$Timestamp       = Get-Date -Format "yyyy-MM-dd_HH-mm-ss"
$ArchivoPgCustom = Join-Path $BackupDir "kotoduo_pg_$Timestamp.backup"
$ArchivoPgSql    = Join-Path $BackupDir "kotoduo_pg_$Timestamp.sql"
$ArchivoDjango   = Join-Path $BackupDir "kotoduo_fixtures_$Timestamp.json"

# 1. Localizar pg_dump.exe automáticamente en Windows
$pgDump = (Get-ChildItem "C:\Program Files\PostgreSQL\*\bin\pg_dump.exe" -ErrorAction SilentlyContinue |
           Sort-Object FullName -Descending |
           Select-Object -First 1).FullName

if (-not $pgDump) {
    Remove-Item Env:\PGPASSWORD -ErrorAction SilentlyContinue
    Write-Host "[ERROR] No se encontró pg_dump.exe en C:\Program Files\PostgreSQL." -ForegroundColor Red
    exit 1
}

Write-Host "[1/3] Generando respaldo binario comprimido (.backup)..." -ForegroundColor Cyan
& $pgDump -U $DB_USER -h $DB_HOST -p $DB_PORT -F c -b -f $ArchivoPgCustom $DB_NAME
if ($LASTEXITCODE -ne 0) {
    Remove-Item Env:\PGPASSWORD -ErrorAction SilentlyContinue
    Write-Host "[ERROR] Falló pg_dump al crear el respaldo binario." -ForegroundColor Red
    exit 1
}

Write-Host "[2/3] Generando respaldo SQL plano (.sql)..." -ForegroundColor Cyan
& $pgDump -U $DB_USER -h $DB_HOST -p $DB_PORT -F p -f $ArchivoPgSql $DB_NAME
if ($LASTEXITCODE -ne 0) {
    Remove-Item Env:\PGPASSWORD -ErrorAction SilentlyContinue
    Write-Host "[ERROR] Falló pg_dump al crear el respaldo SQL." -ForegroundColor Red
    exit 1
}

# Limpiar la contraseña de la memoria de sesión
Remove-Item Env:\PGPASSWORD -ErrorAction SilentlyContinue

Write-Host "[3/3] Generando respaldo lógico JSON (Django dumpdata)..." -ForegroundColor Cyan
$PythonExe = Join-Path $PSScriptRoot ".venv\Scripts\python.exe"
if (-not (Test-Path $PythonExe)) { $PythonExe = "python" }

& $PythonExe -Xutf8 manage.py dumpdata api --indent 2 -o $ArchivoDjango
if ($LASTEXITCODE -ne 0) {
    Write-Host "[ERROR] Falló Django dumpdata." -ForegroundColor Red
    exit 1
}

# Política de retención: conservar los últimos 10 ciclos de respaldo (30 archivos)
Get-ChildItem $BackupDir -Filter "kotoduo_*" |
    Sort-Object LastWriteTime -Descending |
    Select-Object -Skip 30 |
    Remove-Item -Force

Write-Host "`n[OK] Respaldos de Kotoduo generados correctamente en: $BackupDir" -ForegroundColor Green
Get-ChildItem $BackupDir -Filter "*$Timestamp*" |
    Select-Object Name, @{Name="Tamano_KB";Expression={[math]::Round($_.Length / 1KB, 2)}}, LastWriteTime |
    Format-Table -AutoSize
