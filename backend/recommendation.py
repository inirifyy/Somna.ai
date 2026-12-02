# backend/recommendation.py
# Tugas file ini: rule-based engine (aturan if-else) yang menyusun analisis dan
# rekomendasi dari input pengguna + hasil prediksi.
# Semua ambang batas di bawah adalah USULAN dan perlu dicocokkan dengan sumber
# yang bisa dikutip kelompok (tandai di dokumentasi).

DISCLAIMER = (
    "Hasil ini adalah skrining awal berbasis model statistik, bukan diagnosis medis. "
    "Jika keluhan tidur berlangsung lama atau mengganggu aktivitas, "
    "konsultasikan dengan tenaga kesehatan profesional."
)


def _analisis_tidur(data):
    catatan = []
    rekomendasi = []

    durasi = data["sleep_duration"]
    if durasi < 6:
        catatan.append(f"Durasi tidurmu {durasi} jam, tergolong kurang.")
        rekomendasi.append("Majukan jam tidur secara bertahap, misalnya 15 menit lebih awal setiap hari.")
    elif durasi < 7:
        catatan.append(f"Durasi tidurmu {durasi} jam, sedikit di bawah rentang yang umum disarankan (7-9 jam).")
        rekomendasi.append("Usahakan mendekati 7-9 jam tidur per malam.")
    elif durasi <= 9:
        catatan.append(f"Durasi tidurmu {durasi} jam, berada di rentang yang umum disarankan.")
    else:
        catatan.append(f"Durasi tidurmu {durasi} jam, cukup panjang.")
        rekomendasi.append("Jika tetap lelah walau tidur panjang, perhatikan kualitas tidurmu.")

    if data["sleep_quality"] <= 2:
        catatan.append("Kualitas tidurmu dinilai rendah.")
        rekomendasi.append("Jaga kamar tetap gelap, tenang, dan sejuk, serta tidur di jam yang konsisten.")

    if data["sleep_difficulty"] >= 4:
        catatan.append("Kamu cukup sering mengalami kesulitan tidur di malam hari.")
        rekomendasi.append("Buat rutinitas santai sebelum tidur. Jika berlangsung berminggu-minggu, "
                           "pertimbangkan berkonsultasi dengan tenaga kesehatan.")

    return catatan, rekomendasi


def _analisis_ponsel(data):
    nilai = data["phone_before_bed"]
    if nilai >= 4:
        return (["Penggunaan ponsel sebelum tidurmu tergolong sering."],
                ["Letakkan ponsel di luar jangkauan saat waktu tidur atau aktifkan mode fokus."])
    if nilai == 3:
        return (["Penggunaan ponsel sebelum tidurmu tergolong sedang."],
                ["Coba batasi layar secara bertahap sebelum tidur."])
    return (["Kebiasaan ponsel sebelum tidurmu tergolong terkendali."], [])


def _analisis_aktivitas(data):
    menit = data["physical_activity"]
    if menit < 20:
        return ([f"Aktivitas fisikmu {menit} menit per hari, tergolong rendah."],
                ["Mulai dari jalan santai 10-15 menit per hari lalu tingkatkan perlahan."])
    if menit < 45:
        return ([f"Aktivitas fisikmu {menit} menit per hari, cukup."],
                ["Pertahankan, dan tambah bertahap bila memungkinkan."])
    return ([f"Aktivitas fisikmu {menit} menit per hari, tergolong baik."], [])


def _analisis_gaya_hidup(data):
    catatan, rekomendasi = [], []
    if data["caffeine_freq"] >= 4:
        catatan.append("Konsumsi kafeinmu tergolong sering.")
        rekomendasi.append("Kurangi kafein di sore dan malam hari.")
    if data["stress_level"] >= 4:
        catatan.append("Tingkat stresmu tergolong tinggi.")
        rekomendasi.append("Coba latihan napas atau menulis jurnal singkat sebelum tidur.")
    return catatan, rekomendasi


