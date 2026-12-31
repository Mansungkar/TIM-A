import io
import pandas as pd
import numpy as np

# =========================================================
# 1. PEMBACAAN FILE & TEMPLATE CSV (UNTUK halaman_stok.py)
# =========================================================
def baca_file_unggahan(uploaded_file):
    """Membaca file CSV atau Excel unggahan dan mengembalikan (df, list_error)."""
    try:
        nama = getattr(uploaded_file, "name", str(uploaded_file)).lower()
        if nama.endswith(".csv"):
            df = pd.read_csv(uploaded_file)
        elif nama.endswith((".xlsx", ".xls")):
            df = pd.read_excel(uploaded_file)
        else:
            return None, ["Format file tidak didukung. Harap unggah file .csv atau .xlsx."]
        return df, []
    except Exception as e:
        return None, [f"Gagal membaca file: {e}"]


def buat_template_csv():
    """Menghasilkan template CSV standar StokPintar UMKM beserta kolom opsional."""
    contoh = pd.DataFrame([
        {"tanggal": "2026-01-01", "sku": "BRG-001", "nama_produk": "Kopi Arabika 1kg", "qty": 12, "harga": 115000, "promo": 0, "libur": 1, "cuaca": "Cerah"},
        {"tanggal": "2026-01-02", "sku": "BRG-001", "nama_produk": "Kopi Arabika 1kg", "qty": 9, "harga": 115000, "promo": 0, "libur": 0, "cuaca": "Hujan"},
        {"tanggal": "2026-01-01", "sku": "BRG-002", "nama_produk": "Gula Aren Cair", "qty": 18, "harga": 32000, "promo": 1, "libur": 1, "cuaca": "Cerah"},
    ])
    return contoh.to_csv(index=False).encode("utf-8")


# =========================================================
# 2. VALIDASI SKEMA, KUALITAS DATA & DETEKSI INTERMITTENT
# =========================================================
def validasi_dan_bersihkan_data(df_raw, ambang_intermittent=0.35):
    """
    Memvalidasi kolom wajib/opsional, membersihkan duplikat, missing values & angka negatif,
    mengecek rentang 6-12 bulan, serta mendeteksi produk intermittent otomatis.
    """
    laporan = {
        "valid": False,
        "pesan_error": [],
        "peringatan": [],
        "baris_bersih": 0,
        "jumlah_sku": 0,
        "rentang_hari": 0,
        "duplikat_dihapus": 0,
        "missing_dibersihkan": 0,
        "negatif_dibersihkan": 0,
        "produk_intermittent": [],
    }

    if df_raw is None or df_raw.empty:
        laporan["pesan_error"].append("File kosong atau tidak memiliki baris data.")
        return pd.DataFrame(), laporan

    df = df_raw.copy()
    df.columns = [str(c).strip().lower() for c in df.columns]

    # Pemetaan sinonim kolom agar fleksibel untuk file kasir UMKM
    alias_kolom = {
        "tanggal_transaksi": "tanggal",
        "date": "tanggal",
        "tgl": "tanggal",
        "kode_produk": "sku",
        "kode_barang": "sku",
        "produk": "nama_produk",
        "item": "nama_produk",
        "jumlah_terjual": "qty",
        "terjual": "qty",
        "jumlah": "qty",
    }
    df = df.rename(columns={k: v for k, v in alias_kolom.items() if k in df.columns and v not in df.columns})

    # Buat kolom sku otomatis dari nama_produk jika file hanya punya nama_produk
    if "sku" not in df.columns and "nama_produk" in df.columns:
        df["sku"] = df["nama_produk"].astype(str).str.strip().str.upper().str.replace(r"\s+", "-", regex=True)
    if "nama_produk" not in df.columns and "sku" in df.columns:
        df["nama_produk"] = df["sku"].astype(str)

    kolom_wajib = ["tanggal", "sku", "nama_produk", "qty"]
    kurang = [k for k in kolom_wajib if k not in df.columns]
    if kurang:
        laporan["pesan_error"].append(f"Kolom wajib tidak ditemukan: {', '.join(kurang)}")
        return pd.DataFrame(), laporan

    # Validasi & pembersihan tanggal
    df["tanggal"] = pd.to_datetime(df["tanggal"], errors="coerce")
    tgl_invalid = int(df["tanggal"].isna().sum())
    if tgl_invalid > 0:
        laporan["peringatan"].append(f"{tgl_invalid} baris dengan format tanggal tidak valid telah dihapus.")
    df = df.dropna(subset=["tanggal", "sku"]).copy()

    if df.empty:
        laporan["pesan_error"].append("Tidak ada baris tersisa setelah memfilter tanggal yang valid.")
        return pd.DataFrame(), laporan

    # Bersihkan string SKU & nama produk
    df["sku"] = df["sku"].astype(str).str.strip().str.upper()
    df["nama_produk"] = df["nama_produk"].astype(str).str.strip()

    # Hitung & bersihkan missing values dan angka negatif pada qty
    df["qty"] = pd.to_numeric(df["qty"], errors="coerce")
    missing_qty = int(df["qty"].isna().sum())
    negatif_qty = int((df["qty"] < 0).sum())
    df["qty"] = df["qty"].fillna(0.0).clip(lower=0.0)

    laporan["missing_dibersihkan"] = missing_qty
    laporan["negatif_dibersihkan"] = negatif_qty
    if missing_qty > 0:
        laporan["peringatan"].append(f"{missing_qty} nilai kosong pada kolom penjualan diisi menjadi 0.")
    if negatif_qty > 0:
        laporan["peringatan"].append(f"{negatif_qty} nilai negatif pada kolom penjualan dikoreksi menjadi 0.")

    # Lengkapi kolom opsional (harga, promo, libur, cuaca)
    default_opsional = {"harga": 0.0, "promo": 0, "libur": 0, "cuaca": "Normal"}
    for kol, val in default_opsional.items():
        if kol not in df.columns:
            df[kol] = val
        elif kol == "harga":
            df[kol] = pd.to_numeric(df[kol], errors="coerce").fillna(0.0).clip(lower=0.0)

    # Hapus duplikat berdasarkan tanggal + sku
    sebelum_dup = len(df)
    df = df.drop_duplicates(subset=["tanggal", "sku"], keep="last").sort_values(["sku", "tanggal"]).reset_index(drop=True)
    laporan["duplikat_dihapus"] = sebelum_dup - len(df)

    # Cek rentang waktu (syarat ideal 6-12 bulan = 180-365 hari)
    tgl_min, tgl_max = df["tanggal"].min(), df["tanggal"].max()
    rentang_hari = int((tgl_max - tgl_min).days) + 1
    if rentang_hari < 180:
        laporan["peringatan"].append(
            f"Rentang data baru {rentang_hari} hari (< 6 bulan). Disarankan 180–365 hari agar akurasi musiman optimal."
        )

    # Deteksi otomatis produk intermittent (hari penjualan = 0 > 35%)
    rentang_full = pd.date_range(tgl_min, tgl_max, freq="D")
    produk_intermittent = []
    for sku, grup in df.groupby("sku"):
        harian = grup.groupby("tanggal")["qty"].sum().reindex(rentang_full, fill_value=0.0)
        if float((harian == 0).mean()) > ambang_intermittent:
            produk_intermittent.append(sku)

    if produk_intermittent:
        laporan["peringatan"].append(
            f"Terdeteksi {len(produk_intermittent)} produk intermittent ({', '.join(produk_intermittent[:5])}) — otomatis diarahkan ke metode Croston."
        )

    laporan["valid"] = True
    laporan["baris_bersih"] = len(df)
    laporan["jumlah_sku"] = int(df["sku"].nunique())
    laporan["rentang_hari"] = rentang_hari
    laporan["produk_intermittent"] = produk_intermittent

    return df, laporan


