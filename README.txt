OUTFIT DUPE FINDER - PAKET FOTO ILUSTRASI AI

ISI PAKET
- 8 gambar produk katalog
- 4 gambar produk dupe
- pasang_foto_ai.ps1 untuk memasang gambar ke folder proyek

CARA MEMASANG
1. Ekstrak seluruh isi ZIP ke folder utama proyek outfit-dupe-finder.
   Pastikan folder assets-ai dan frontend berada sejajar.
2. Buka terminal PowerShell VS Code di folder utama proyek.
3. Jalankan:
   powershell -ExecutionPolicy Bypass -File .\pasang_foto_ai.ps1
4. Skrip akan membuat cadangan foto lama di frontend/public/images/products_backup_<timestamp>
   sebelum mengganti 12 file yang namanya sama.

NAMA FILE KATALOG
wool-blend-blazer.png
work-jacket.png
satin-slip-dress.png
wide-leg-trousers.png
knit-sweater.png
pleated-midi-skirt.png
ultra-light-down-jacket.png
leather-biker-jacket.png

NAMA FILE DUPE
work-jacket-dupe-roughneck.png
work-jacket-dupe-m231.png
dupe-3.png
dupe-4.png

PENTING UNTUK DATABASE
- Dua gambar dupe pertama mempertahankan nama file yang sudah dipakai database.
- Untuk dua gambar dupe baru, setelah pemasangan perbarui image_url di tabel dupe_products:
  ID 3 -> /images/products/dupe-3.png
  ID 4 -> /images/products/dupe-4.png
- Paket ini tidak mengubah database.
- Gambar adalah ilustrasi produk yang dibuat dengan AI. Gambar bukan foto barang asli dan tidak menunjukkan bahwa brand tertentu membuat atau mendukung produk tersebut.
- Tidak ada logo atau merek dagang yang sengaja ditambahkan.
- Simpan keterangan ilustrasi AI di dokumentasi/demo aplikasi.

UPDATE ALAMAT FOTO DUPE ID 3 DAN 4
Setelah menjalankan installer, file SQL atur_url_gambar_dupe.sql berisi dua UPDATE
untuk menghubungkan foto dupe ID 3 dan 4. Periksa dahulu bahwa ID 3 dan 4 memang
baris dupe yang ingin memakai kedua ilustrasi baru tersebut sebelum menjalankan SQL.
Contoh dari Python REPL ketika direktori aktif adalah backend:

sql = open('../atur_url_gambar_dupe.sql', encoding='utf-8').read()
conn.executescript(sql)
conn.commit()

Kemudian verifikasi:
print(conn.execute("SELECT id, brand, nama_produk, image_url FROM dupe_products ORDER BY id").fetchall())