def _penjelasan(prediksi):
    kalimat = []
    prod = prediksi["produktivitas"]
    ins = prediksi["insomnia"]

    if prod["tersedia"]:
        kalimat.append(f"Perkiraan tingkat produktivitasmu: {prod['kategori']} (skor {prod['skor']}).")
    else:
        kalimat.append("Prediksi produktivitas belum tersedia.")

    if ins["tersedia"]:
        kalimat.append(
            f"Pola kebiasaanmu memiliki kemiripan dengan pola insomnia pada data pelatihan: "
            f"{ins['kategori']}. Ini bukan diagnosis dan bukan ukuran keparahan klinis."
        )
    else:
        kalimat.append("Skrining insomnia belum tersedia.")

    return " ".join(kalimat)


def buat_rekomendasi(data, prediksi):
    """Pintu masuk utama. Mengembalikan dict yang langsung bisa dipakai result.html."""
    hasil = {}
    semua_saran = []

    for kunci, fungsi in [
        ("analisis_tidur", _analisis_tidur),
        ("analisis_ponsel", _analisis_ponsel),
        ("analisis_aktivitas", _analisis_aktivitas),
        ("analisis_gaya_hidup", _analisis_gaya_hidup),
    ]:
        catatan, saran = fungsi(data)
        hasil[kunci] = catatan
        semua_saran.extend(saran)

    hasil["rekomendasi"] = semua_saran or ["Kebiasaanmu sudah cukup baik, pertahankan."]
    hasil["penjelasan"] = _penjelasan(prediksi)
    hasil["disclaimer"] = DISCLAIMER
    return hasil

# ===========================================================================
# BAGIAN BARU: teks penjelasan Skrining Insomnia & Analisis Terpadu
# (dipakai oleh backend/prediction.py -> tampil di result.html)
# ===========================================================================

# Ambang batas kategori harus sama dengan prediction._insomnia_category():
#   skor < 25 / < 50 / < 75 / >= 75
INSOMNIA_LEVEL_INFO = {
    "Tidak Ada Gejala": {
        "rentang": "skor di bawah 25%",
        "arti": (
            "Pola kebiasaan tidurmu belum menunjukkan kemiripan yang berarti dengan pola "
            "insomnia pada data pelatihan model. Tidak ada sinyal kuat yang perlu dikhawatirkan "
            "saat ini."
        ),
        "tindak_lanjut": "Pertahankan jadwal tidur yang teratur dan kebiasaan yang sudah baik.",
    },
    "Subthreshold": {
        "rentang": "skor 25% sampai di bawah 50%",
        "arti": (
            "Mulai ada beberapa tanda yang mirip pola insomnia, tetapi masih di bawah ambang "
            "yang biasanya dianggap bermasalah. Ini belum tentu gangguan tidur; lebih tepat "
            "dibaca sebagai peringatan dini."
        ),
        "tindak_lanjut": (
            "Perbaiki kebiasaan yang menjadi pemicu dan pantau pola tidurmu beberapa minggu ke depan."
        ),
    },
    "Sedang": {
        "rentang": "skor 50% sampai di bawah 75%",
        "arti": (
            "Pola kebiasaanmu cukup mirip dengan pola insomnia pada data pelatihan. "
            "Kebiasaan tidurmu layak mendapat perhatian serius sebelum keluhan menetap "
            "dan mengganggu aktivitas siang hari."
        ),
        "tindak_lanjut": (
            "Mulai terapkan perbaikan kebiasaan tidur. Jika keluhan berlangsung berminggu-minggu "
            "atau mengganggu aktivitas, konsultasikan dengan tenaga kesehatan."
        ),
    },
    "Berat": {
        "rentang": "skor 75% ke atas",
        "arti": (
            "Pola kebiasaanmu sangat mirip dengan pola insomnia pada data pelatihan. "
            "Ini sinyal kuat bahwa kebiasaan tidurmu perlu ditangani, bukan hanya diperhatikan."
        ),
        "tindak_lanjut": (
            "Sangat disarankan berkonsultasi dengan tenaga kesehatan atau dokter untuk "
            "pemeriksaan lebih lanjut, sambil memperbaiki kebiasaan tidur."
        ),
    },
}

# Catatan penting yang selalu menyertai hasil skrining (jujur soal batas model).
CATATAN_SKOR_INSOMNIA = (
    "Skor ini adalah probabilitas dari model JST yang dilatih pada dataset Sleep Health & "
    "Lifestyle, jadi menunjukkan kemiripan pola, bukan ukuran keparahan klinis dan bukan diagnosis."
)

