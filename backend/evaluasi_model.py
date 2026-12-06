from typing import Dict, List, Tuple

import numpy as np
import pandas as pd

from backend.model_prediksi import (
    _prediksi_croston,
    _prediksi_moving_average,
    _prediksi_sarima,
    _prediksi_seasonal_naive,
    _prediksi_xgboost,
)
from backend.olah_data import siapkan_deret_waktu_sku


# =====================================================================
# 1. METRIK AKURASI DERET WAKTU (WAPE, MAPE, RMSE)
# =====================================================================

def hitung_metrik_akurasi(y_true: np.ndarray, y_pred: np.ndarray) -> Dict[str, float]:
    """
    Menghitung metrik evaluasi prediksi:
    - WAPE (Weighted Absolute Percentage Error): paling stabil untuk data ritel UMKM yang kadang bernilai 0
    - MAPE (Mean Absolute Percentage Error): dihitung hanya pada hari dengan penjualan > 0
    - RMSE (Root Mean Squared Error): menghukum kesalahan prediksi besar
    """
    y_t = np.asarray(y_true, dtype=float)
    y_p = np.asarray(y_pred, dtype=float)

    abs_err = np.abs(y_t - y_p)
    total_aktual = float(np.sum(np.abs(y_t)))
    wape = (float(np.sum(abs_err)) / total_aktual * 100.0) if total_aktual > 0 else 0.0

    mask_non_zero = y_t > 0
    if np.any(mask_non_zero):
        mape = float(np.mean(abs_err[mask_non_zero] / y_t[mask_non_zero]) * 100.0)
    else:
        mape = 0.0

    rmse = float(np.sqrt(np.mean((y_t - y_p) ** 2)))

    return {
        "WAPE (%)": round(wape, 2),
        "MAPE (%)": round(mape, 2),
        "RMSE": round(rmse, 2),
    }


# =====================================================================
# 2. VALIDASI BERBASIS WAKTU (TIME-BASED SPLIT - DILARANG ACAK)
# =====================================================================

def evaluasi_perbandingan_model(
    df_sales: pd.DataFrame,
    sku: str,
    rasio_uji: float = 0.2,
) -> Tuple[pd.DataFrame, Dict[str, float]]:
    """
    Membagi data secara berurutan berdasarkan waktu (80% awal = Train, 20% akhir = Test)
    tanpa pengacakan, lalu membandingkan performa 5 algoritma pada periode uji yang sama.
    """
    df_sku = siapkan_deret_waktu_sku(df_sales, sku)
    if len(df_sku) < 14:
        return pd.DataFrame(), {}

    # Time-based split ketat (kronologis)
    n_test = max(int(len(df_sku) * rasio_uji), 7)
    n_test = min(n_test, len(df_sku) - 7)
    df_train = df_sku.iloc[:-n_test].reset_index(drop=True)
    df_test = df_sku.iloc[-n_test:].reset_index(drop=True)

    y_train = df_train["terjual"].to_numpy(dtype=float)
    y_test = df_test["terjual"].to_numpy(dtype=float)
    horizon = len(y_test)

    kandidat_model = {}

    # 1. Baseline: Moving Average
    pred_ma, _ = _prediksi_moving_average(y_train, horizon)
    kandidat_model["Moving Average (Baseline)"] = pred_ma

    # 2. Baseline: Seasonal Naive
    pred_naive, _ = _prediksi_seasonal_naive(y_train, horizon)
    kandidat_model["Seasonal Naive (Baseline)"] = pred_naive

    # 3. Pembanding: SARIMA
    pred_sarima, _ = _prediksi_sarima(y_train, horizon)
    kandidat_model["SARIMA (Musiman)"] = pred_sarima

    # 4. Pembanding: XGBoost (Fitur Lag)
    pred_xgb, _, feature_imp = _prediksi_xgboost(df_train, horizon)
    kandidat_model["XGBoost (Fitur Lag)"] = pred_xgb

    # 5. Khusus Intermittent: Croston
    pred_croston, _ = _prediksi_croston(y_train, horizon)
    kandidat_model["Croston (Intermittent)"] = pred_croston

    baris_evaluasi: List[Dict] = []
    for nama_model, y_pred in kandidat_model.items():
        skor = hitung_metrik_akurasi(y_test, y_pred)
        baris_evaluasi.append({
            "Model": nama_model,
            "Hari Uji": horizon,
            "WAPE (%)": skor["WAPE (%)"],
            "MAPE (%)": skor["MAPE (%)"],
            "RMSE": skor["RMSE"],
        })

    df_hasil = pd.DataFrame(baris_evaluasi).sort_values("WAPE (%)").reset_index(drop=True)
    df_hasil.insert(0, "Peringkat", range(1, len(df_hasil) + 1))
    return df_hasil, feature_imp


