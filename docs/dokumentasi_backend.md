# Dokumentasi Backend Somna.ai (Alur Sistem, Riwayat, dan Logika Output)

Dokumen ini untuk bagian laporan: alur sistem terbaru, cara kerja penyimpanan riwayat, dan logika penyusunan output **Skrining Insomnia** serta **Analisis Terpadu**. Isinya sinkron dengan kode di `backend/`.

## 1. Alur sistem terbaru

![Arsitektur sistem Somna.ai](arsitektur_sistem_v2.png)

Langkah per request (`POST /analyze` atau `POST /api/analyze`), semuanya dijalankan oleh `_proses()` di `backend/routes.py`:

1. **Validasi** (`validators.py`): tipe, rentang, dan pilihan setiap field diperiksa ulang di server. Jika ada yang salah, server membalas `400` dengan pesan error dan **tidak ada riwayat yang disimpan**.
2. **Prediksi** (`prediction.py`): aktivitas fisik Likert 1–5 dikonversi ke menit, lalu dijalankan Model 1 (insomnia, 4 fitur) dan Model 2 (produktivitas, 5 fitur).
3. **Penyusunan teks** (`recommendation.py`): `penjelasan_insomnia()` menyusun arti level skrining, `buat_analisis_terpadu()` menyusun narasi gabungan kedua model.
4. **Penyimpanan riwayat** (`history.py`): satu baris ditambahkan ke `data/user_history.csv`.
5. **Tampilan**: hasil dirender ke `result.html`. Riwayat dapat dilihat di `GET /history`.

### Kontrak input terbaru (6 variabel)

| Field | Tipe | Rentang | Catatan |
| :--- | :--- | :--- | :--- |
| `durasi_tidur` | float | 2 – 12 jam | |
| `kualitas_tidur` | int | 1 – 10 | |
| `aktivitas_fisik` | int | **Likert 1 – 5** | 1→30, 2→45, 3→60, 4→75, 5→90 menit/hari (dikonversi di `prediction.py`) |
| `tingkat_stres` | int | 1 – 10 | |
| `layar_sebelum_tidur` | pilihan | Tidak, Jarang, Sering, Selalu | → `phone_usage_hours` |
| `konsumsi_kafein` | pilihan | Tidak, Jarang, Sering, Selalu | → `coffee_intake_mg` |

Field `kesulitan_tidur` sudah dihapus dari validasi. Jika masih dikirim oleh form lama, field itu diabaikan. Akibatnya adjustment hybrid scoring selalu 0, sehingga skor insomnia kini murni probabilitas Model 1.

Alasan konversi Likert ke menit: kedua model dilatih dengan satuan menit (Model 1 pada rentang 30–90), sehingga model tidak perlu dilatih ulang. Lima level Likert dipetakan ke lima pilihan menit yang sebelumnya ada di form.

## 2. Penyimpanan riwayat

**Kapan:** otomatis setiap kali pengguna menekan tombol Analisis dan inputnya valid (baik lewat `/analyze` maupun `/api/analyze`).

**Di mana:** `data/user_history.csv` (lokasi diatur `HISTORY_PATH` di `config.py`). File dan header dibuat otomatis pada penyimpanan pertama. File ini masuk `.gitignore`, jadi tidak ikut ter-commit.

**Apa yang disimpan** (satu baris per analisis):

| Kolom | Isi |
| :--- | :--- |
| `timestamp` | waktu server beserta zona waktu |
| `durasi_tidur`, `kualitas_tidur`, `tingkat_stres` | input apa adanya |
| `aktivitas_fisik_likert`, `aktivitas_fisik_menit` | input Likert dan nilai menit yang masuk model |
| `layar_sebelum_tidur`, `konsumsi_kafein` | pilihan frekuensi |
| `produktivitas_label`, `produktivitas_confidence` | hasil Model 2 |
| `insomnia_label`, `insomnia_score` | hasil Model 1 (skor 0–100) |

Tidak disimpan: nama, alamat IP, akun, atau identitas lain (anonim).

**Mengapa CSV:** formatnya sama dengan dataset training (mudah dibuka di Excel, pandas, atau Colab), dan hanya memakai modul `csv` bawaan Python sehingga tidak menambah dependensi.

**Keamanan penulisan:** penulisan dilindungi `threading.Lock` supaya request bersamaan tidak mencampur baris. Jika penyimpanan gagal (misalnya folder tidak bisa ditulis), error ditangkap dan pengguna **tetap menerima hasil analisis**.

**Membaca riwayat:** `GET /history` menampilkan 50 analisis terbaru. Parameter `?limit=N` (maksimal 500) dan `?format=json` tersedia.

### Hubungan riwayat dengan "model bisa terus belajar"

