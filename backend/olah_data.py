from io import BytesIO
from typing import Dict, List, Tuple

import numpy as np
import pandas as pd

# Standar nama kolom wajib dan sinonim umum dari file POS/Excel UMKM
KOLOM_WAJIB = ["tanggal", "sku", "nama_produk", "terjual"]
SINONIM_KOLOM = {
    "date": "tanggal",
    "tgl": "tanggal",
    "waktu": "tanggal",
    "kode_barang": "sku",
    "kode_produk": "sku",
    "id_produk": "sku",
    "produk": "nama_produk",
    "barang": "nama_produk",
    "item": "nama_produk",
    "qty": "terjual",
    "jumlah": "terjual",
    "penjualan": "terjual",
    "sales": "terjual",
    "harga": "harga_satuan",
    "price": "harga_satuan",
}


def baca_file_unggahan(uploaded_file) -> Tuple[pd.DataFrame, List[str]]:
    """Membaca file CSV atau Excel (.xlsx/.xls) dari Streamlit/FastAPI menjadi DataFrame."""
    errors = []
    nama_file = uploaded_file.name.lower()
    try:
        if nama_file.endswith(".csv"):
            df = pd.read_csv(uploaded_file)
        elif nama_file.endswith((".xlsx", ".xls")):
            df = pd.read_excel(uploaded_file)
        else:
            return pd.DataFrame(), ["Format file tidak didukung. Gunakan file .csv atau .xlsx."]
    except Exception as exc:
        return pd.DataFrame(), [f"Gagal membaca file: {exc}"]

    if df.empty:
        errors.append("File kosong dan tidak memiliki baris transaksi.")
    return df, errors


def validasi_dan_bersihkan_data(df_raw: pd.DataFrame) -> Tuple[pd.DataFrame, Dict]:
    """
    Memvalidasi skema data, membersihkan missing value, duplikat, nilai negatif,
    dan menyusun laporan kualitas data otomatis.
    """
    laporan = {
        "valid": False,
        "pesan_error": [],
        "peringatan": [],
        "baris_awal": len(df_raw),
        "baris_bersih": 0,
        "duplikat_dihapus": 0,
        "missing_dihapus": 0,
        "negatif_diperbaiki": 0,
        "jumlah_sku": 0,
        "rentang_hari": 0,
    }

    if df_raw.empty:
        laporan["pesan_error"].append("Dataset kosong.")
        return pd.DataFrame(), laporan

    df = df_raw.copy()
    # Normalisasi nama kolom (huruf kecil, spasi jadi underscore, petakan sinonim)
    df.columns = [str(c).strip().lower().replace(" ", "_") for c in df.columns]
    df = df.rename(columns={k: v for k, v in SINONIM_KOLOM.items() if k in df.columns})

    # Cek kelengkapan 4 kolom wajib
    kolom_kurang = [k for k in KOLOM_WAJIB if k not in df.columns]
    if kolom_kurang:
        laporan["pesan_error"].append(
            f"Kolom wajib tidak ditemukan: {', '.join(kolom_kurang)}. "
            f"Pastikan file memiliki kolom: tanggal, sku, nama_produk, terjual."
        )
        return pd.DataFrame(), laporan

    if "harga_satuan" not in df.columns:
        df["harga_satuan"] = 0.0

    # 1. Konversi & pembersihan kolom tanggal
    df["tanggal"] = pd.to_datetime(df["tanggal"], errors="coerce")
    invalid_dates = int(df["tanggal"].isna().sum())
    if invalid_dates > 0:
        laporan["peringatan"].append(f"{invalid_dates} baris dengan format tanggal tidak valid telah dibuang.")
    df = df.dropna(subset=["tanggal", "sku", "nama_produk"])

    # 2. Konversi numerik pada kolom terjual & harga_satuan
    df["terjual"] = pd.to_numeric(df["terjual"], errors="coerce")
    df["harga_satuan"] = pd.to_numeric(df["harga_satuan"], errors="coerce").fillna(0.0)

    missing_terjual = int(df["terjual"].isna().sum())
    if missing_terjual > 0:
        laporan["missing_dihapus"] = missing_terjual
        laporan["peringatan"].append(f"{missing_terjual} baris dengan nilai 'terjual' kosong telah dibersihkan.")
    df = df.dropna(subset=["terjual"])

    # 3. Tangani nilai penjualan negatif (misal retur yang tercatat minus)
    negatif_mask = df["terjual"] < 0
    if negatif_mask.any():
        laporan["negatif_diperbaiki"] = int(negatif_mask.sum())
        df.loc[negatif_mask, "terjual"] = 0.0
        laporan["peringatan"].append(
            f"{laporan['negatif_diperbaiki']} baris bernilai negatif disesuaikan menjadi 0."
        )

    # 4. Bersihkan teks SKU & nama produk, lalu hapus duplikat identik
    df["sku"] = df["sku"].astype(str).str.strip().str.upper()
    df["nama_produk"] = df["nama_produk"].astype(str).str.strip()

    sebelum_dedup = len(df)
    df = df.drop_duplicates(subset=["tanggal", "sku", "nama_produk", "terjual"])
    laporan["duplikat_dihapus"] = sebelum_dedup - len(df)

    # 5. Agregasi transaksi harian per SKU & urutkan berdasarkan waktu (anti-shuffle)
    df_harian = (
        df.groupby(["tanggal", "sku", "nama_produk"], as_index=False)
        .agg(terjual=("terjual", "sum"), harga_satuan=("harga_satuan", "max"))
        .sort_values(["sku", "tanggal"])
        .reset_index(drop=True)
    )

    if df_harian.empty:
        laporan["pesan_error"].append("Tidak ada data valid yang tersisa setelah pembersihan.")
        return pd.DataFrame(), laporan

    rentang_hari = (df_harian["tanggal"].max() - df_harian["tanggal"].min()).days + 1
    if rentang_hari < 180:
        laporan["peringatan"].append(
            f"Rentang data baru {rentang_hari} hari (< 6 bulan / 180 hari). "
            "Model musiman & perbandingan jangka panjang lebih akurat jika data >= 6 bulan."
        )

    laporan["valid"] = True
    laporan["baris_bersih"] = len(df_harian)
    laporan["jumlah_sku"] = int(df_harian["sku"].nunique())
    laporan["rentang_hari"] = int(rentang_hari)
    return df_harian, laporan


