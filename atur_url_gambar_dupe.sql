-- Jalankan hanya setelah file dupe-3.png dan dupe-4.png berhasil dipasang.
-- Script ini hanya memperbarui alamat gambar untuk dupe ID 3 dan 4.
UPDATE dupe_products
SET image_url = '/images/products/dupe-3.png'
WHERE id = 3;

UPDATE dupe_products
SET image_url = '/images/products/dupe-4.png'
WHERE id = 4;