# =====================================================================
# 3. SIMULASI METRIK BISNIS: SEBELUM VS SESUDAH (STOCKOUT & OVERSTOCK)
# =====================================================================

def simulasi_dampak_bisnis(
    df_sales: pd.DataFrame,
    df_stock: pd.DataFrame,
    lead_time_days: int = 3,
    safety_factor: float = 1.5,
) -> Dict:
    """
    Membandingkan kinerja persediaan pada periode uji (30 hari terakhir):
    - Sebelum (Aturan Konvensional): restock statis hanya berdasarkan rata-rata masa lalu tanpa safety stock dinamis
    - Sesudah (Sistem Prediksi StokPintar): restock berbasis prediksi + safety stock dinamis
    Menghitung jumlah kejadian Stok Kosong (Stockout) & nilai rupiah Stok Berlebih (Overstock).
    """
    total_stockout_sebelum = 0
    total_stockout_sesudah = 0
    nilai_overstock_sebelum = 0.0
    nilai_overstock_sesudah = 0.0
    produk_dianalisis = 0

    for _, row in df_stock.iterrows():
        sku = str(row["sku"])
        harga_beli = float(row.get("harga_beli", 0.0))
        df_sku = siapkan_deret_waktu_sku(df_sales, sku)
        if len(df_sku) < 35:
            continue

        produk_dianalisis += 1
        train_y = df_sku["terjual"].iloc[:-28].to_numpy(dtype=float)
        test_y = df_sku["terjual"].iloc[-28:].to_numpy(dtype=float)

        # Skenario SEBELUM: Pemilik toko menyetok flat 7 hari rata-rata lama sekali per minggu
        rata_lama = float(np.mean(train_y[-14:])) if len(train_y) >= 14 else float(np.mean(train_y))
        stok_lama = rata_lama * 7.0

        # Skenario SESUDAH: Sistem menghitung prediksi 7 hari + safety stock dinamis
        pred_7, std_7 = _prediksi_moving_average(train_y, 7)
        safety_stock = safety_factor * std_7 * np.sqrt(max(lead_time_days, 1))
        stok_baru = float(np.sum(pred_7)) + safety_stock

        for hari_ke, permintaan_aktual in enumerate(test_y):
            # Siklus restock mingguan tiap kelipatan 7 hari
            if hari_ke > 0 and hari_ke % 7 == 0:
                stok_lama += rata_lama * 7.0
                target_baru = float(np.sum(pred_7)) + safety_stock
                if stok_baru < target_baru:
                    stok_baru = target_baru

            # Cek kejadian Stockout (permintaan melebihi stok tersedia)
            if permintaan_aktual > stok_lama:
                total_stockout_sebelum += 1
                stok_lama = 0.0
            else:
                stok_lama -= permintaan_aktual

            if permintaan_aktual > stok_baru:
                total_stockout_sesudah += 1
                stok_baru = 0.0
            else:
                stok_baru -= permintaan_aktual

        # Hitung nilai sisa stok berlebih di akhir periode 28 hari
        sisa_wajar = rata_lama * 3.0
        kelebihan_lama = max(stok_lama - sisa_wajar, 0.0)
        kelebihan_baru = max(stok_baru - sisa_wajar, 0.0)

        nilai_overstock_sebelum += kelebihan_lama * harga_beli
        nilai_overstock_sesudah += kelebihan_baru * harga_beli

    return {
        "produk_dianalisis": produk_dianalisis,
        "stockout_sebelum": total_stockout_sebelum,
        "stockout_sesudah": total_stockout_sesudah,
        "overstock_rp_sebelum": round(nilai_overstock_sebelum, 0),
        "overstock_rp_sesudah": round(nilai_overstock_sesudah, 0),
    }