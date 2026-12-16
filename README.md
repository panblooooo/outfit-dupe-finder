# Outfit Dupe Finder

**Outfit Dupe Finder** adalah aplikasi web yang membantu pengguna menemukan alternatif produk fashion lokal (*dupe*) dengan harga lebih terjangkau berdasarkan produk fashion high-end yang dipilih sebagai acuan. Sistem menyediakan katalog produk, pencarian biasa, **AI Smart Search**, detail produk, rekomendasi berbasis **Cosine Similarity**, perbandingan atribut, serta layanan akun Free dan Premium.

Aplikasi telah di-deploy menggunakan Vercel untuk frontend dan backend. Database production menggunakan PostgreSQL pada Neon.

## Daftar Isi

- [Fitur Aplikasi](#fitur-aplikasi)
- [Alur Kerja Sistem](#alur-kerja-sistem)
- [Metode Cosine Similarity](#metode-cosine-similarity)
- [Teknologi](#teknologi)
- [Struktur Repository](#struktur-repository)
- [Persyaratan](#persyaratan)
- [Menjalankan Aplikasi Secara Lokal](#menjalankan-aplikasi-secara-lokal)
- [Konfigurasi Environment](#konfigurasi-environment)
- [Endpoint API](#endpoint-api)
- [Pengujian](#pengujian)
- [Deployment](#deployment)
- [Dokumentasi dan Catatan](#dokumentasi-dan-catatan)

## Fitur Aplikasi

### 1. Katalog dan pencarian produk

- Menampilkan katalog produk fashion high-end beserta brand, nama produk, harga, kategori, dan gambar.
- Pencarian biasa berdasarkan nama produk atau brand.
- Filter kategori pada halaman katalog.
- Halaman detail produk dengan informasi dan atribut produk.
- Navigasi dari katalog ke detail produk dan halaman perbandingan.

### 2. AI Smart Search

AI Smart Search membantu pengguna mencari produk menggunakan kalimat alami dalam Bahasa Indonesia maupun Bahasa Inggris.

Contoh kueri:

- jaket kerja
- work jacket navy cotton
- black leather biker jacket
- celana wide leg hitam

Alur fitur:

1. Frontend mengirim teks pencarian ke endpoint POST /products/ai-search.
2. Backend menggunakan Groq API untuk menginterpretasikan kueri menjadi kategori, jenis produk, keyword, warna, bahan, fit, dan style.
3. Backend memvalidasi hasil interpretasi, terutama agar atribut tidak diterapkan jika tidak disebutkan secara eksplisit atau melalui padanan langsung pada kueri pengguna.
4. Backend mencocokkan interpretasi tersebut dengan katalog produk high-end yang tersimpan di database.
5. Frontend menampilkan ringkasan interpretasi dan produk yang cocok, atau pesan *empty state* jika tidak ada hasil.

Penyempurnaan pencocokan mencakup sinonim Indonesia–Inggris, variasi penulisan dengan tanda hubung, bentuk jamak tertentu, dan toleransi satu kesalahan ketik sederhana pada token yang cukup panjang.

**Pembagian tanggung jawab:** Groq digunakan untuk memahami maksud bahasa pencarian. Groq tidak menghitung skor kemiripan dupe. Perhitungan rekomendasi alternatif tetap dilakukan oleh backend menggunakan Cosine Similarity.

AI Smart Search menerima teks minimal 2 dan maksimal 120 karakter. Endpoint ini tidak mensyaratkan sesi login, tetapi dibatasi hingga **20 permintaan per fingerprint klien dalam 10 menit**. Counter rate limit disimpan di database agar berlaku lintas instance backend.

### 3. Rekomendasi dan perbandingan dupe

- Menampilkan alternatif produk lokal yang telah dipetakan ke produk referensi.
- Membatasi kandidat pada kategori yang sama.
- Memastikan harga dupe lebih rendah daripada produk referensi dan tidak melebihi anggaran.
- Menghitung skor kemiripan atribut menggunakan Cosine Similarity.
- Mengurutkan hasil berdasarkan skor kemiripan atau harga.
- Menampilkan perbandingan atribut produk referensi dan dupe.
- Menyediakan tautan ke halaman produk penjual jika product_url tersedia.

### 4. Akun dan autentikasi

- Registrasi menggunakan email dan password.
- Verifikasi alamat email melalui tautan email.
- Login dan logout.
- Pemeriksaan sesi menggunakan Bearer token.
- Sesi berlaku selama 7 hari.
- Password disimpan dalam bentuk hash PBKDF2-HMAC-SHA256 dan token sesi disimpan dalam bentuk hash.

### 5. Paket Free dan Premium

| Fitur | Free | Premium |
|---|---:|---:|
| Akses katalog, pencarian, dan detail produk | Ya | Ya |
| Rekomendasi dupe per permintaan | Maks. 2 | Maks. 5 |
| Filter lanjutan | Tidak | Ya |
| Pengurutan lanjutan | Tidak | Ya |
| Wishlist | Tidak | Ya |
| Riwayat pencarian | Tidak | Ya |
| Harga langganan | Gratis | Rp10.000 / 30 hari |

Filter lanjutan Premium meliputi minimum similarity, pengurutan, warna, bahan, fit, dan style. Pembatasan paket divalidasi oleh backend, bukan hanya melalui tampilan frontend.

### 6. Pembayaran Premium

- Menggunakan Midtrans Snap dalam mode Sandbox untuk pengujian akademik.
- Backend membuat transaksi dan mengembalikan URL checkout.
- Midtrans mengirim notifikasi transaksi ke endpoint webhook.
- Backend memverifikasi signature, order ID, nominal, dan status transaksi.
- Premium diaktifkan selama 30 hari setelah pembayaran berhasil dan tervalidasi.
- Redirect dari halaman checkout hanya mengembalikan pengguna ke aplikasi; redirect bukan sumber kebenaran status pembayaran.

**Catatan:** Midtrans Sandbox digunakan untuk simulasi pengujian, bukan transaksi uang sungguhan.

## Alur Kerja Sistem

~~~text
Pengguna
   |
   v
Frontend Vue 3
   |
   +---- Pencarian biasa --------------------+
   |                                        |
   +---- AI Smart Search                    |
             |                              |
             v                              |
        Backend FastAPI                     |
             |                              |
        Groq API                             |
        (interpretasi kueri)                 |
             |                              |
             +---------------+--------------+
                             |
                             v
                       Database
                  (produk dan atribut)
                             |
                             v
                    Detail produk acuan
                             |
                             v
                  Permintaan rekomendasi
                             |
                             v
                 Backend Cosine Similarity
                             |
                             v
                  Rekomendasi produk dupe
                             |
                             v
                  Perbandingan dan hasil
~~~

## Metode Cosine Similarity

Sistem menggunakan empat kelompok atribut untuk membandingkan produk:

| Atribut | Bobot |
|---|---:|
| Warna | 0,35 (35%) |
| Bahan | 0,30 (30%) |
| Potongan / fit | 0,25 (25%) |
| Style | 0,10 (10%) |
| **Total** | **1,00 (100%)** |

Alur rekomendasi:

1. Backend mengambil atribut produk referensi dan kandidat dupe dari database.
2. Sistem membangun kosakata atribut (*attribute vocabulary*).
3. Setiap produk direpresentasikan sebagai vektor one-hot berbobot. Nilai atribut yang dimiliki produk menggunakan skala akar dari bobot atribut.
4. Backend menghitung Cosine Similarity antara vektor produk referensi dan setiap kandidat.
5. Kandidat dengan skor di bawah ambang minimum bawaan 0,50 tidak ditampilkan.
6. Kandidat juga harus memenuhi pemetaan rekomendasi, kategori yang sama, harga di bawah produk referensi, dan batas anggaran pengguna.
7. Hasil diurutkan berdasarkan skor kemiripan atau harga, lalu jumlah hasil dibatasi sesuai paket akun.

Secara umum, Cosine Similarity dihitung dengan rumus:

\[
\operatorname{cosine}(A,B)=
\frac{A\cdot B}{\|A\|\|B\|}
\]

Anggaran pada halaman detail dibatasi agar selalu lebih rendah daripada harga produk referensi. Batas maksimum efektif mengikuti harga produk acuan, bukan satu nominal maksimum yang sama untuk semua produk.

## Teknologi

| Bagian | Teknologi | Peran |
|---|---|---|
| Frontend | Vue 3 Composition API | Antarmuka dan state aplikasi |
| Navigasi | Vue Router 4 | Navigasi halaman |
| Build tool | Vite | Development server dan production build |
| Styling | Tailwind CSS dan CSS | Tampilan responsif |
| Backend API | Python dan FastAPI | REST API dan logika bisnis |
| ORM | SQLAlchemy | Akses dan pemetaan database |
| Database production | PostgreSQL (Neon) | Penyimpanan data production |
| Database lokal | SQLite | Pengembangan dan pengujian lokal |
| AI Smart Search | Groq API, model openai/gpt-oss-20b secara default | Interpretasi kueri bahasa alami |
| Rekomendasi | Cosine Similarity | Pengukuran kemiripan atribut produk |
| Pembayaran | Midtrans Snap Sandbox | Simulasi pembayaran Premium |
| Email | SMTP | Verifikasi email |
| Deployment | Vercel | Hosting frontend dan backend |
| Pengujian backend | Pytest | Pengujian otomatis |

## Struktur Repository

~~~text
outfit-dupe-finder/
├── backend/
│   ├── app/
│   │   ├── routers/
│   │   │   ├── ai_search.py       # Endpoint AI Smart Search
│   │   │   ├── auth.py            # Registrasi, verifikasi, login, logout
│   │   │   ├── products.py        # Katalog dan detail produk
│   │   │   ├── dupes.py           # Rekomendasi dupe
│   │   │   ├── wishlist.py        # Wishlist Premium
│   │   │   ├── history.py         # Riwayat pencarian Premium
│   │   │   └── payments.py        # Pembayaran dan webhook Midtrans
│   │   ├── services/
│   │   │   ├── ai_search.py       # Interpretasi dan pencocokan kueri AI
│   │   │   ├── ai_search_rate_limit.py
│   │   │   ├── similarity.py      # Cosine Similarity
│   │   │   ├── catalog.py         # Pengambilan atribut produk
│   │   │   ├── email_service.py   # Pengiriman email verifikasi
│   │   │   └── midtrans_service.py
│   │   ├── main.py                # Inisialisasi FastAPI dan router
│   │   ├── models.py              # Model SQLAlchemy
│   │   └── database.py            # Konfigurasi koneksi database
│   ├── tests/
│   │   ├── conftest.py
│   │   ├── test_ai_search.py
│   │   └── test_similarity.py
│   ├── .env.example
│   └── requirements.txt
├── frontend/
│   ├── public/
│   ├── src/
│   │   ├── api.js                 # Pemanggilan REST API
│   │   ├── components/            # Komponen antarmuka reusable
│   │   ├── router/                # Konfigurasi Vue Router
│   │   └── views/                 # Halaman aplikasi
│   ├── .env.example
│   ├── vercel.json                # Rewrite Vue SPA
│   └── package.json
├── docs/                           # Bukti pengujian dan gambar pendukung
├── README.md
└── .gitignore
~~~

## Persyaratan

Pastikan perangkat pengembangan telah memiliki:

- Python 3.12 atau versi kompatibel dengan dependency backend.
- Node.js dan npm.
- Git.
- Akun Groq untuk memperoleh API key AI Smart Search.
- Database PostgreSQL (Neon) untuk pengembangan yang menggunakan data production, atau SQLite untuk database lokal.
- Kredensial Midtrans Sandbox dan SMTP jika ingin menguji pembayaran serta verifikasi email.

## Menjalankan Aplikasi Secara Lokal

### 1. Clone repository

~~~powershell
git clone https://github.com/panblooooo/outfit-dupe-finder.git
cd outfit-dupe-finder
~~~

### 2. Menyiapkan backend

~~~powershell
cd backend
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
~~~

Buat file bernama .env di folder backend/. Isi variabel yang diperlukan sesuai bagian [Konfigurasi Environment](#konfigurasi-environment).

Jalankan backend:

~~~powershell
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
~~~

Backend lokal berjalan pada:

- API: http://127.0.0.1:8000
- Dokumentasi OpenAPI: http://127.0.0.1:8000/docs
- Health check: http://127.0.0.1:8000/health

### 3. Menyiapkan frontend

Buka terminal baru dari root repository:

~~~powershell
cd frontend
npm install
~~~

Buat file .env di folder frontend/:

~~~env
VITE_API_BASE_URL=http://127.0.0.1:8000
~~~

Jalankan Vite:

~~~powershell
npm run dev
~~~

Buka URL lokal yang ditampilkan oleh Vite, biasanya http://localhost:5173.

### 4. Production build frontend

Dari folder frontend/:

~~~powershell
npm run build
~~~

File hasil build dibuat pada folder frontend/dist/.

## Konfigurasi Environment

Semua secret dan API key harus disimpan pada file .env lokal atau environment variables deployment. **Jangan commit file .env atau menaruh API key backend pada kode frontend.**

### Backend: backend/.env

Contoh konfigurasi:

~~~env
# Database
# Kosongkan DATABASE_URL untuk menggunakan SQLite lokal.
DATABASE_URL=

# AI Smart Search (Groq)
GROQ_API_KEY=isi_api_key_groq
GROQ_MODEL=openai/gpt-oss-20b

# Opsional: secret khusus untuk HMAC fingerprint rate limit.
# Jika tidak disediakan, backend menggunakan GROQ_API_KEY sebagai secret.
AI_SEARCH_RATE_LIMIT_SECRET=ganti_dengan_secret_acak_yang_kuat

# SMTP untuk verifikasi email
SMTP_HOST=smtp.example.com
SMTP_PORT=587
SMTP_USERNAME=alamat_email@example.com
SMTP_PASSWORD=password_aplikasi_smtp
SMTP_FROM=alamat_email@example.com
FRONTEND_URL=http://localhost:5173

# Midtrans Sandbox
MIDTRANS_SERVER_KEY=isi_server_key_sandbox
MIDTRANS_SIGNATURE_KEY=isi_signature_key_sandbox
MIDTRANS_IS_PRODUCTION=false
FRONTEND_RETURN_URL=http://localhost:5173/premium
~~~

Keterangan:

- DATABASE_URL: jika diisi, backend menggunakan PostgreSQL; jika kosong, backend menggunakan SQLite lokal.
- GROQ_API_KEY: API key untuk AI Smart Search. Simpan hanya di backend.
- GROQ_MODEL: model Groq yang digunakan. Default saat ini adalah openai/gpt-oss-20b.
- AI_SEARCH_RATE_LIMIT_SECRET: secret opsional untuk membuat fingerprint klien pada rate limiter.
- SMTP_*: konfigurasi layanan email untuk mengirim tautan verifikasi.
- FRONTEND_URL: alamat frontend yang dipakai pada tautan verifikasi email.
- MIDTRANS_SERVER_KEY: server key Midtrans.
- MIDTRANS_SIGNATURE_KEY: secret untuk memverifikasi signature notifikasi Midtrans.
- MIDTRANS_IS_PRODUCTION: gunakan false untuk Sandbox.
- FRONTEND_RETURN_URL: tujuan redirect setelah pengguna meninggalkan halaman checkout.

Contoh variabel Groq juga tersedia pada backend/.env.example. Sesuaikan nilai SMTP, Midtrans, dan database dengan akun serta lingkungan masing-masing. Jangan menggunakan placeholder di atas sebagai kredensial sungguhan.

### Frontend: frontend/.env

~~~env
VITE_API_BASE_URL=http://127.0.0.1:8000
~~~

Untuk deployment, atur VITE_API_BASE_URL pada environment project frontend agar mengarah ke backend production.

## Endpoint API

Semua endpoint menggunakan prefix backend sesuai tabel berikut.

### Kesehatan dan produk

| Metode | Endpoint | Keterangan |
|---|---|---|
| GET | /health | Pemeriksaan kesehatan API |
| GET | /products | Katalog dan pencarian biasa berdasarkan nama/brand |
| POST | /products/ai-search | Interpretasi kueri dan pencarian katalog dengan AI |
| GET | /products/{product_id} | Detail produk dan atribut |
| GET | /products/{product_id}/dupes | Rekomendasi dupe, skor, dan filter |

### Autentikasi

| Metode | Endpoint | Keterangan |
|---|---|---|
| POST | /auth/register | Registrasi akun |
| POST | /auth/verify-email | Verifikasi email |
| POST | /auth/resend-verification | Mengirim ulang email verifikasi |
| POST | /auth/login | Login dan pembuatan sesi |
| GET | /auth/me | Informasi akun yang sedang login |
| POST | /auth/logout | Mengakhiri sesi |

### Wishlist dan riwayat Premium

| Metode | Endpoint | Keterangan |
|---|---|---|
| GET | /wishlist | Melihat wishlist |
| POST | /wishlist/{dupe_product_id} | Menambahkan produk ke wishlist |
| DELETE | /wishlist/{dupe_product_id} | Menghapus produk dari wishlist |
| GET | /history | Melihat riwayat pencarian |
| DELETE | /history/{history_id} | Menghapus satu riwayat |
| DELETE | /history | Menghapus seluruh riwayat |

### Pembayaran

| Metode | Endpoint | Keterangan |
|---|---|---|
| POST | /payments/create | Membuat transaksi Premium |
| POST | /payments/notification | Webhook notifikasi Midtrans |
| GET | /payments/return | Mengarahkan pengguna kembali ke frontend |

Endpoint yang membutuhkan identitas pengguna harus dipanggil menggunakan Bearer token yang valid. Wishlist, riwayat, dan filter lanjutan hanya dapat digunakan oleh akun Premium. AI Smart Search dapat dipakai tanpa login, tetapi tunduk pada pembatasan penggunaan.

Detail skema request dan response tersedia melalui dokumentasi OpenAPI pada /docs.

## Pengujian

Pengujian backend menggunakan Pytest. Dari folder backend/, jalankan:

~~~powershell
python -m pytest -q
~~~

Cakupan pengujian meliputi:

- Validasi panjang kueri AI Smart Search.
- Pencocokan sinonim Bahasa Indonesia dan Bahasa Inggris.
- Validasi agar atribut yang tidak disebut pengguna tidak diterapkan.
- Pencocokan jenis produk, variasi tanda hubung, dan typo sederhana.
- Pencocokan keyword/brand terhadap nama produk.
- Kecocokan atribut majemuk, misalnya cotton dengan katun twill.
- Penanganan hasil pencarian kosong.
- Pembatasan permintaan AI dan reset jendela rate limit.
- Perhitungan dan pemeringkatan Cosine Similarity.

Untuk memeriksa production build frontend, dari folder frontend/ jalankan:

~~~powershell
npm run build
~~~

Pengujian layanan eksternal seperti Groq, SMTP, dan Midtrans tetap memerlukan konfigurasi kredensial serta koneksi yang sesuai. Hasil pengujian lokal tidak otomatis menjadi bukti bahwa seluruh layanan eksternal tersedia pada setiap saat.

## Deployment

Aplikasi menggunakan dua project Vercel yang terpisah:

- **Frontend production:** https://outfit-dupe-finder-ina9.vercel.app/
- **Backend production:** https://outfit-dupe-finder-brown.vercel.app/
- **Dokumentasi API:** https://outfit-dupe-finder-brown.vercel.app/docs

Hal yang perlu diperhatikan saat deployment:

1. Deploy backend dengan environment variables Groq, database, SMTP, dan Midtrans yang sesuai.
2. Pastikan GROQ_API_KEY dan GROQ_MODEL diatur pada project backend, bukan frontend.
3. Pastikan DATABASE_URL mengarah ke database Neon production.
4. Atur VITE_API_BASE_URL pada project frontend agar mengarah ke URL backend production.
5. Atur environment Midtrans sesuai mode Sandbox atau Production yang digunakan.
6. Deploy frontend dan backend setelah perubahan konfigurasi disimpan.

File frontend/vercel.json menyediakan rewrite ke index.html agar rute Vue Router dapat dibuka langsung melalui URL, misalnya /premium, /wishlist, /history, dan /verify-email.

## Dokumentasi dan Catatan

Dokumen spesifikasi dan rancangan proyek dapat dibuka melalui Google Docs:

- **SRS (Software Requirements Specification):** [Buka dokumen SRS](https://docs.google.com/document/d/1RuNlTNbr7OK-AJ9d5Oe80r52Mkaxk9_ukt03EmXhMcA/edit)
- **SDD (Software Design Document):** [Buka dokumen SDD](https://docs.google.com/document/d/11D2_0NnHtFLBpfhg7Ib4qMrxCVwBYZrNC8JM7sr2AB8/edit)

SRS menjelaskan kebutuhan fungsional, kebutuhan non-fungsional, use case, aturan bisnis, dan matriks keterlacakan sistem. SDD menjelaskan arsitektur, modul, endpoint, struktur data, alur proses, diagram, dan keterlacakan rancangan.

Folder docs/ pada repository menyimpan bukti pengujian dan gambar pendukung. File affiliate_url dan tabel historis affiliate_clicks masih dipertahankan untuk kompatibilitas data lama, tetapi tidak digunakan sebagai mekanisme monetisasi. Monetisasi yang dirancang pada versi ini adalah langganan Premium.

Aplikasi tidak memproses pembelian barang fashion secara langsung. Tautan product_url hanya membuka halaman produk penjual jika tersedia.

---

Dikembangkan sebagai proyek akademik. Kontribusi, laporan bug, dan masukan pengembangan dapat disampaikan melalui repository GitHub ini.
