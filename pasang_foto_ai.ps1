$ErrorActionPreference = 'Stop'

$sourceDir = Join-Path $PSScriptRoot 'assets-ai\products'
$targetDir = Join-Path $PSScriptRoot 'frontend\public\images\products'

if (-not (Test-Path $sourceDir)) {
    throw "Folder sumber tidak ditemukan: $sourceDir. Pastikan ZIP diekstrak di folder utama outfit-dupe-finder."
}
if (-not (Test-Path $targetDir)) {
    throw "Folder tujuan tidak ditemukan: $targetDir. Pastikan kamu menjalankan skrip dari folder utama proyek."
}

$files = @(
    'wool-blend-blazer.png',
    'work-jacket.png',
    'satin-slip-dress.png',
    'wide-leg-trousers.png',
    'knit-sweater.png',
    'pleated-midi-skirt.png',
    'ultra-light-down-jacket.png',
    'leather-biker-jacket.png',
    'work-jacket-dupe-roughneck.png',
    'work-jacket-dupe-m231.png',
    'dupe-3.png',
    'dupe-4.png'
)

foreach ($file in $files) {
    $source = Join-Path $sourceDir $file
    if (-not (Test-Path $source)) {
        throw "File aset tidak lengkap: $source"
    }
}

$timestamp = Get-Date -Format 'yyyyMMdd_HHmmss'
$backupDir = Join-Path (Split-Path $targetDir -Parent) "products_backup_$timestamp"
New-Item -ItemType Directory -Path $backupDir -Force | Out-Null

$copied = 0
foreach ($file in $files) {
    $existing = Join-Path $targetDir $file
    if (Test-Path $existing) {
        Copy-Item -LiteralPath $existing -Destination (Join-Path $backupDir $file) -Force
    }
    Copy-Item -LiteralPath (Join-Path $sourceDir $file) -Destination $existing -Force
    $copied++
}

Write-Host "Berhasil memasang $copied gambar AI." -ForegroundColor Green
Write-Host "Cadangan foto lama tersimpan di: $backupDir" -ForegroundColor Cyan
Write-Host "Catatan: dupe-3.png dan dupe-4.png perlu dihubungkan ke dupe_products ID 3 dan 4 di database."
