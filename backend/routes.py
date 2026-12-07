from flask import Blueprint, current_app, jsonify, render_template, request

from backend.history import simpan_riwayat
from backend.prediction import preprocess_inputs
from backend.validators import validate_input

# Blueprint untuk mengelompokkan halaman
main_bp = Blueprint('main', __name__)


def _proses(form):
    """
    Alur: validasi -> prediksi -> simpan riwayat.
    Mengembalikan (hasil, errors). Kalau ada error, hasil = None dan riwayat TIDAK disimpan.
    """
    data, errors = validate_input(form)
    if errors:
        return None, errors

    hasil = preprocess_inputs(**data)

    # Riwayat otomatis disimpan ke CSV. Gagal simpan tidak mengganggu hasil untuk pengguna.
    simpan_riwayat(data, hasil, current_app.config['HISTORY_PATH'])

    return hasil, {}


# 1. Halaman utama (single-page: form input & hasil analisis di halaman yang sama)
@main_bp.route('/')
def index():
    return render_template('index.html', errors={}, nilai={})


# 2. Endpoint JSON untuk memproses form tanpa pindah halaman (dipanggil fetch() dari JavaScript)
@main_bp.route('/api/analyze', methods=['POST'])
def api_analyze():
    sumber = request.get_json(silent=True) or request.form
    hasil, errors = _proses(sumber)

    if errors:
        return jsonify({'ok': False, 'errors': errors}), 400

    return jsonify({'ok': True, **hasil})