# =========================================================
# 3. PEMISAHAN DATA HOLD-OUT BERBASIS WAKTU (TANPA ACAK)
# =========================================================
def pisah_data_holdout(df, rasio_holdout=0.15):
    """Memisahkan 15% hari terakhir tiap SKU sebagai data uji rahasia (hold-out)."""
    kol_tgl = "tanggal" if "tanggal" in df.columns else "tanggal_transaksi"
    kol_sku = "sku" if "sku" in df.columns else "nama_produk"
    train_list, holdout_list = [], []

    for _, grup in df.groupby(kol_sku):
        g = grup.sort_values(kol_tgl).reset_index(drop=True)
        n_test = max(1, int(round(len(g) * rasio_holdout)))
        if len(g) <= 5:
            train_list.append(g)
        else:
            train_list.append(g.iloc[:-n_test])
            holdout_list.append(g.iloc[-n_test:])

    df_train = pd.concat(train_list, ignore_index=True) if train_list else pd.DataFrame(columns=df.columns)
    df_holdout = pd.concat(holdout_list, ignore_index=True) if holdout_list else pd.DataFrame(columns=df.columns)
    return df_train, df_holdout


# =========================================================
# 4. FUNGSI KOMPATIBILITAS UNTUK model_prediksi.py & beranda
# =========================================================
def deteksi_pola_permintaan(df_sku, ambang_intermittent=0.35):
    """Mendeteksi apakah deret waktu SKU bersifat intermittent atau reguler."""
    if isinstance(df_sku, pd.Series):
        rasio_nol = float((df_sku == 0).mean())
    else:
        kol = "qty" if "qty" in df_sku.columns else ("jumlah_terjual" if "jumlah_terjual" in df_sku.columns else df_sku.columns[-1])
        rasio_nol = float((df_sku[kol] == 0).mean())
    return "intermittent" if rasio_nol > ambang_intermittent else "reguler"


def siapkan_deret_waktu_sku(df, sku_atau_produk, frekuensi="D"):
    """Menyiapkan deret waktu harian/mingguan utuh untuk satu SKU tertentu."""
    kol_tgl = "tanggal" if "tanggal" in df.columns else "tanggal_transaksi"
    kol_sku = "sku" if "sku" in df.columns else "nama_produk"
    kol_qty = "qty" if "qty" in df.columns else "jumlah_terjual"

    df_sub = df[df[kol_sku] == sku_atau_produk].copy()
    if df_sub.empty and "nama_produk" in df.columns:
        df_sub = df[df["nama_produk"] == sku_atau_produk].copy()
    if df_sub.empty:
        return pd.DataFrame(columns=[kol_tgl, kol_qty])

    df_sub[kol_tgl] = pd.to_datetime(df_sub[kol_tgl])
    rentang = pd.date_range(df_sub[kol_tgl].min(), df_sub[kol_tgl].max(), freq=frekuensi)
    ts = (
        df_sub.groupby(kol_tgl)[kol_qty]
        .sum()
        .reindex(rentang, fill_value=0.0)
        .reset_index()
    )
    ts.columns = [kol_tgl, kol_qty]
    return ts


def ekspor_laporan_excel(df_prediksi, df_stok=None, ringkasan=None):
    """Mengekspor data prediksi/stok ke format biner Excel (.xlsx)."""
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
