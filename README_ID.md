# AI VIDEO STUDIO v2.1 — Paket koneksi gratis (fondasi)

## Stack awal yang dipilih
- API: Render Free Web Service (bisa sleep setelah idle; filesystem lokal tidak persisten).
- Database: Supabase Free Postgres (500 MB per project; project gratis dapat dijeda karena tidak aktif).
- Dashboard: file HTML statis yang dapat di-host terpisah.
- GPU: tidak disiapkan pada tahap ini.

Referensi batas gratis: Render 750 jam instance/bulan, sleep setelah 15 menit idle; filesystem web service gratis bersifat ephemeral. Supabase Free menyediakan 500 MB database dan project bisa dipause karena aktivitas rendah. Periksa ulang ketentuan sebelum deploy karena paket dapat berubah.

## Langkah deployment dari HP
1. Buat akun GitHub, Render, dan Supabase.
2. Buat project Supabase Free. Buka Connect / Database dan salin connection string PostgreSQL (gunakan URI yang sesuai).
3. Buat repository GitHub baru, unggah seluruh isi folder paket ini (bukan ZIP-nya).
4. Di Render pilih New → Blueprint, hubungkan repository, lalu Render membaca `render.yaml`.
5. Isi `DATABASE_URL` dengan connection string Supabase saat diminta.
6. Deploy. Setelah selesai, buka URL service Render + `/health`. Hasil yang benar berisi `"ok": true`.
7. Buka Render → Environment dan salin `STUDIO_API_KEY` yang dibuat otomatis. Jangan kirim key itu ke chat atau orang lain.

## Uji API
Buka `https://ALAMAT-RENDER/docs`. Endpoint `/health` tidak perlu key. Endpoint `/api/*` perlu header `X-API-Key`.
Jangan menaruh API key dalam halaman HTML publik yang akan dibagikan. Untuk uji awal, gunakan Swagger `/docs` melalui tombol Authorize dan masukkan nilai API key.

## Batas penting
- Render Free web service dapat tidur setelah 15 menit tanpa trafik dan tidak menyediakan persistent disk. Karena itu database harus di Supabase, bukan SQLite di filesystem Render.
- Render Free tidak menyediakan worker/background jobs persisten. API ini baru menyimpan proyek dan status antrean, belum menjalankan render video.
- Kelima tool belum terpasang/terhubung. Statusnya dicatat sebagai rencana; endpoint job akan menolak pekerjaan sampai adapter/worker nyata dipasang.
- AutoClip dan Auto-Editor tetap membutuhkan CPU/RAM/FFmpeg dan penyimpanan file. AutoClip adalah aplikasi local-first, bukan otomatis REST API cloud.
- MoneyPrinterTurbo mendokumentasikan API dan Docker, tetapi konfigurasi penyedia LLM/footage/TTS dapat memerlukan API key.
- MuseTalk membutuhkan komputasi GPU untuk inference yang layak.
- RobustVideoMatting berlisensi GPL-3.0; periksa kewajiban lisensi sebelum distribusi produk turunan.
- Jangan mengunggah video pribadi tanpa memahami lokasi penyimpanan dan aksesnya.
- Backup proyek dan database tetap diperlukan.

## Repositori kandidat
- AutoClip: https://github.com/artbyjazi/autoclip
- Auto-Editor: https://github.com/WyattBlue/auto-editor
- MoneyPrinterTurbo: https://github.com/harry0703/MoneyPrinterTurbo
- MuseTalk: https://github.com/TMElyralab/MuseTalk
- RobustVideoMatting: https://github.com/PeterL1n/RobustVideoMatting
- Wan 2.2 (ditunda): https://github.com/Wan-Video/Wan2.2

## Rencana integrasi
1. Buat worker terpisah untuk Auto-Editor (paling sederhana untuk uji file pendek).
2. Uji AutoClip sebagai worker Linux; ukur memori dan waktu.
3. Integrasikan MoneyPrinterTurbo via API internal Docker/host yang sama atau server terpisah.
4. Jadwalkan MuseTalk dan RVM setelah sumber komputasi yang memadai ditemukan.
5. Wan 2.2 tetap ditunda.
