# Somna.ai

Aplikasi web berbasis AI untuk **klasifikasi kebiasaan tidur terhadap tingkat produktivitas** dan **skrining awal indikasi insomnia** menggunakan Jaringan Saraf Tiruan (JST / MLP).

> **Disclaimer:** Somna.ai adalah alat skrining awal dan edukasi pola tidur, **bukan diagnosis medis**. Konsultasikan hasilnya dengan tenaga medis profesional.

---

## Daftar Isi

1. [Tentang Sistem](#tentang-sistem)
2. [Cara Kerja](#cara-kerja)
3. [Arsitektur Model](#arsitektur-model)
4. [Struktur Proyek](#struktur-proyek)
5. [Kebutuhan Sistem](#kebutuhan-sistem)
6. [Cara Mengambil Proyek](#cara-mengambil-proyek)
7. [Cara Menjalankan](#cara-menjalankan)
8. [Endpoint & Contoh Request](#endpoint--contoh-request)
9. [Kontrak Input Form](#kontrak-input-form)
10. [Keluaran Sistem](#keluaran-sistem)
11. [Dataset](#dataset)
12. [Retraining Model (Data Riwayat)](#retraining-model-data-riwayat)
13. [Riwayat Perubahan](#riwayat-perubahan)
14. [Troubleshooting](#troubleshooting)
15. [Tim](#tim)

---

## Tentang Sistem

Somna.ai menganalisis 6 variabel kebiasaan tidur dan gaya hidup pengguna, lalu menghasilkan dua keluaran sekaligus:

| Keluaran | Kelas |
| :--- | :--- |
| **Tingkat Produktivitas** | Rendah, Sedang, Tinggi |
| **Indikasi Insomnia** | Tidak Ada Gejala, Subthreshold, Sedang, Berat |

Setiap hasil disertai skor indikasi, analisis terpadu, faktor pemicu, dan rekomendasi perbaikan tidur. Hasil ditampilkan **inline di kartu bawah form** (tanpa pindah halaman). Setiap analisis dicatat secara **anonim** (tanpa nama/IP/akun) ke `data/user_history.csv` dan bisa dilihat di `/history`.

Stack: Python, Flask (Jinja2, server-side rendering), scikit-learn (MLP), Tailwind CSS (CDN), vanilla JavaScript.

---

## Cara Kerja

```
Pengguna isi form (6 variabel)
        │
        ▼
app.js  ── fetch POST /api/analyze (tanpa pindah halaman)
        │
        ▼
backend/validators.py  (validasi + konversi tipe)
        │
        ▼
backend/prediction.py
   ├─ Model 1 (Insomnia)      : 4 fitur  ──► probabilitas ──► skor 0–100
   └─ Model 2 (Produktivitas) : 5 fitur  ──► kelas 3 kategori + confidence
        │
        ▼
backend/recommendation.py  (narasi + pemicu + ringkasan 3 stat box)
        │
        ├──► JSON  ──► dirender inline ke card #hasilInferensi (index)
        └──► HTML  ──► result.html (jalur /analyze, halaman penuh)
```

Detail:

1. **Validasi** — `validators.py` memeriksa tipe, rentang, dan pilihan tiap field. Input dari form maupun JSON diperlakukan sama (validasi JavaScript bisa dilewati, jadi backend wajib memeriksa ulang). Error dikembalikan per field dan ditampilkan di `#formErrors`.
2. **Konversi aktivitas fisik** — form memakai skala **Likert 1–5**, backend memetakannya ke menit/hari karena model dilatih dengan satuan menit: `1→30, 2→45, 3→60, 4→75, 5→90`.
3. **Model 1 (Insomnia)** — input `[durasi_tidur, kualitas_tidur, aktivitas_fisik(menit), tingkat_stres]` di-*clip* ke rentang data training, lalu di-*scale* dan diprediksi. Probabilitas insomnia (0–100%) **langsung dipakai** sebagai skor (tanpa adjustment hybrid).

   Pemetaan kategori: `<25` Tidak Ada Gejala · `25–50` Subthreshold · `51–75` Sedang · `>75` Berat.
4. **Model 2 (Produktivitas)** — input `[sleep_hours, phone_usage_hours, coffee_intake_mg, exercise_minutes(menit), stress_level]`, hasil berupa kelas + confidence. Frekuensi layar/kafein dipetakan ke angka (tabel di bawah).
5. **Penyusunan keluaran** (`recommendation.py`):
   - `penjelasan_insomnia()` → paragraf penjelasan level insomnia (arti level + tindak lanjut + batas model).
   - `ringkasan_input()` → 3 kartu statistik: durasi tidur, aktivitas fisik (Likert + menit), kualitas tidur.
   - `buat_analisis_terpadu()` → kesimpulan: ringkasan hasil kedua model, keterkaitan antar-faktor, pemicu utama, dan tindak lanjut.
6. **Penyimpanan riwayat** — `history.py` menambah satu baris ke `data/user_history.csv` setiap analisis sukses (gagal simpan tidak menggagalkan analisis).

---

## Arsitektur Model

Dua model dilatih terpisah dari dua dataset berbeda, lalu digabung di lapisan aplikasi (*Hybrid Multi-Model*), bukan digabung paksa di level data.

| | Model 1 — Insomnia | Model 2 — Produktivitas |
| :--- | :--- | :--- |
| Algoritma | MLP (`MLPClassifier`) | MLP (`MLPClassifier`) |
| Dataset | Sleep Health & Lifestyle (374 baris) | Student Productivity (16.000 baris) |
| Fitur | 4 | 5 |
| Target | Biner (Insomnia / bukan) | 3 kelas (Rendah/Sedang/Tinggi) |
| File | `models/sleep_model.keras` + `sleep_scaler.pkl` | `models/productivity_model.keras` + `productivity_scaler.pkl` |

> **Catatan penting:** meskipun berekstensi `.keras`, kedua file model sebenarnya adalah objek **scikit-learn** yang disimpan dengan `joblib`. Jangan dimuat dengan `keras.models.load_model()` — gunakan `joblib.load()` seperti di `backend/prediction.py`.

Fitur Model 1 di-*clip* ke rentang data training agar input ekstrem tetap stabil:

```python
SLEEP_FEATURE_BOUNDS = [(5.8, 8.5), (4, 9), (30, 90), (3, 8)]
# durasi tidur, kualitas tidur, aktivitas fisik, tingkat stres
```

Pemetaan pilihan form ke angka untuk Model 2:

| Pilihan | `phone_usage_hours` | `coffee_intake_mg` |
| :--- | :--- | :--- |
| Tidak | 0.0 | 0 |
| Jarang | 1.0 | 100 |
| Sering | 2.0 | 250 |
| Selalu | 3.0 | 400 |

Pemetaan aktivitas fisik (Likert form → menit/hari, dipakai kedua model):

| Likert | Label form | Menit/hari |
| :--- | :--- | :--- |
| 1 | Sangat Jarang | 30 |
| 2 | Jarang | 45 |
| 3 | Cukup | 60 |
| 4 | Rutin | 75 |
| 5 | Sangat Rutin | 90 |

Hasil evaluasi terakhir (80/20 split, `random_state=42`):

| Model | Akurasi | Catatan |
| :--- | :--- | :--- |
| Insomnia | 0.9333 | data kecil (374 baris, 77 insomnia), recall insomnia 0.73 |
| Produktivitas | 0.4566 | 3 kelas (baseline acak ±0.33), kelas "Sedang" paling sulit |

---

## Struktur Proyek

```text
somna.ai/
├── app.py                      # Entry point (application factory)
├── config.py                   # Konfigurasi Flask (SECRET_KEY, DEBUG)
├── retrain.py                  # Retraining model dari data riwayat (CLI)
├── requirements.txt            # Dependensi Python
├── prd_somna_ai_final_v2_0.md  # Product Requirements Document
│
├── backend/
│   ├── routes.py               # Blueprint: /, /about, /analyze, /api/analyze, /history
│   ├── history.py              # Simpan & baca riwayat analisis (CSV)
│   ├── validators.py           # Validasi + konversi input form
│   ├── prediction.py           # Load model, inferensi JST, analisis terpadu
│   ├── preprocessing.py        # Placeholder utilitas pra-pemodelan
│   └── recommendation.py       # Placeholder engine rekomendasi (rule-based)
│
├── models/                     # Model JST + scaler (joblib)
│   ├── sleep_model.keras
│   ├── sleep_scaler.pkl
│   ├── productivity_model.keras
│   ├── productivity_scaler.pkl
│   └── backup/                 # Cadangan model lama sebelum retrain (gitignored)
│
├── dataset/
│   ├── raw/                    # CSV mentah (perlu diunduh dari Kaggle, lihat bawah)
│   ├── processed/              # sleep_cleaned.csv, productivity_cleaned.csv (data publik)
│   └── history/                # history.csv — data riwayat pengguna (gitignored)
│
├── notebooks/                  # Eksplorasi data & training (Colab)
│   ├── 01_data_exploration.ipynb
│   ├── 02_data_preprocessing.ipynb
│   ├── 03_productivity_model.ipynb
│   ├── 04_sleep_model.ipynb
│   └── 05_model_evaluation.ipynb
│
├── templates/
│   ├── base.html               # Layout + Tailwind CDN + Google Fonts
│   ├── index.html              # Landing page (form analisis + kartu hasil inline)
│   ├── result.html             # Halaman hasil penuh (jalur /analyze, tanpa JS)
│   ├── history.html            # Tabel riwayat analisis
│   ├── about.html              # Tentang sistem
│   ├── 404.html / 500.html     # Halaman error
│   └── components/             # navbar, hero, features, steps, form,
│                               # results (kartu hasil inline), tips, footer
│
├── static/
│   ├── css/                    # style.css, result.css (kartu analisis), responsive.css, dashboard.css
│   ├── js/                     # app.js (toggle + submit inline), result.js, form.js, main.js
│   └── images/
│
├── data/                       # user_history.csv (dibuat otomatis, tidak di-commit)
│
└── tests/                      # Placeholder pytest (belum berisi kasus uji)
```

---

## Kebutuhan Sistem

- Python **3.10 – 3.13** (proyek diuji pada Python 3.13)
- pip
- Git
- Koneksi internet (Tailwind CSS & Google Fonts dimuat via CDN)

> Python 3.14 belum diverifikasi. Jika memakai 3.14 dan muncul error aneh pada `scikit-learn`/`pandas`, gunakan Python 3.13.

---

## Cara Mengambil Proyek

```bash
git clone https://github.com/inirifyy/Somna.ai.git
cd Somna.ai
```

Atau unduh ZIP dari halaman GitHub → **Code → Download ZIP**, lalu ekstrak.

### Dataset mentah

File `dataset/raw/*.csv` di repo kosong (0 byte). Untuk melatih ulang model, unduh dataset:

1. **Sleep Health and Lifestyle Dataset** — Kaggle → simpan sebagai `dataset/raw/sleep_health_lifestyle.csv`
2. **Student Productivity Prediction Challenge** (`train.csv`) — Kaggle → simpan sebagai `dataset/raw/student_performance.csv`

Untuk **menjalankan aplikasi saja** dataset tidak diperlukan — cukup file model di `models/`. Dataset processed juga **tidak dipakai** saat retraining (lihat [Retraining Model](#retraining-model-data-riwayat)): model dilatih ulang hanya dari data riwayat pengguna.

---

## Cara Menjalankan

### 1. Buat virtual environment (disarankan)

**Windows (PowerShell):**

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
```

**Windows (CMD):**

```bat
python -m venv venv
venv\Scripts\activate.bat
```

**Linux / macOS:**

```bash
python3 -m venv venv
source venv/bin/activate
```

### 2. Install dependensi

```bash
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

### 3. Verifikasi cepat

```bash
python -c "from app import create_app; create_app(); print('OK')"
```

### 4. Jalankan server

```bash
python app.py
```

Buka **http://127.0.0.1:5000** di browser.

Server berjalan dengan `debug=True` (auto-reload saat file berubah). Untuk produksi, matikan debug di `config.py` dan gunakan WSGI server (mis. `waitress` / `gunicorn`).

---

## Endpoint & Contoh Request

| Method | Path | Fungsi |
| :--- | :--- | :--- |
| GET | `/` | Landing page + form analisis + kartu hasil inline |
| GET | `/about` | Halaman tentang sistem |
| POST | `/analyze` | Proses form → render halaman penuh `result.html` (fallback tanpa JS) |
| POST | `/api/analyze` | Versi JSON — **dipakai `app.js`** untuk menampilkan hasil inline |
| GET | `/history` | Riwayat analisis (terbaru dulu). `?format=json` untuk JSON, `?limit=N` (maks. 500) |

### Contoh `curl` (JSON API)

```bash
curl -X POST http://127.0.0.1:5000/api/analyze ^
  -H "Content-Type: application/json" ^
  -d "{\"durasi_tidur\":7,\"kualitas_tidur\":8,\"aktivitas_fisik\":3,\"tingkat_stres\":6,\"layar_sebelum_tidur\":\"Jarang\",\"konsumsi_kafein\":\"Jarang\"}"
```

Contoh respons sukses:

```json
{
  "ok": true,
  "produktivitas_label": "Tinggi",
  "produktivitas_confidence": 43.67,
  "insomnia_label": "Tidak Ada Gejala",
  "insomnia_confidence": 1.96,
  "insomnia_penjelasan": "Level Tidak Ada Gejala (skor di bawah 25%; skormu 2.0%). Pola kebiasaan tidurmu belum menunjukkan kemiripan yang berarti dengan pola insomnia pada data pelatihan model. ...",
  "analisis_terpadu": "Produktivitasmu terprediksi Tinggi: kebiasaanmu cenderung mendukung performa harian yang baik. Skrining insomnia berada di level Tidak Ada Gejala. Durasi tidur yang cukup sejalan dengan produktivitas yang tinggi. Pemicu utama: aktivitas fisik rendah (skala 1/5, sekitar 30 menit/hari). Mulailah dari satu atau dua faktor pemicu di atas agar perubahan mudah dijaga.",
  "ringkasan_input": [
    { "label": "Durasi Tidur", "nilai": "7 jam", "catatan": "Rentang optimal", "ok": true },
    { "label": "Aktivitas Fisik", "nilai": "Skala 1/5", "catatan": "≈30 menit/hari · Kurang", "ok": false },
    { "label": "Kualitas Tidur", "nilai": "8/10", "catatan": "Baik", "ok": true }
  ]
}
```

> `insomnia_confidence` adalah **skor indikasi insomnia (0–100%)**, bukan keyakinan pada label yang tampil. Label "Tidak Ada Gejala" dengan skor 2% berarti sinyal insomnia sangat kecil.

Contoh respons gagal validasi (`400`):

```json
{
  "ok": false,
  "errors": {
    "durasi_tidur": "Durasi tidur (jam) harus antara 2 dan 12."
  }
}
```

> Pada `/analyze` (HTML), error validasi mengembalikan halaman form dengan pesan error dan isian sebelumnya tetap terisi. Pada UI inline, error ditampilkan di kotak `#formErrors` di atas tombol submit.

---

## Kontrak Input Form

Nama field harus sama persis antara HTML dan backend.

| Field | Tipe | Rentang / Pilihan | Catatan |
| :--- | :--- | :--- | :--- |
| `durasi_tidur` | float | 2 – 12 jam | rata-rata 7 hari terakhir (slider UI: 0–14) |
| `kualitas_tidur` | int | 1 – 10 | 1 = buruk, 10 = sangat baik |
| `tingkat_stres` | int | 1 – 10 | 1 = sangat rendah, 10 = sangat tinggi |
| `aktivitas_fisik` | int | skala Likert 1 – 5 | dikonversi backend: 1→30, 2→45, 3→60, 4→75, 5→90 menit/hari |
| `layar_sebelum_tidur` | pilihan | Tidak, Jarang, Sering, Selalu | → `phone_usage_hours` |
| `konsumsi_kafein` | pilihan | Tidak, Jarang, Sering, Selalu | → `coffee_intake_mg` |

Angka desimal dengan koma (mis. `7,5`) otomatis dinormalkan menjadi `7.5`.

> `kesulitan_tidur` sudah **dihapus** dari form dan validasi (revisi kontrak 6 variabel). Kalau klien lama masih mengirimnya, field diabaikan tanpa error.

---

## Keluaran Sistem

Hasil muncul **inline** di kartu `#hasilInferensi` tepat di bawah form (tanpa pindah halaman), berisi:

1. **Kartu Klasifikasi Produktivitas** — label (Rendah/Sedang/Tinggi), chip level aktif, bar confidence, persentase.
2. **Kartu Skrining Insomnia** — label (Tidak Ada Gejala/Subthreshold/Sedang/Berat), chip level aktif, bar **skor indikasi** 0–100%, persentase.
3. **Kartu Analisis Terpadu** — dua paragraf berurutan:
   - **Paragraf 1:** penjelasan level skrining insomnia (arti level, tindak lanjut, catatan bahwa skor = kemiripan pola, bukan diagnosis).
   - **Paragraf 2:** kesimpulan analisis terpadu — ringkasan kedua hasil, keterkaitan kebiasaan ↔ hasil, daftar pemicu, dan tindak lanjut.
   - Di bawah paragraf: **3 stat box** — Durasi Tidur, Aktivitas Fisik (Likert + menit), Kualitas Tidur, masing-masing dengan status hijau (dalam rentang) atau kuning (perlu perhatian).
4. **Faktor yang Memengaruhi Hasil** — daftar variabel yang diperhitungkan.
5. **Catatan skrining** — pengingat bahwa hasil bukan diagnosis medis.

Halaman penuh `result.html` (jalur `POST /analyze`, tanpa JavaScript) menampilkan isi yang sama dengan tata letak kartu terpisah.

---

## Dataset

| Dataset | Baris | Kolom dipakai | Target |
| :--- | :--- | :--- | :--- |
| Sleep Health & Lifestyle | 374 | `Sleep Duration`, `Quality of Sleep`, `Physical Activity Level`, `Stress Level` | `Sleep Disorder` |
| Student Productivity | 16.000 | `sleep_hours`, `phone_usage_hours`, `coffee_intake_mg`, `exercise_minutes`, `stress_level` | `productivity_score` → 3 kelas |

Aturan preprocessing penting:

- `Sleep Disorder` yang kosong **tidak boleh** di-`dropna` — isi dengan `fillna('None')` karena merepresentasikan kategori normal.
- Target insomnia dikonversi biner: `Insomnia = 1`, lainnya `= 0`.
- `productivity_score` dibinning menjadi 3 kelas sebelum training.
- Split evaluasi: 80% train / 20% test (`train_test_split`).

Hasil pembersihan tersedia di `dataset/processed/` (`sleep_cleaned.csv`, `productivity_cleaned.csv`). Kedua file ini dipakai untuk training awal di notebook dan **tidak digabung** dengan data inputan/riwayat pengguna.

---

## Retraining Model (Data Riwayat)

Model bisa dilatih ulang dari data riwayat pengguna tanpa membuka notebook. Script: [`retrain.py`](retrain.py).

> **Data terpisah:** `dataset/processed/*.csv` adalah data referensi dari dataset publik dan **tidak digabung** dengan inputan pengguna. Retraining memakai data riwayat saja, jadi kedua file processed tetap bersih dan tidak pernah berubah.

### Format file riwayat

`dataset/history/history.csv` — satu baris per catatan, kolom gabungan kedua model. Kolom yang tidak relevan untuk suatu model **boleh kosong** (`NaN`).

| Kolom | Untuk model | Keterangan |
| :--- | :--- | :--- |
| `Sleep Duration`, `Quality of Sleep`, `Physical Activity Level`, `Stress Level` | Insomnia | fitur input |
| `target` | Insomnia | label: `1` = insomnia, `0` = bukan |
| `sleep_hours`, `phone_usage_hours`, `coffee_intake_mg`, `exercise_minutes`, `stress_level` | Produktivitas | fitur input |
| `productivity_class` | Produktivitas | label: `0` Rendah, `1` Sedang, `2` Tinggi |

Tanpa label, baris riwayat **tidak dipakai** (retraining ini *supervised*, bukan pseudo-labeling). Pastikan sistem riwayat nanti menyimpan umpan balik/label aktual pengguna.

> **Status integrasi riwayat:** file yang ditulis aplikasi saat ini adalah `data/user_history.csv` (kolom `durasi_tidur`, `aktivitas_fisik_likert/menit`, `kualitas_tidur`, `tingkat_stres`, `layar_sebelum_tidur`, `konsumsi_kafein`, plus **hasil prediksi**). File itu **belum** berisi label aktual, jadi belum bisa langsung dipakai `retrain.py`. Perlu langkah tambahan: ekspor ke `dataset/history/history.csv` dengan kolom fitur model + label dari umpan balik pengguna (`target`, `productivity_class`). Kolom prediksi (`insomnia_label`, `produktivitas_label`) bukan label — jangan dipakai sebagai ground truth.

> `dataset/history/*.csv` dan `models/backup/` masuk `.gitignore` — jangan commit data pribadi pengguna.

### Menjalankan

```bash
python retrain.py                       # default (min. 100 baris insomnia, 300 produktivitas)
python retrain.py --min-rows 500        # naikkan ambang batas data riwayat
python retrain.py --history path/lain.csv  # file riwayat lain
python retrain.py --force               # tetap simpan walau model lama lebih baik
```

Alur: baca data riwayat → buang baris tanpa label & duplikat → split 80/20 → latih `MLPClassifier` dengan hyperparameter sama seperti notebook → bandingkan akurasi dengan model lama pada test set riwayat yang sama → simpan kalau tidak lebih buruk.

### Pengaman

1. Skip kalau baris riwayat valid kurang dari ambang batas.
2. Skip kalau data hanya berisi 1 kelas.
3. Model lama di-backup ke `models/backup/<nama>_<timestamp>/` sebelum ditimpa.
4. Skip kalau model baru lebih buruk dari model lama pada data riwayat (kecuali `--force`).

> Konsekuensi desain ini: selama data riwayat masih sedikit, model lama (dilatih dari dataset publik) hampir selalu menang, sehingga retrain akan sering `SKIP`. Itu disengaja — model tidak diganti dengan model yang lebih lemah.

### Jadwal berkala

**Linux/macOS (cron, tiap Senin 02:00):**

```cron
0 2 * * 1 cd /path/ke/somna.ai && ./venv/bin/python retrain.py >> retrain.log 2>&1
```

**Windows (Task Scheduler):**

```bat
schtasks /Create /SC WEEKLY /D MON /TN "Somna Retrain" /TR "E:\path\ke\somna.ai\venv\Scripts\python.exe E:\path\ke\somna.ai\retrain.py" /ST 02:00
```

Setelah retrain, **restart server Flask** — `backend/prediction.py` meng-cache model di memori, jadi model baru baru terpakai setelah proses dijalankan ulang. (Saat `debug=True`, menulis file model memicu auto-reload.)

---

## Riwayat Perubahan

Ringkasan perubahan konsep pada versi ini dibandingkan versi awal.

### Konsep input

| Sebelum | Sesudah | Alasan |
| :--- | :--- | :--- |
| 7 variabel (termasuk `kesulitan_tidur`) | **6 variabel** — `kesulitan_tidur` dihapus | Menghindari fitur yang tumpang-tindih dengan skrining insomnia; form lebih ringkas |
| `aktivitas_fisik` dalam **menit** (slider) | `aktivitas_fisik` **skala Likert 1–5** (pill button) | Lebih mudah dijawab pengguna; backend memetakan ke menit untuk model (`1→30 … 5→90`) |
| Slider durasi 0–14 jam | Validator tetap **2–12 jam** | Konsisten dengan rentang data training |
| Tidak ada konfirmasi input | Kotak `#formErrors` per field | Error validasi jelas tanpa pindah halaman |

### Konsep output

| Sebelum | Sesudah | Alasan |
| :--- | :--- | :--- |
| Submit form → pindah ke `result.html` | **Inline card** di bawah form (`#hasilInferensi`), tanpa pindah halaman | Alur lebih cepat; pengguna tetap melihat form |
| Prediksi dihitung di JavaScript | Prediksi **selalu dari model JST di backend** (`fetch POST /api/analyze`) | JS hanya menampilkan; tidak ada lagi hitungan palsu di klien |
| Hybrid scoring insomnia (penyesuaian frekuensi kesulitan) | **Dihapus** — skor insomnia = probabilitas model apa adanya | Keputusan UI/UX; hasil model murni dan lebih mudah dipertanggungjawabkan |
| "Tingkat kepercayaan" pada insomnia | **"Skor indikasi (0–100%)"** | Skor insomnia adalah probabilitas insomnia, bukan keyakinan pada label |
| Analisis terpadu 1 paragraf generik | **2 paragraf**: (1) penjelasan level skrining insomnia, (2) kesimpulan analisis terpadu + pemicu + tindak lanjut | Pengguna paham arti level dulu, baru kesimpulan menyeluruh |
| Tanpa ringkasan angka | **3 stat box**: Durasi Tidur, Aktivitas Fisik (Likert + menit), Kualitas Tidur — status hijau/kuning | Memberi konteks angka di balik narasi |
| Kartu desain polos | Kartu "Analisis Terpadu" bergaya desain acuan (ikon + subjudul *Protokol sintesis multi-parameter* + stat box) | Menyesuaikan desain UI final |

### Perubahan teknis

- `app.js` tidak lagi mencegat submit dengan perhitungan manual; form di-`fetch` ke `POST /api/analyze` lalu dirender ke `#hasilInferensi`.
- `backend/recommendation.py`: tambah `ringkasan_input()` (3 stat box) dan pemisahan `penjelasan_insomnia()` sebagai paragraf pertama analisis.
- `backend/prediction.py`: `ctx` dibangun sekali, dipakai ulang untuk analisis dan ringkasan; `ringkasan_input` masuk ke payload hasil.
- `static/css/result.css`: kelas `.analysis-card`, `.analysis-head`, `.analysis-stats`, `.stat-box`, `.stat-hint.ok/.warn` (+ layout vertikal di mobile).
- `retrain.py`: retraining hanya dari `dataset/history/history.csv` (data publik `dataset/processed/*.csv` **tidak** digabung), dengan backup model + guard akurasi.
- `templates/result.html` tetap tersedia sebagai jalur fallback tanpa JavaScript (`POST /analyze`).

> Catatan: `kesulitan_tidur` dan hybrid scoring **tidak akan dikembalikan** pada versi ini. Kalau klien lama masih mengirim `kesulitan_tidur`, field diabaikan tanpa error.

---

## Troubleshooting

**`ModuleNotFoundError: No module named 'joblib'` (atau `flask`, `sklearn`)**

Penyebab hampir selalu: paket terinstal di interpreter yang berbeda dari yang menjalankan aplikasi. Cek interpreter aktif:

```bash
python -c "import sys; print(sys.executable)"
python -m pip -V
```

Path pada dua perintah di atas harus menunjuk Python yang sama. Lalu install ulang:

```bash
python -m pip install -r requirements.txt
```

Cara paling aman: aktifkan virtual environment (lihat [Cara Menjalankan](#cara-menjalankan)) sebelum install dan sebelum `python app.py`.

**Model gagal dimuat / `Invalid load key`**

File model adalah objek scikit-learn hasil `joblib.dump`. Muat dengan `joblib.load(...)`, bukan `keras.models.load_model(...)`. Pastikan juga versi `scikit-learn` tidak terlalu jauh berbeda dari versi saat model dilatih.

**Halaman tampil tanpa styling**

Tailwind dimuat dari CDN — butuh koneksi internet. Jika offline, styling tidak akan muncul.

**Port 5000 sudah dipakai**

```bash
python -c "from app import create_app; create_app().run(port=5001)"
```

## Tim

| Anggota | Peran |
| :--- | :--- |
| **Aidil** | AI & Arsitektur Sistem — arsitektur JST, training model, pipeline retraining, dokumentasi AI |
| **Rify** | Data & Backend Flask — pembersihan dataset, training model insomnia, backend & validasi |
| **Inri** | Frontend & Integrasi UI — desain UI, template Jinja2, CSS/JS, integrasi form |

Dokumen kebutuhan lengkap: [`prd_somna_ai_final_v2_0.md`](prd_somna_ai_final_v2_0.md)
