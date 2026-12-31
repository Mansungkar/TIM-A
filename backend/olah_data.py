import pandas as pd
import numpy as np

# =========================================================
# 1. VALIDASI SKEMA DATA CSV / EXCEL & KOLOM OPSIONAL
# =========================================================
KOLOM_WAJIB = ["tanggal_transaksi", "nama_produk", "jumlah_terjual"]

def baca_dan_validasi_data(file_atau_df):
    """
    Membaca file CSV/Excel atau DataFrame, memvalidasi kolom wajib,
    dan melengkapi kolom opsional (harga, stok, promo, libur, cuaca).
    """
    if isinstance(file_atau_df, pd.DataFrame):
        df = file_atau_df.copy()
    else:
        nama_file = getattr(file_atau_df, "name", str(file_atau_df)).lower()
        if nama_file.endswith(".csv"):
            df = pd.read_csv(file_atau_df)
        elif nama_file.endswith((".xlsx", ".xls")):
            df = pd.read_excel(file_atau_df)
        else:
            raise ValueError("Format file tidak didukung. Gunakan CSV atau Excel (.xlsx).")

    # Normalisasi nama kolom (huruf kecil & tanpa spasi berlebih)
    df.columns = [str(c).strip().lower() for c in df.columns]

    # Cek kolom wajib
    kolom_kurang = [k for k in KOLOM_WAJIB if k not in df.columns]
    if kolom_kurang:
        raise ValueError(f"Kolom wajib tidak ditemukan: {', '.join(kolom_kurang)}")

    # Konversi tanggal transaksi
    df["tanggal_transaksi"] = pd.to_datetime(df["tanggal_transaksi"], errors="coerce")
    df = df.dropna(subset=["tanggal_transaksi", "nama_produk"]).copy()
    df["nama_produk"] = df["nama_produk"].astype(str).str.strip()

    # Lengkapi kolom opsional jika belum tersedia di data UMKM
    default_opsional = {
        "harga": 0.0,
        "stok": 0,
        "promo": 0,
        "libur": 0,
        "cuaca": "Normal"
    }
    kolom_opsional_terdeteksi = []
    for kol, val_default in default_opsional.items():
        if kol in df.columns:
            kolom_opsional_terdeteksi.append(kol)
        else:
            df[kol] = val_default

    df = df.sort_values(["nama_produk", "tanggal_transaksi"]).reset_index(drop=True)
    return df, kolom_opsional_terdeteksi


# =========================================================
# 2. RINGKASAN KUALITAS DATA & DETEKSI PRODUK INTERMITTENT
# =========================================================
def cek_dan_bersihkan_kualitas(df, ambang_intermittent=0.35):
    """
    Mendeteksi missing values & angka negatif, mengecek rentang 6-12 bulan,
    serta menandai produk intermittent secara otomatis.
    """
    df_clean = df.copy()

    # Hitung missing values & angka negatif sebelum pembersihan
    jumlah_missing = int(df_clean[["jumlah_terjual", "harga", "stok"]].isna().sum().sum())
    df_clean["jumlah_terjual"] = pd.to_numeric(df_clean["jumlah_terjual"], errors="coerce")
    df_clean["harga"] = pd.to_numeric(df_clean["harga"], errors="coerce").fillna(0.0)
    df_clean["stok"] = pd.to_numeric(df_clean["stok"], errors="coerce").fillna(0)

    jumlah_negatif = int((df_clean["jumlah_terjual"] < 0).sum())

    # Bersihkan missing & nilai negatif secara aman
    df_clean["jumlah_terjual"] = df_clean["jumlah_terjual"].fillna(0).clip(lower=0)
    df_clean["harga"] = df_clean["harga"].clip(lower=0)
    df_clean["stok"] = df_clean["stok"].clip(lower=0)

    # Cek rentang waktu data (hari & bulan)
    tgl_min = df_clean["tanggal_transaksi"].min()
    tgl_max = df_clean["tanggal_transaksi"].max()
    total_hari = int((tgl_max - tgl_min).days) + 1 if pd.notna(tgl_min) else 0
    total_bulan = round(total_hari / 30.0, 1)
    status_rentang = "Ideal (6–12 Bulan)" if 180 <= total_hari <= 365 else (
        "Kurang dari 6 Bulan (Akurasi Terbatas)" if total_hari < 180 else "Lebih dari 12 Bulan"
    )

    # Deteksi otomatis produk intermittent (banyak hari penjualan = 0)
    info_sku = []
    produk_intermittent = []

    for sku, grup in df_clean.groupby("nama_produk"):
        # Reindex harian agar hari tanpa transaksi tetap terhitung sebagai 0
        rentang_harian = pd.date_range(tgl_min, tgl_max, freq="D")
        harian = grup.groupby("tanggal_transaksi")["jumlah_terjual"].sum().reindex(rentang_harian, fill_value=0)
        rasio_nol = float((harian == 0).mean())
        is_intermittent = rasio_nol > ambang_intermittent

        if is_intermittent:
            produk_intermittent.append(sku)

        info_sku.append({
            "nama_produk": sku,
            "rasio_hari_nol_persen": round(rasio_nol * 100, 1),
            "tipe_permintaan": "Intermittent (Croston)" if is_intermittent else "Reguler",
            "total_terjual": int(harian.sum())
        })

    df_clean["is_intermittent"] = df_clean["nama_produk"].isin(produk_intermittent)

    ringkasan = {
        "total_baris": len(df_clean),
        "jumlah_sku": df_clean["nama_produk"].nunique(),
        "tanggal_mulai": tgl_min.strftime("%Y-%m-%d") if pd.notna(tgl_min) else "-",
        "tanggal_akhir": tgl_max.strftime("%Y-%m-%d") if pd.notna(tgl_max) else "-",
        "durasi_hari": total_hari,
        "durasi_bulan": total_bulan,
        "status_rentang": status_rentang,
        "missing_values_ditemukan": jumlah_missing,
        "angka_negatif_ditemukan": jumlah_negatif,
        "produk_intermittent": produk_intermittent,
        "detail_sku": pd.DataFrame(info_sku)
    }

    return df_clean, ringkasan