PRODUKTIVITAS_ARTI = {
    "Rendah": "kebiasaanmu saat ini cenderung belum mendukung performa harian yang optimal",
    "Sedang": "kebiasaanmu cukup mendukung performa harian, tetapi masih ada ruang untuk ditingkatkan",
    "Tinggi": "kebiasaanmu cenderung mendukung performa harian yang baik",
}


def ringkasan_input(ctx):
    """
    3 kartu ringkasan input untuk kartu 'Analisis Terpadu' di result.html.
    ok=True -> hijau (dalam rentang), ok=False -> netral/peringatan.
    """
    durasi = ctx["durasi_tidur"]
    if 7 <= durasi <= 9:
        durasi_catatan, durasi_ok = "Rentang optimal", True
    elif durasi < 7:
        durasi_catatan, durasi_ok = "Di bawah 7-9 jam", False
    else:
        durasi_catatan, durasi_ok = "Di atas 9 jam", False

    likert = ctx["aktivitas_fisik_likert"]
    if likert >= 4:
        aktivitas_catatan, aktivitas_ok = "Rutin", True
    elif likert == 3:
        aktivitas_catatan, aktivitas_ok = "Cukup", True
    else:
        aktivitas_catatan, aktivitas_ok = "Kurang", False

    kualitas = ctx["kualitas_tidur"]
    if kualitas >= 7:
        kualitas_catatan, kualitas_ok = "Baik", True
    elif kualitas >= 5:
        kualitas_catatan, kualitas_ok = "Cukup", True
    else:
        kualitas_catatan, kualitas_ok = "Rendah", False

    return [
        {
            "label": "Durasi Tidur",
            "nilai": f"{durasi:g} jam",
            "catatan": durasi_catatan,
            "ok": durasi_ok,
        },
        {
            "label": "Aktivitas Fisik",
            "nilai": f"Skala {likert}/5",
            "catatan": f"≈{ctx['aktivitas_fisik_menit']} menit/hari · {aktivitas_catatan}",
            "ok": aktivitas_ok,
        },
        {
            "label": "Kualitas Tidur",
            "nilai": f"{kualitas}/10",
            "catatan": kualitas_catatan,
            "ok": kualitas_ok,
        },
    ]


def penjelasan_insomnia(label, skor):
    """
    Teks 'arti level' untuk kartu Skrining Insomnia.
    Mengembalikan string kosong kalau model insomnia belum tersedia.
    """
    info = INSOMNIA_LEVEL_INFO.get(label)
    if not info or skor is None:
        return ""
    return (
        f"Level {label} ({info['rentang']}; skormu {skor:.1f}%). "
        f"{info['arti']} {info['tindak_lanjut']} {CATATAN_SKOR_INSOMNIA}"
    )


def _kumpulkan_pemicu(ctx):
    """Daftar faktor pemicu dari input pengguna (ambang sama seperti versi sebelumnya)."""
    pemicu = []
    if ctx["durasi_tidur"] < 7:
        pemicu.append(f"durasi tidur pendek ({ctx['durasi_tidur']:g} jam)")
    if ctx["kualitas_tidur"] < 6:
        pemicu.append(f"kualitas tidur rendah ({ctx['kualitas_tidur']}/10)")
    if ctx["aktivitas_fisik_likert"] <= 2:
        pemicu.append(
            f"aktivitas fisik rendah (skala {ctx['aktivitas_fisik_likert']}/5, "
            f"sekitar {ctx['aktivitas_fisik_menit']} menit/hari)"
        )
    if ctx["tingkat_stres"] >= 7:
        pemicu.append(f"tingkat stres tinggi ({ctx['tingkat_stres']}/10)")
    if ctx["layar_sebelum_tidur"] in ("Sering", "Selalu"):
        pemicu.append(f"paparan layar {ctx['layar_sebelum_tidur'].lower()} sebelum tidur")
    if ctx["konsumsi_kafein"] in ("Sering", "Selalu"):
        pemicu.append(f"konsumsi kafein {ctx['konsumsi_kafein'].lower()}")
    # kesulitan_tidur sudah dihapus dari form; hanya dipakai kalau (suatu saat) dikirim lagi
    if ctx.get("kesulitan_tidur") in ("Sering", "Selalu"):
        pemicu.append(f"kesulitan tidur {ctx['kesulitan_tidur'].lower()}")
    return pemicu