def siapkan_deret_waktu_sku(df_sales: pd.DataFrame, sku: str) -> pd.DataFrame:
    """
    Mengambil data 1 SKU dan melengkapi tanggal yang bolong (hari libur/tidak ada transaksi)
    dengan nilai terjual = 0 agar deret waktu kontinyu harian.
    """
    sub = df_sales[df_sales["sku"] == sku].copy()
    if sub.empty:
        return pd.DataFrame(columns=["tanggal", "terjual"])

    sub["tanggal"] = pd.to_datetime(sub["tanggal"])
    sub = sub.groupby("tanggal", as_index=False)["terjual"].sum()

    rentang_penuh = pd.date_range(start=sub["tanggal"].min(), end=sub["tanggal"].max(), freq="D")
    df_kontinyu = pd.DataFrame({"tanggal": rentang_penuh}).merge(sub, on="tanggal", how="left")
    df_kontinyu["terjual"] = df_kontinyu["terjual"].fillna(0.0)
    return df_kontinyu.sort_values("tanggal").reset_index(drop=True)


def deteksi_pola_permintaan(series_terjual: pd.Series) -> Dict:
    """
    Mengklasifikasikan karakteristik permintaan produk menggunakan metode Syntetos-Boylan:
    - ADI (Average Demand Interval): rata-rata jarak hari antar transaksi
    - CV2 (Squared Coefficient of Variation): tingkat fluktuasi jumlah pembelian
    Digunakan untuk merekomendasikan metode Croston pada item intermittent/lumpy.
    """
    y = np.asarray(series_terjual, dtype=float)
    non_zero_idx = np.where(y > 0)[0]

    if len(non_zero_idx) <= 1:
        return {"pola": "Intermittent (Sangat Jarang)", "adi": float(len(y)), "cv2": 0.0, "is_intermittent": True}

    intervals = np.diff(non_zero_idx)
    adi = float(np.mean(intervals)) if len(intervals) > 0 else float(len(y))
    non_zero_vals = y[non_zero_idx]
    mean_val = float(np.mean(non_zero_vals))
    cv2 = float((np.std(non_zero_vals) / mean_val) ** 2) if mean_val > 0 else 0.0

    is_intermittent = adi >= 1.32
    if adi < 1.32 and cv2 < 0.49:
        pola = "Smooth (Rutin & Stabil)"
    elif adi >= 1.32 and cv2 < 0.49:
        pola = "Intermittent (Jarang Terjual)"
    elif adi < 1.32 and cv2 >= 0.49:
        pola = "Erratic (Rutin tapi Fluktuatif)"
    else:
        pola = "Lumpy (Jarang & Fluktuatif)"

    return {
        "pola": pola,
        "adi": round(adi, 2),
        "cv2": round(cv2, 2),
        "is_intermittent": is_intermittent,
    }


def buat_template_csv() -> bytes:
    """Menghasilkan contoh file CSV standar untuk diunduh pengguna UMKM."""
    contoh = pd.DataFrame({
        "tanggal": ["2026-01-01", "2026-01-01", "2026-01-02", "2026-01-02"],
        "sku": ["BRG-001", "BRG-002", "BRG-001", "BRG-002"],
        "nama_produk": ["Beras Ramos 5kg", "Minyak Goreng 2L", "Beras Ramos 5kg", "Minyak Goreng 2L"],
        "terjual": [12, 8, 15, 10],
        "harga_satuan": [72000, 34000, 72000, 34000],
    })
    return contoh.to_csv(index=False).encode("utf-8")


def ekspor_laporan_excel(df_rekomendasi: pd.DataFrame, df_evaluasi: pd.DataFrame = None) -> bytes:
    """Mengekspor hasil prediksi & rekomendasi restock ke file Excel multi-sheet."""
    output = BytesIO()
    with pd.ExcelWriter(output, engine="openpyxl") as writer:
        df_rekomendasi.to_excel(writer, sheet_name="Rekomendasi_Restock", index=False)
        if df_evaluasi is not None and not df_evaluasi.empty:
            df_evaluasi.to_excel(writer, sheet_name="Evaluasi_Model", index=False)
    return output.getvalue()