# =========================================================
# 3. PEMISAHAN DATA HOLD-OUT BERBASIS WAKTU (TANPA ACAK)
# =========================================================
def pisah_data_holdout(df, rasio_holdout=0.15):
    """
    Memisahkan sebagian hari paling akhir tiap produk sebagai data uji rahasia (hold-out)
    agar tidak tercampur dengan data latih (mencegah data leakage).
    """
    daftar_train = []
    daftar_holdout = []

    for sku, grup in df.groupby("nama_produk"):
        grup_urut = grup.sort_values("tanggal_transaksi").reset_index(drop=True)
        n_total = len(grup_urut)
        n_holdout = max(1, int(round(n_total * rasio_holdout)))

        if n_total <= 5:
            # Jika data terlalu sedikit, seluruhnya masuk data latih
            daftar_train.append(grup_urut)
        else:
            daftar_train.append(grup_urut.iloc[:-n_holdout])
            daftar_holdout.append(grup_urut.iloc[-n_holdout:])

    df_train = pd.concat(daftar_train, ignore_index=True) if daftar_train else pd.DataFrame(columns=df.columns)
    df_holdout = pd.concat(daftar_holdout, ignore_index=True) if daftar_holdout else pd.DataFrame(columns=df.columns)

    return df_train, df_holdout
# =========================================================
# 4. FUNGSI KOMPATIBILITAS UNTUK model_prediksi.py
# =========================================================
def deteksi_pola_permintaan(df_sku, ambang_intermittent=0.35):
    """Mendeteksi apakah deret waktu SKU bersifat intermittent atau reguler."""
    if isinstance(df_sku, pd.Series):
        rasio_nol = float((df_sku == 0).mean())
    else:
        kol = "jumlah_terjual" if "jumlah_terjual" in df_sku.columns else df_sku.columns[-1]
        rasio_nol = float((df_sku[kol] == 0).mean())
    return "intermittent" if rasio_nol > ambang_intermittent else "reguler"


def siapkan_deret_waktu_sku(df, nama_produk, frekuensi="D"):
    """Menyiapkan deret waktu harian/mingguan yang utuh untuk satu SKU tertentu."""
    df_sub = df[df["nama_produk"] == nama_produk].copy()
    if df_sub.empty:
        return pd.DataFrame(columns=["tanggal_transaksi", "jumlah_terjual"])

    df_sub["tanggal_transaksi"] = pd.to_datetime(df_sub["tanggal_transaksi"])
    tgl_min = df_sub["tanggal_transaksi"].min()
    tgl_max = df_sub["tanggal_transaksi"].max()
    rentang = pd.date_range(tgl_min, tgl_max, freq=frekuensi)

    ts = (
        df_sub.groupby("tanggal_transaksi")["jumlah_terjual"]
        .sum()
        .reindex(rentang, fill_value=0)
        .reset_index()
    )
    ts.columns = ["tanggal_transaksi", "jumlah_terjual"]
    return ts
import io

def ekspor_laporan_excel(df_prediksi, df_stok=None, ringkasan=None):
    """Mengekspor data prediksi/stok ke format biner Excel (.xlsx) untuk tombol unduh."""
    output = io.BytesIO()
    with pd.ExcelWriter(output, engine="openpyxl") as writer:
        if isinstance(df_prediksi, pd.DataFrame):
            df_prediksi.to_excel(writer, sheet_name="Prediksi_dan_Order", index=False)
        if isinstance(df_stok, pd.DataFrame):
            df_stok.to_excel(writer, sheet_name="Data_Stok", index=False)
        if isinstance(ringkasan, dict):
            df_ringkas = pd.DataFrame([
                {"Parameter": k, "Nilai": str(v)}
                for k, v in ringkasan.items()
                if not isinstance(v, pd.DataFrame)
            ])
            df_ringkas.to_excel(writer, sheet_name="Ringkasan", index=False)
    output.seek(0)
    return output.getvalue()
