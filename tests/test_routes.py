# Tes untuk bagian backend: validasi (Likert, kesulitan_tidur dihapus), route, dan riwayat.
# Jalankan dari folder proyek:  python -m pytest tests -q

import csv

import pytest

from app import create_app
from backend.history import HISTORY_FIELDS
from backend.validators import validate_input

PAYLOAD = {
    "durasi_tidur": 7,
    "kualitas_tidur": 8,
    "aktivitas_fisik": 3,          # Likert 1-5
    "tingkat_stres": 6,
    "layar_sebelum_tidur": "Jarang",
    "konsumsi_kafein": "Jarang",
}


@pytest.fixture
def client(tmp_path):
    app = create_app()
    app.config["TESTING"] = True
    app.config["HISTORY_PATH"] = str(tmp_path / "user_history.csv")   # jangan sentuh data asli
    return app.test_client()


# ---------------- validators ----------------

@pytest.mark.parametrize("nilai", [1, 2, 3, 4, 5, "3"])
def test_aktivitas_likert_valid(nilai):
    data, errors = validate_input(dict(PAYLOAD, aktivitas_fisik=nilai))
    assert errors == {}
    assert data["aktivitas_fisik"] == int(nilai)


@pytest.mark.parametrize("nilai", [0, 6, 60, -1, "2.5", "abc", ""])
def test_aktivitas_likert_tidak_valid(nilai):
    _, errors = validate_input(dict(PAYLOAD, aktivitas_fisik=nilai))
    assert "aktivitas_fisik" in errors


def test_kesulitan_tidur_tidak_lagi_wajib():
    data, errors = validate_input(PAYLOAD)          # tanpa kesulitan_tidur
    assert errors == {}
    assert "kesulitan_tidur" not in data


def test_kesulitan_tidur_dari_form_lama_diabaikan():
    data, errors = validate_input(dict(PAYLOAD, kesulitan_tidur="NGAWUR"))
    assert errors == {}                              # tidak divalidasi lagi
    assert "kesulitan_tidur" not in data


# ---------------- routes ----------------

def test_api_analyze_sukses(client):
    r = client.post("/api/analyze", json=PAYLOAD)
    assert r.status_code == 200
    body = r.get_json()
    assert body["ok"] is True
    for kunci in ("produktivitas_label", "insomnia_label", "analisis_terpadu", "insomnia_penjelasan"):
        assert kunci in body


def test_api_analyze_menolak_aktivitas_menit(client):
    r = client.post("/api/analyze", json=dict(PAYLOAD, aktivitas_fisik=60))
    assert r.status_code == 400
    assert "aktivitas_fisik" in r.get_json()["errors"]


def test_analyze_html_merender_hasil(client):
    r = client.post("/analyze", json=PAYLOAD)
    assert r.status_code == 200
    assert b"Hasil Inferensi" in r.data


# ---------------- riwayat ----------------

def test_history_kosong_di_awal(client):
    r = client.get("/history?format=json")
    assert r.status_code == 200
    assert r.get_json() == {"ok": True, "jumlah": 0, "riwayat": []}
    assert b"Belum Ada Riwayat" in client.get("/history").data


def test_setiap_analisis_tersimpan(client):
    client.post("/api/analyze", json=PAYLOAD)
    client.post("/analyze", json=dict(PAYLOAD, durasi_tidur=5))
    data = client.get("/history?format=json").get_json()
    assert data["jumlah"] == 2
    assert data["riwayat"][0]["durasi_tidur"] == "5.0"    # terbaru dulu (disimpan sebagai float)
    assert data["riwayat"][1]["aktivitas_fisik_menit"] == "60"   # Likert 3 -> 60 menit


def test_input_tidak_valid_tidak_tersimpan(client):
    client.post("/api/analyze", json=dict(PAYLOAD, durasi_tidur=99))
    assert client.get("/history?format=json").get_json()["jumlah"] == 0


def test_file_csv_punya_header_dan_kolom_benar(client):
    client.post("/api/analyze", json=PAYLOAD)
    path = client.application.config["HISTORY_PATH"]
    with open(path, newline="", encoding="utf-8") as f:
        baris = list(csv.DictReader(f))
    assert list(baris[0].keys()) == HISTORY_FIELDS
    assert len(baris) == 1


def test_limit_riwayat(client):
    for _ in range(3):
        client.post("/api/analyze", json=PAYLOAD)
    assert client.get("/history?format=json&limit=2").get_json()["jumlah"] == 2


def test_gagal_simpan_tidak_merusak_analisis(client, tmp_path):
    # path menunjuk ke FILE biasa sebagai "folder" -> penulisan pasti gagal
    blok = tmp_path / "bukan_folder"
    blok.write_text("x")
    client.application.config["HISTORY_PATH"] = str(blok / "user_history.csv")
    r = client.post("/api/analyze", json=PAYLOAD)
    assert r.status_code == 200 and r.get_json()["ok"] is True
