# Outfit Dupe Finder

Outfit Dupe Finder adalah aplikasi web untuk membantu pengguna menemukan alternatif busana lokal (*dupe*) dengan harga lebih terjangkau berdasarkan produk fashion referensi dari brand high-end. Sistem membandingkan atribut produk dan menyajikan rekomendasi berdasarkan tingkat kemiripan.

## Status Proyek

Aplikasi telah dikembangkan sebagai aplikasi web dengan frontend dan backend terpisah serta telah di-deploy untuk pengujian.

- **Frontend:** Vue 3, Vue Router, Vite, dan Tailwind CSS.
- **Backend:** Python, FastAPI, dan SQLAlchemy.
- **Database production:** PostgreSQL pada Neon.
- **Database lokal:** SQLite dapat digunakan jika `DATABASE_URL` tidak diatur.
- **Deployment:** Vercel untuk frontend dan backend.
- **Pembayaran:** Midtrans Sandbox untuk simulasi langganan Premium.

> SRS dan SDD akan dilengkapi pada tahap dokumentasi akhir dengan mengikuti format/contoh dokumen dari dosen.

## Fitur Aplikasi

### Fitur katalog dan pencarian
- Menampilkan katalog produk fashion referensi.
- Mencari produk berdasarkan nama atau brand.
- Membuka halaman detail produk, atribut, dan rentang budget.

### Rekomendasi dupe
- Menampilkan alternatif produk lokal yang telah dipetakan ke produk referensi.
- Memfilter kandidat berdasarkan kategori dan batas harga.
- Menghitung kemiripan atribut menggunakan Cosine Similarity.
- Mengurutkan rekomendasi berdasarkan skor kemiripan atau harga.
- Menampilkan perbandingan atribut produk referensi dan produk dupe.

### Akun pengguna
- Registrasi dan login.
- Verifikasi email sebelum akun dapat digunakan.
- Pengelolaan sesi autentikasi.
- Pemeriksaan masa aktif paket Premium.

### Paket Free dan Premium
- Pengguna Free dapat melihat maksimal 2 rekomendasi dupe per pencarian.
- Pengguna Premium dapat melihat maksimal 5 rekomendasi dupe per pencarian.
- Fitur Premium mencakup wishlist, riwayat pencarian, dan filter lanjutan.
- Filter lanjutan mencakup atribut warna, bahan, potongan/fit, style, pengurutan, dan minimum similarity.
- Harga langganan yang dikonfigurasi adalah **Rp10.000 untuk 30 hari**.

### Pembayaran
- Integrasi Midtrans Snap dalam mode Sandbox untuk pengujian.
- Backend membuat transaksi dan mengembalikan URL checkout.
- Notifikasi pembayaran diverifikasi melalui signature Midtrans.
- Status pembayaran yang valid diproses oleh webhook untuk mengaktifkan Premium.
- Pengguna diarahkan kembali ke halaman frontend setelah keluar dari checkout.

**Catatan:** pembayaran yang digunakan untuk pengujian akademik adalah Midtrans Sandbox, bukan transaksi uang sungguhan.

## Teknologi

| Bagian | Teknologi |
|---|---|
| Frontend | Vue 3, Vue Router 4, Vite |
| Styling | Tailwind CSS |
| Backend API | FastAPI |
| ORM | SQLAlchemy |
| Database production | PostgreSQL (Neon) |
| Database lokal | SQLite |
| Similarity | Cosine Similarity |
| Payment gateway | Midtrans Snap (Sandbox) |
| Deployment | Vercel |

## Cara Kerja Cosine Similarity

Sistem menggunakan empat kelompok atribut untuk membandingkan produk:

| Atribut | Bobot |
|---|---:|
| Warna | 35% |
| Bahan | 30% |
| Potongan / fit | 25% |
| Style | 10% |

Alur rekomendasi:
1. Sistem mengambil atribut produk referensi dan kandidat dupe.
2. Atribut disusun menjadi representasi vektor berdasarkan kosakata atribut.
3. Sistem menghitung Cosine Similarity antara produk referensi dan setiap kandidat.
4. Kandidat disaring berdasarkan kategori, harga di bawah produk referensi, batas budget, serta nilai minimum similarity.
5. Hasil diurutkan sesuai pilihan pengguna dan dibatasi menurut paket akun (Free atau Premium).

Batas budget pada halaman detail memiliki batas aplikasi hingga **Rp700.000**, tetapi tetap harus lebih rendah daripada harga produk referensi. Dengan demikian, harga maksimum efektif juga mengikuti harga produk acuan.

## Struktur Repository