def _kumpulkan_keterkaitan(ctx, prod_label, insomnia_label):
    """
    Kalimat sintesis yang menghubungkan hasil KEDUA model dengan kebiasaan pengguna.
    Setiap aturan hanya aktif kalau kondisinya benar-benar terpenuhi.
    """
    k = []
    pendek = ctx["durasi_tidur"] < 7
    kafein_tinggi = ctx["konsumsi_kafein"] in ("Sering", "Selalu")
    layar_tinggi = ctx["layar_sebelum_tidur"] in ("Sering", "Selalu")
    ada_indikasi = insomnia_label not in (None, "Tidak Ada Gejala")

    if prod_label == "Tinggi" and pendek and kafein_tinggi:
        k.append(
            "Produktivitas yang tinggi tampaknya ditopang konsumsi kafein di tengah tidur yang "
            "kurang, pola yang berisiko tidak bertahan lama dan bisa memperburuk kualitas tidur"
        )
    elif prod_label in ("Rendah", "Sedang") and pendek:
        k.append(
            f"durasi tidur {ctx['durasi_tidur']:g} jam yang kurang dari 7 jam sejalan dengan "
            "produktivitas yang belum optimal"
        )
    elif prod_label == "Tinggi" and not pendek:
        k.append("durasi tidur yang cukup sejalan dengan produktivitas yang tinggi")

    if ada_indikasi and layar_tinggi:
        k.append(
            "penggunaan layar sebelum tidur dapat menunda rasa kantuk dan memperkuat "
            "indikasi gangguan tidur"
        )
    if ada_indikasi and ctx["tingkat_stres"] >= 7:
        k.append("stres yang tinggi ikut memperkuat indikasi gangguan tidur")
    if ada_indikasi and kafein_tinggi and not (prod_label == "Tinggi" and pendek):
        k.append("kafein yang sering dikonsumsi dapat mengganggu kemampuan tertidur")
    return k


def buat_analisis_terpadu(ctx, prod_label, insomnia_label):
    """
    Menyusun narasi 'Analisis Terpadu' (satu paragraf) dari:
      ctx            : dict input yang sudah bersih (lihat prediction.preprocess_inputs)
      prod_label     : hasil Model 2 (Rendah/Sedang/Tinggi) atau None
      insomnia_label : hasil Model 1 + hybrid scoring atau None

    Urutan kalimat: (1) ringkasan hasil, (2) keterkaitan kebiasaan <-> hasil,
    (3) pemicu utama, (4) penutup/tindak lanjut.
    """
    pemicu = _kumpulkan_pemicu(ctx)

    # (1) Ringkasan hasil
    if prod_label and insomnia_label:
        bagian = [
            f"Produktivitasmu terprediksi {prod_label}: {PRODUKTIVITAS_ARTI[prod_label]}. "
            f"Skrining insomnia berada di level {insomnia_label}."
        ]
    elif prod_label:
        bagian = [f"Produktivitasmu terprediksi {prod_label}; skrining insomnia belum tersedia."]
    elif insomnia_label:
        bagian = [f"Skrining insomnia berada di level {insomnia_label}; prediksi produktivitas belum tersedia."]
    else:
        bagian = ["Prediksi model belum tersedia, berikut analisis berdasarkan jawabanmu."]

    # (2) Keterkaitan antar-faktor
    keterkaitan = _kumpulkan_keterkaitan(ctx, prod_label, insomnia_label)
    if keterkaitan:
        kalimat = "; ".join(keterkaitan)
        bagian.append(kalimat[0].upper() + kalimat[1:] + ".")

    # (3) Pemicu utama
    if pemicu:
        bagian.append("Pemicu utama: " + "; ".join(pemicu) + ".")

    # (4) Penutup
    if insomnia_label in ("Sedang", "Berat"):
        bagian.append(
            "Prioritaskan perbaikan faktor di atas dan pertimbangkan konsultasi dengan "
            "tenaga kesehatan bila keluhan menetap."
        )
    elif pemicu:
        bagian.append("Mulailah dari satu atau dua faktor pemicu di atas agar perubahan mudah dijaga.")
    else:
        bagian.append("Pola tidur dan gaya hidupmu tergolong sehat, pertahankan kebiasaan baik ini.")

    return " ".join(bagian)
