# backend/prediction.py
# Tugas file ini: menjalankan 2 model JST + hybrid scoring dan menyusun hasil
# untuk result.html.
#
# Logika (mapping, clip, hybrid scoring, kategori, analisis terpadu) = versi Aidil,
# TIDAK diubah. Satu-satunya tambahan: model dimuat saat pertama kali dibutuhkan
# (bukan saat import), supaya aplikasi tidak langsung mati kalau file model
# belum ada / rusak. Kalau model ada, hasilnya sama persis dengan versi aslinya.

import os

import joblib
import numpy as np

from backend.recommendation import buat_analisis_terpadu, penjelasan_insomnia, ringkasan_input

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MODEL_DIR = os.path.join(BASE_DIR, "models")

# Cache: model cukup dimuat sekali, bukan setiap ada request.x`
_cache = {}


def _muat(nama):
    """Memuat model + scaler ('sleep' atau 'productivity'). Mengembalikan dict."""
    if nama not in _cache:
        try:
            _cache[nama] = {
                "model": joblib.load(os.path.join(MODEL_DIR, f"{nama}_model.keras")),
                "scaler": joblib.load(os.path.join(MODEL_DIR, f"{nama}_scaler.pkl")),
            }
        except Exception as e:
            _cache[nama] = {"error": f"{type(e).__name__}: {e}"}
    return _cache[nama]


# Mapping frekuensi form -> nilai numerik (lihat PRD §4.C)
PHONE_USAGE_MAP = {"Tidak": 0.0, "Jarang": 1.0, "Sering": 2.0, "Selalu": 3.0}
COFFEE_INTAKE_MAP = {"Tidak": 0, "Jarang": 100, "Sering": 250, "Selalu": 400}
# --- Hybrid scoring (insomnia adjustment) removed per UI/UX design decision ---
# Kepercayaan model langsung digunakan tanpa penyesuaian frekuensi kesulitan.
# Alasan: UI/UX belum dibuat, tidak perlu mengintegrasikan adjustmen ke skor.
# ---------------------------------------------------------------------------

# Aktivitas fisik di form sekarang skala Likert 1-5. Model dilatih dengan satuan menit/hari
# (Model 1: 30-90 menit), jadi tiap level dipetakan ke 5 pilihan menit yang dulu ada di form.
AKTIVITAS_LIKERT_KE_MENIT = {1: 30, 2: 45, 3: 60, 4: 75, 5: 90}

PRODUCTIVITY_LABELS = ["Rendah", "Sedang", "Tinggi"]

# Rentang fitur saat training Model 1 — clip agar input ekstrem tetap stabil
SLEEP_FEATURE_BOUNDS = [
    (5.8, 8.5),   # Sleep Duration
    (4, 9),       # Quality of Sleep
    (30, 90),     # Physical Activity Level
    (3, 8),       # Stress Level
]

BELUM_TERSEDIA = "Belum tersedia"


def _clip(values, bounds):
    return [min(max(v, lo), hi) for v, (lo, hi) in zip(values, bounds)]


def _insomnia_category(score):
    if score < 25:
        return "Tidak Ada Gejala"
    if score < 50:
        return "Subthreshold"
    if score < 75:
        return "Sedang"
    return "Berat"


def preprocess_inputs(durasi_tidur, kualitas_tidur, aktivitas_fisik, tingkat_stres,
                      layar_sebelum_tidur, konsumsi_kafein, kesulitan_tidur=None):
    """
    Jalankan 2 model JST + hybrid scoring. Return dict untuk result.html.

    aktivitas_fisik : skala Likert 1-5 (dikonversi ke menit untuk model).
    kesulitan_tidur : OPSIONAL. Field ini sudah dihapus dari form; kalau None,
                      adjustment hybrid scoring = 0 (model murni).
    """
    durasi_tidur = float(durasi_tidur)
    kualitas_tidur = int(kualitas_tidur)
    aktivitas_likert = int(aktivitas_fisik)
    aktivitas_fisik = AKTIVITAS_LIKERT_KE_MENIT[aktivitas_likert]   # menit/hari, dipakai model
    tingkat_stres = int(tingkat_stres)

    insomnia_label, insomnia_score = None, None
    prod_label, prod_confidence = None, None
    pesan_model = []

    # --- Model 1: Insomnia (Sleep Duration, Quality, Physical Activity, Stress) ---
    sleep = _muat("sleep")
    if "error" in sleep:
        pesan_model.append(f"Model insomnia belum bisa dimuat ({sleep['error']})")
    else:
        x1 = _clip([durasi_tidur, kualitas_tidur, aktivitas_fisik, tingkat_stres], SLEEP_FEATURE_BOUNDS)
        prob_insomnia = sleep["model"].predict_proba(sleep["scaler"].transform([x1]))[0][1] * 100

        # Tanpa hybrid scoring: gunakan probabilitas mentah langsung
        insomnia_score = float(np.clip(prob_insomnia, 0, 100))
        insomnia_label = _insomnia_category(insomnia_score)

    # --- Model 2: Produktivitas (sleep, phone, coffee, exercise, stress) ---
    prod = _muat("productivity")
    if "error" in prod:
        pesan_model.append(f"Model produktivitas belum bisa dimuat ({prod['error']})")
    else:
        phone_usage_hours = PHONE_USAGE_MAP.get(layar_sebelum_tidur, 1.0)
        coffee_intake_mg = COFFEE_INTAKE_MAP.get(konsumsi_kafein, 100)
        x2 = [durasi_tidur, phone_usage_hours, coffee_intake_mg, aktivitas_fisik, tingkat_stres]

        x2_scaled = prod["scaler"].transform([x2])
        prod_idx = int(prod["model"].predict(x2_scaled)[0])
        prod_label = PRODUCTIVITY_LABELS[prod_idx]
        prod_confidence = float(np.max(prod["model"].predict_proba(x2_scaled)[0]) * 100)

    ctx = {
        "durasi_tidur": durasi_tidur,
        "kualitas_tidur": kualitas_tidur,
        "aktivitas_fisik_likert": aktivitas_likert,
        "aktivitas_fisik_menit": aktivitas_fisik,
        "tingkat_stres": tingkat_stres,
        "layar_sebelum_tidur": layar_sebelum_tidur,
        "konsumsi_kafein": konsumsi_kafein,
        "kesulitan_tidur": kesulitan_tidur,
    }
    analisis = buat_analisis_terpadu(ctx, prod_label, insomnia_label)

    hasil = {
        "produktivitas_label": prod_label or BELUM_TERSEDIA,
        "produktivitas_confidence": round(prod_confidence, 2) if prod_label else None,
        "insomnia_label": insomnia_label or BELUM_TERSEDIA,
        "insomnia_confidence": round(insomnia_score, 2) if insomnia_label else None,
        "insomnia_penjelasan": penjelasan_insomnia(insomnia_label, insomnia_score),
        "analisis_terpadu": analisis,
        "ringkasan_input": ringkasan_input(ctx),
    }
    if pesan_model:                      # hanya muncul kalau ada model yang gagal dimuat
        hasil["pesan_model"] = pesan_model
    return hasil