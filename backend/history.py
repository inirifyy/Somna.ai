# backend/history.py
# Tugas file ini: menyimpan riwayat analisis ke CSV (data/user_history.csv)
# setiap kali pengguna menekan tombol Analisis, dan membacanya kembali untuk /history.
#
# Kenapa CSV (bukan SQLite)?
#   - Format sama dengan dataset training (mudah dibuka di Excel / pandas / Colab),
#     jadi riwayat bisa langsung dipakai untuk evaluasi atau retraining berkala.
#   - Hanya memakai modul bawaan Python (csv), tidak menambah dependensi.
#
# Yang disimpan: input pengguna + hasil prediksi + waktu. TIDAK disimpan: nama,
# IP, akun, atau identitas apa pun (anonim).

import csv
import os
import threading
from datetime import datetime

# Urutan kolom di file CSV. Jangan ubah urutan tanpa memigrasi file lama.
HISTORY_FIELDS = [
    "timestamp",
    "durasi_tidur",
    "kualitas_tidur",
    "aktivitas_fisik_likert",
    "aktivitas_fisik_menit",
    "tingkat_stres",
    "layar_sebelum_tidur",
    "konsumsi_kafein",
    "produktivitas_label",
    "produktivitas_confidence",
    "insomnia_label",
    "insomnia_score",
]

# Flask development server berjalan multi-thread: kunci ini mencegah dua request
# menulis ke file pada saat yang sama (baris bisa tercampur).
_lock = threading.Lock()


def _susun_baris(data, hasil):
    """Gabungkan input yang sudah tervalidasi + hasil prediksi menjadi satu baris."""
    # Import di dalam fungsi supaya history.py tidak bergantung ke prediction saat di-import.
    from backend.prediction import AKTIVITAS_LIKERT_KE_MENIT, BELUM_TERSEDIA

    def _label(nilai):
        return "" if nilai == BELUM_TERSEDIA else nilai

    def _angka(nilai):
        return "" if nilai is None else nilai

    return {
        "timestamp": datetime.now().astimezone().isoformat(timespec="seconds"),
        "durasi_tidur": data["durasi_tidur"],
        "kualitas_tidur": data["kualitas_tidur"],
        "aktivitas_fisik_likert": data["aktivitas_fisik"],
        "aktivitas_fisik_menit": AKTIVITAS_LIKERT_KE_MENIT[data["aktivitas_fisik"]],
        "tingkat_stres": data["tingkat_stres"],
        "layar_sebelum_tidur": data["layar_sebelum_tidur"],
        "konsumsi_kafein": data["konsumsi_kafein"],
        "produktivitas_label": _label(hasil.get("produktivitas_label")),
        "produktivitas_confidence": _angka(hasil.get("produktivitas_confidence")),
        "insomnia_label": _label(hasil.get("insomnia_label")),
        "insomnia_score": _angka(hasil.get("insomnia_confidence")),
    }


def simpan_riwayat(data, hasil, path):
    """
    Menambahkan satu baris ke file riwayat. Mengembalikan True kalau berhasil.

    Gagal menyimpan TIDAK boleh membuat analisis ikut gagal: pengguna tetap harus
    melihat hasilnya. Karena itu error ditangkap dan hanya dikembalikan sebagai False.
    """
    try:
        baris = _susun_baris(data, hasil)
        with _lock:
            os.makedirs(os.path.dirname(path), exist_ok=True)
            perlu_header = not os.path.exists(path) or os.path.getsize(path) == 0
            with open(path, "a", newline="", encoding="utf-8") as f:
                writer = csv.DictWriter(f, fieldnames=HISTORY_FIELDS)
                if perlu_header:
                    writer.writeheader()
                writer.writerow(baris)
        return True
    except Exception:
        return False


def baca_riwayat(path, limit=50):
    """Membaca riwayat, urutan terbaru dulu. File belum ada -> daftar kosong."""
    if not os.path.exists(path):
        return []
    with _lock:
        with open(path, newline="", encoding="utf-8") as f:
            baris = list(csv.DictReader(f))
    baris.reverse()
    return baris[:limit] if limit else baris