Riwayat ini adalah **kumpulan data baru** untuk evaluasi dan pelatihan ulang berkala (retraining), bukan pembelajaran otomatis saat aplikasi berjalan. Alurnya: riwayat terkumpul, lalu dianalisis atau dilatih ulang secara manual di notebook, lalu file model baru menggantikan file di `models/`.

Batasan yang perlu ditulis jujur di laporan: kolom hasil prediksi di riwayat adalah **keluaran model sendiri, bukan label kebenaran**. Melatih ulang model langsung dari prediksinya sendiri akan memperkuat bias yang sudah ada. Agar riwayat benar-benar berguna untuk pelatihan, perlu label asli (misalnya umpan balik pengguna atau data survei). Untuk saat ini manfaat paling nyata riwayat adalah memantau sebaran input dan hasil, serta mendeteksi input yang jauh dari rentang data training.

## 3. Logika penyusunan output

### 3.1 Skrining Insomnia (`recommendation.penjelasan_insomnia`)

Skor akhir = probabilitas Model 1 (0–100). Kategori ditentukan `prediction._insomnia_category()`:

| Level | Rentang skor | Arti yang ditampilkan |
| :--- | :--- | :--- |
| Tidak Ada Gejala | < 25% | Belum ada kemiripan berarti dengan pola insomnia pada data pelatihan; pertahankan kebiasaan. |
| Subthreshold | 25% – < 50% | Mulai ada tanda mirip pola insomnia, masih di bawah ambang bermasalah; peringatan dini, perbaiki pemicu dan pantau beberapa minggu. |
| Sedang | 50% – < 75% | Cukup mirip pola insomnia; layak diperhatikan serius, konsultasi tenaga kesehatan bila berlangsung berminggu-minggu atau mengganggu aktivitas. |
| Berat | ≥ 75% | Sangat mirip pola insomnia; sangat disarankan konsultasi dengan tenaga kesehatan. |

Setiap penjelasan menampilkan level, rentang, skor pengguna, arti level, tindak lanjut, dan **catatan batas model**: skor adalah probabilitas dari model yang dilatih pada dataset Sleep Health & Lifestyle, sehingga menunjukkan kemiripan pola, bukan ukuran keparahan klinis dan bukan diagnosis. Nama level mirip kategori skala klinis, tetapi skor di sini bukan skor kuesioner klinis, sehingga catatan ini wajib dipertahankan.

### 3.2 Analisis Terpadu (`recommendation.buat_analisis_terpadu`)

Narasi satu paragraf, disusun berurutan dari empat bagian:

1. **Ringkasan hasil:** label produktivitas beserta artinya, dan level skrining insomnia. Jika salah satu model tidak termuat, kalimat disesuaikan.
2. **Keterkaitan kebiasaan dan hasil** (hanya muncul bila syaratnya terpenuhi):

| Kondisi | Kalimat sintesis |
| :--- | :--- |
| Produktivitas Tinggi, tidur < 7 jam, kafein Sering/Selalu | Produktivitas ditopang kafein di tengah kurang tidur, pola berisiko tidak bertahan |
| Produktivitas Rendah/Sedang, tidur < 7 jam | Durasi tidur pendek sejalan dengan produktivitas belum optimal |
| Produktivitas Tinggi, tidur ≥ 7 jam | Durasi tidur cukup sejalan dengan produktivitas tinggi |
| Ada indikasi insomnia, layar Sering/Selalu | Layar menunda kantuk dan memperkuat indikasi |
| Ada indikasi insomnia, stres ≥ 7 | Stres tinggi memperkuat indikasi |
| Ada indikasi insomnia, kafein Sering/Selalu | Kafein mengganggu kemampuan tertidur |

3. **Pemicu utama:** durasi tidur < 7 jam, kualitas tidur < 6, aktivitas fisik Likert ≤ 2, stres ≥ 7, layar Sering/Selalu, kafein Sering/Selalu.
4. **Penutup:** level Sedang/Berat → prioritaskan perbaikan dan pertimbangkan konsultasi; ada pemicu → mulai dari satu atau dua faktor; tidak ada pemicu → pola sehat, pertahankan.

Seluruh teks dihasilkan dari aturan di atas (rule-based), bukan oleh model: hasil Model 1 dan Model 2 hanya menentukan label, sedangkan kalimatnya berasal dari kombinasi label dan input pengguna.

## 4. Pengujian

`tests/test_routes.py` (24 kasus) mencakup: validasi Likert 1–5, `kesulitan_tidur` tidak lagi wajib, respons `/api/analyze`, penolakan nilai menit lama (misalnya 60), penyimpanan riwayat, urutan terbaru dulu, input tidak valid tidak tersimpan, header CSV, `?limit`, dan analisis tetap sukses saat penyimpanan gagal. Jalankan dengan `python -m pytest tests -q`.
