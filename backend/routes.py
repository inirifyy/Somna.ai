from flask import Blueprint, current_app, jsonify, render_template, request

from backend.history import baca_riwayat, simpan_riwayat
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

    # Riwayat otomatis: dipanggil dari satu tempat ini, jadi /analyze dan /api/analyze
    # sama-sama tercatat. Gagal simpan tidak mengganggu hasil untuk pengguna.
    simpan_riwayat(data, hasil, current_app.config['HISTORY_PATH'])

    return hasil, {}


# 1. Halaman utama (form input kebiasaan tidur)
@main_bp.route('/')
def index():
    return render_template('index.html', errors={}, nilai={})


# 2. Halaman tentang Somna.ai
@main_bp.route('/about')
def about():
    return render_template('about.html')


# 3. Endpoint saat tombol analisis ditekan (mengirim data form)
@main_bp.route('/analyze', methods=['POST'])
def analyze():
    sumber = request.get_json(silent=True) or request.form
    hasil, errors = _proses(sumber)

    if errors:
        # Kembali ke form, bawa pesan error dan isian lama supaya tidak hilang
        return render_template('index.html', errors=errors, nilai=sumber), 400

    # Kirim hasil ke result.html via Jinja2
    return render_template('result.html', **hasil)


# 4. Versi JSON, enak untuk testing endpoint (curl / Postman) atau fetch() dari JavaScript
@main_bp.route('/api/analyze', methods=['POST'])
def api_analyze():
    sumber = request.get_json(silent=True) or request.form
    hasil, errors = _proses(sumber)

    if errors:
        return jsonify({'ok': False, 'errors': errors}), 400

    return jsonify({'ok': True, **hasil})


# 5. Riwayat analisis (terbaru dulu). Tambahkan ?format=json untuk versi JSON,
#    dan ?limit=N untuk jumlah baris (default 50, maksimal 500).
@main_bp.route('/history')
def history():
    limit = request.args.get('limit', default=50, type=int)
    limit = max(1, min(limit, 500))

    riwayat = baca_riwayat(current_app.config['HISTORY_PATH'], limit=limit)

    if request.args.get('format') == 'json':
        return jsonify({'ok': True, 'jumlah': len(riwayat), 'riwayat': riwayat})

    return render_template('history.html', riwayat=riwayat, limit=limit)