```text
outfit-dupe-finder/
├── backend/
│   ├── app/
│   │   ├── routers/       # Endpoint produk, dupe, auth, wishlist, history, payments
│   │   ├── services/      # Similarity, katalog, email, dan Midtrans
│   │   ├── main.py        # Inisialisasi FastAPI dan router
│   │   ├── models.py      # Model SQLAlchemy
│   │   └── database.py    # Konfigurasi koneksi database
│   └── requirements.txt
├── frontend/
│   ├── public/
│   ├── src/
│   │   ├── components/    # Komponen antarmuka
│   │   ├── router/        # Konfigurasi Vue Router
│   │   └── views/         # Halaman aplikasi
│   ├── vercel.json        # Rewrite untuk Vue SPA di Vercel
│   └── package.json
├── docs/                  # Bukti pengujian dan dokumentasi pendukung
├── README.md
└── .gitignore
```

## Menjalankan Aplikasi Secara Lokal

### 1. Backend

Gunakan Python yang kompatibel dengan versi dependency pada `backend/requirements.txt`.

PowerShell:

```powershell
cd backend
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

Buat file `.env` di folder `backend/` dan isi konfigurasi sesuai layanan yang digunakan. Variabel utama yang digunakan backend:

- `DATABASE_URL` — URL database PostgreSQL; jika tidak diisi, aplikasi menggunakan SQLite lokal.
- `MIDTRANS_SERVER_KEY` — Server Key Midtrans Sandbox.
- `MIDTRANS_SIGNATURE_KEY` — Signature Key untuk verifikasi notifikasi Midtrans.
- `MIDTRANS_IS_PRODUCTION` — gunakan `false` untuk Sandbox.
- `FRONTEND_RETURN_URL` — URL halaman frontend yang dituju setelah checkout.

Layanan verifikasi email juga memerlukan konfigurasi email sesuai implementasi pada `backend/app/services/email_service.py`. Jangan memasukkan secret/key ke repository.

Jalankan API:

```powershell
uvicorn app.main:app --reload
```

API lokal berjalan pada `http://127.0.0.1:8000`. Dokumentasi interaktif tersedia di `http://127.0.0.1:8000/docs`.

### 2. Frontend

Buka terminal baru:

```powershell
cd frontend
npm install
npm run dev
```

Vite akan menampilkan alamat lokal frontend pada terminal.

Untuk memeriksa build production frontend:

```powershell
npm run build
```

## Endpoint Backend Utama

| Metode | Endpoint | Keterangan |
|---|---|---|
| GET | `/health` | Pemeriksaan kesehatan API |
| GET | `/products` | Katalog dan pencarian produk referensi |
| GET | `/products/{id}` | Detail produk referensi |
| GET | `/products/{id}/dupes` | Rekomendasi dupe dan filter |
| POST | `/auth/register` | Registrasi akun |
| POST | `/auth/login` | Login |
| POST | `/auth/verify-email` | Verifikasi email |
| POST | `/payments/create` | Membuat transaksi Premium |
| POST | `/payments/notification` | Webhook notifikasi Midtrans |
| GET | `/payments/return` | Mengarahkan pengguna kembali ke frontend |

Endpoint yang memerlukan autentikasi harus dipanggil dengan sesi/token yang valid. Detail request dan response dapat diperiksa melalui dokumentasi OpenAPI di `/docs`.

## Deployment

- Frontend production: https://outfit-dupe-finder-ina9.vercel.app/
- Backend production: https://outfit-dupe-finder-brown.vercel.app/
- API documentation: https://outfit-dupe-finder-brown.vercel.app/docs

Frontend menggunakan Vue Router dengan history mode. File `frontend/vercel.json` mengatur rewrite agar URL halaman seperti `/premium`, `/wishlist`, dan `/history` dapat dibuka langsung tanpa menghasilkan 404.

Konfigurasi environment variable production dikelola melalui pengaturan deployment dan tidak disimpan di repository.

## Bukti Pengujian

Folder `docs/` menyimpan bukti pengujian yang telah dikumpulkan. Bukti pengujian lanjutan yang perlu dilengkapi/dirapikan untuk dokumentasi final meliputi:

- Registrasi, verifikasi email, dan login.
- Katalog, pencarian, detail produk, dan rekomendasi dupe.
- Perbandingan atribut serta validasi batas budget.
- Pembatasan fitur Free dan akses fitur Premium.
- Wishlist dan riwayat pencarian.
- Checkout Midtrans Sandbox, webhook, redirect, dan aktivasi Premium.
- Tampilan responsif pada desktop, tablet, dan mobile.

Status fitur di atas merangkum implementasi dan pengujian aplikasi; bukti tangkapan layar final sebaiknya disimpan di folder `docs/` dan dirujuk dari dokumentasi pengujian.

## Catatan Dokumentasi Akademik

README ini merupakan panduan ringkas repository dan cara menjalankan aplikasi. Dokumen SRS (*Software Requirements Specification*) dan SDD (*Software Design Description*) belum disusun pada pembaruan ini karena akan mengikuti contoh/format resmi yang diberikan dosen.
