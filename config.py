# Pengaturan dasar aplikasi Somna.ai
import os

BASE_DIR = os.path.abspath(os.path.dirname(__file__))


class Config:
    # Kunci rahasia untuk keamanan form di Flask
    SECRET_KEY = 'somna-ai-kunci-rahasia'

    # Mode debug aktif agar error mudah dibaca saat membuat program
    DEBUG = True

    # Lokasi file riwayat analisis (diisi otomatis tiap user klik Analisis).
    # Tes bisa menimpa nilai ini lewat app.config['HISTORY_PATH'].
    HISTORY_PATH = os.path.join(BASE_DIR, 'data', 'user_history.csv')
