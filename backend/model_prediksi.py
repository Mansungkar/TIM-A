import warnings
from typing import Dict, List, Tuple

import numpy as np
import pandas as pd
from statsmodels.tsa.statespace.sarimax import SARIMAX
from xgboost import XGBRegressor

from backend.olah_data import deteksi_pola_permintaan, siapkan_deret_waktu_sku

warnings.filterwarnings("ignore")

DAFTAR_MODEL = [
    "Otomatis (Rekomendasi Sistem)",
    "Moving Average (Baseline)",
    "Seasonal Naive (Baseline)",
    "SARIMA (Musiman Statistik)",
    "XGBoost (Fitur Lag ML)",
    "Croston (Produk Jarang Laku)",
]


# =====================================================================
# 1. KUMPULAN ALGORITMA PREDIKSI (BASELINE, SARIMA, XGBOOST, CROSTON)
# =====================================================================

def _prediksi_moving_average(y: np.ndarray, horizon: int, window: int = 7) -> Tuple[np.ndarray, float]:
    """Baseline 1: Rata-rata bergerak dari N hari terakhir."""
    w = min(window, len(y))
    rata = float(np.mean(y[-w:])) if w > 0 else 0.0
    std = float(np.std(y[-w:])) if w > 1 else max(rata * 0.2, 1.0)
    pred = np.full(horizon, max(rata, 0.0))
    return pred, std


def _prediksi_seasonal_naive(y: np.ndarray, horizon: int, season_len: int = 7) -> Tuple[np.ndarray, float]:
    """Baseline 2: Mengulang pola siklus mingguan (7 hari) terakhir."""
    if len(y) < season_len:
        return _prediksi_moving_average(y, horizon)
    pola_mingguan = y[-season_len:]
    pred = np.resize(pola_mingguan, horizon).astype(float)
    std = float(np.std(y[-min(28, len(y)):])) if len(y) > 1 else 1.0
    return np.maximum(pred, 0.0), std


def _prediksi_sarima(y: np.ndarray, horizon: int) -> Tuple[np.ndarray, float]:
    """Pembanding 1: SARIMA dengan musiman mingguan (s=7)."""
    if len(y) < 21:
        return _prediksi_moving_average(y, horizon)
    try:
        model = SARIMAX(
            y,
            order=(1, 1, 1),
            seasonal_order=(1, 0, 1, 7),
            enforce_stationarity=False,
            enforce_invertibility=False,
        )
        hasil = model.fit(disp=False)
        forecast_res = hasil.get_forecast(steps=horizon)
        pred = np.maximum(np.asarray(forecast_res.predicted_mean, dtype=float), 0.0)
        resid_std = float(np.std(hasil.resid)) if len(hasil.resid) > 1 else 1.0
        return pred, resid_std
    except Exception:
        return _prediksi_moving_average(y, horizon)


def _buat_fitur_lag(df: pd.DataFrame) -> pd.DataFrame:
    """Membentuk fitur deret waktu (lag & rolling window) tanpa kebocoran data masa depan."""
    data = df.copy()
    data["dayofweek"] = data["tanggal"].dt.dayofweek
    data["day"] = data["tanggal"].dt.day
    data["is_weekend"] = (data["dayofweek"] >= 5).astype(int)

    for lag in [1, 2, 3, 7, 14]:
        data[f"lag_{lag}"] = data["terjual"].shift(lag)

    data["roll_mean_7"] = data["terjual"].shift(1).rolling(7, min_periods=1).mean()
    data["roll_std_7"] = data["terjual"].shift(1).rolling(7, min_periods=1).std().fillna(0.0)
    data["roll_mean_14"] = data["terjual"].shift(1).rolling(14, min_periods=1).mean()
    return data


def _prediksi_xgboost(df_sku: pd.DataFrame, horizon: int) -> Tuple[np.ndarray, float, Dict[str, float]]:
    """Pembanding 2: XGBoost Regressor berbasis fitur lag & kalender + skor feature importance."""
    y = df_sku["terjual"].to_numpy(dtype=float)
    if len(df_sku) < 25:
        pred, std = _prediksi_moving_average(y, horizon)
        return pred, std, {"lag_1": 0.5, "roll_mean_7": 0.5}

    df_fitur = _buat_fitur_lag(df_sku).dropna().reset_index(drop=True)
    if len(df_fitur) < 10:
        pred, std = _prediksi_moving_average(y, horizon)
        return pred, std, {"lag_1": 0.5, "roll_mean_7": 0.5}

    fitur_cols = [c for c in df_fitur.columns if c not in ("tanggal", "terjual")]
    X_train = df_fitur[fitur_cols]
    y_train = df_fitur["terjual"].to_numpy(dtype=float)

    model = XGBRegressor(
        n_estimators=120,
        max_depth=4,
        learning_rate=0.07,
        subsample=0.85,
        colsample_bytree=0.85,
        random_state=42,
    )
    model.fit(X_train, y_train)

    # Hitung residual standar untuk pita Confidence Interval
    train_pred = model.predict(X_train)
    resid_std = float(np.std(y_train - train_pred)) if len(y_train) > 1 else 1.0

    # Ambil feature importance untuk explainability
    importances = dict(zip(fitur_cols, [float(v) for v in model.feature_importances_]))
    importances = dict(sorted(importances.items(), key=lambda x: x[1], reverse=True))

    # Prediksi rekursif (step-by-step) ke depan selama `horizon` hari
    histori_df = df_sku[["tanggal", "terjual"]].copy()
    hasil_pred = []
    tanggal_terakhir = histori_df["tanggal"].max()

    for step in range(1, horizon + 1):
        tgl_baru = tanggal_terakhir + pd.Timedelta(days=step)
        baris_baru = pd.DataFrame({"tanggal": [tgl_baru], "terjual": [np.nan]})
        gabung = pd.concat([histori_df, baris_baru], ignore_index=True)
        gabung_fitur = _buat_fitur_lag(gabung)
        X_next = gabung_fitur.iloc[[-1]][fitur_cols]
        y_hat = max(float(model.predict(X_next)[0]), 0.0)
        hasil_pred.append(y_hat)
        histori_df.loc[len(histori_df)] = {"tanggal": tgl_baru, "terjual": y_hat}

    return np.array(hasil_pred, dtype=float), resid_std, importances


def _prediksi_croston(y: np.ndarray, horizon: int, alpha: float = 0.2) -> Tuple[np.ndarray, float]:
    """Khusus produk permintaan jarang (intermittent): memisahkan ukuran transaksi & jarak antar transaksi."""
    non_zero = np.where(y > 0)[0]
    if len(non_zero) == 0:
        return np.zeros(horizon, dtype=float), 0.0
    if len(non_zero) == 1:
        rate = float(y[non_zero[0]]) / max(len(y), 1)
        return np.full(horizon, rate, dtype=float), float(np.std(y))

    z = float(y[non_zero[0]])  # Estimasi ukuran permintaan saat terjadi penjualan
    p = float(non_zero[0] + 1)  # Estimasi interval antar penjualan
    prev_idx = non_zero[0]

    for idx in non_zero[1:]:
        demand = float(y[idx])
        interval = float(idx - prev_idx)
        z = alpha * demand + (1.0 - alpha) * z
        p = alpha * interval + (1.0 - alpha) * p
        prev_idx = idx

    forecast_rate = max(z / max(p, 1.0), 0.0)
    std = float(np.std(y)) if len(y) > 1 else forecast_rate
    return np.full(horizon, forecast_rate, dtype=float), std


# =====================================================================
# 2. FUNGSI UTAMA PERAMALAN PER PRODUK + CONFIDENCE INTERVAL 95%
# =====================================================================

def jalankan_prediksi_sku(
    df_sales: pd.DataFrame,
    sku: str,
    horizon_hari: int = 14,
    pilihan_model: str = "Otomatis (Rekomendasi Sistem)",
) -> Dict:
    """
    Menjalankan prediksi penjualan 7–28 hari ke depan untuk 1 SKU lengkap dengan
    batas bawah & batas atas Confidence Interval (95%).
    """
    df_sku = siapkan_deret_waktu_sku(df_sales, sku)
    if df_sku.empty:
        return {"sukses": False, "pesan": f"Data untuk SKU {sku} tidak ditemukan."}

    y = df_sku["terjual"].to_numpy(dtype=float)
    info_pola = deteksi_pola_permintaan(df_sku["terjual"])

    # Pemilihan model otomatis berdasarkan karakteristik deret waktu
    if pilihan_model == "Otomatis (Rekomendasi Sistem)":
        if info_pola["is_intermittent"]:
            model_dipakai = "Croston (Produk Jarang Laku)"
        elif len(y) >= 35:
            model_dipakai = "XGBoost (Fitur Lag ML)"
        elif len(y) >= 21:
            model_dipakai = "SARIMA (Musiman Statistik)"
        else:
            model_dipakai = "Moving Average (Baseline)"
    else:
        model_dipakai = pilihan_model

    importances = {}
    if model_dipakai == "Moving Average (Baseline)":
        pred, std = _prediksi_moving_average(y, horizon_hari)
    elif model_dipakai == "Seasonal Naive (Baseline)":
        pred, std = _prediksi_seasonal_naive(y, horizon_hari)
    elif model_dipakai == "SARIMA (Musiman Statistik)":
        pred, std = _prediksi_sarima(y, horizon_hari)
    elif model_dipakai == "XGBoost (Fitur Lag ML)":
        pred, std, importances = _prediksi_xgboost(df_sku, horizon_hari)
    elif model_dipakai == "Croston (Produk Jarang Laku)":
        pred, std = _prediksi_croston(y, horizon_hari)
    else:
        pred, std = _prediksi_moving_average(y, horizon_hari)

    # Bangun tanggal masa depan & pita tingkat kepercayaan 95% (z = 1.96 * std * sqrt(step))
    tgl_akhir = df_sku["tanggal"].max()
    tgl_prediksi = pd.date_range(start=tgl_akhir + pd.Timedelta(days=1), periods=horizon_hari, freq="D")

    langkah = np.sqrt(np.arange(1, horizon_hari + 1))
    margin_error = 1.96 * max(std, 0.5) * (langkah / np.sqrt(7))
    batas_bawah = np.maximum(pred - margin_error, 0.0)
    batas_atas = pred + margin_error

    df_forecast = pd.DataFrame({
        "tanggal": tgl_prediksi,
        "prediksi": np.round(pred, 2),
        "batas_bawah": np.round(batas_bawah, 2),
        "batas_atas": np.round(batas_atas, 2),
    })

    return {
        "sukses": True,
        "sku": sku,
        "model_dipakai": model_dipakai,
        "info_pola": info_pola,
        "histori": df_sku,
        "forecast": df_forecast,
        "total_prediksi": float(np.sum(pred)),
        "rata_harian": float(np.mean(pred)),
        "std_harian": float(std),
        "feature_importance": importances,
    }


# =====================================================================
# 3. KALKULATOR REKOMENDASI RESTOCK SELURUH PRODUK
# =====================================================================

def hitung_rekomendasi_restock_semua(
    df_sales: pd.DataFrame,
    df_stock: pd.DataFrame,
    horizon_hari: int = 14,
    lead_time_days: int = 3,
    safety_factor: float = 1.5,
    pilihan_model: str = "Otomatis (Rekomendasi Sistem)",
) -> pd.DataFrame:
    """
    Menghitung rekomendasi kulakan seluruh SKU dengan rumus baku:
    Rekomendasi Restock = Prediksi Permintaan + Stok Pengaman (Safety Stock) - Stok Saat Ini
    """
    hasil_rows: List[Dict] = []

    for _, row in df_stock.iterrows():
        sku = str(row["sku"])
        nama_produk = str(row["nama_produk"])
        stok_saat_ini = float(row["stok_saat_ini"])
        harga_beli = float(row.get("harga_beli", 0.0))

        res = jalankan_prediksi_sku(df_sales, sku, horizon_hari=horizon_hari, pilihan_model=pilihan_model)
        if not res["sukses"]:
            continue

        total_prediksi = res["total_prediksi"]
        rata_harian = res["rata_harian"]
        std_harian = res["std_harian"]

        # Safety Stock berbasis standar deviasi permintaan & waktu tunggu supplier (lead time)
        safety_stock = safety_factor * std_harian * np.sqrt(max(lead_time_days, 1))
        kebutuhan_total = total_prediksi + safety_stock
        rekomendasi_beli = max(np.ceil(kebutuhan_total - stok_saat_ini), 0.0)

        estimasi_hari_habis = round(stok_saat_ini / rata_harian, 1) if rata_harian > 0 else 999.0

        if stok_saat_ini <= safety_stock or estimasi_hari_habis <= lead_time_days:
            status = "KRITIS (Segera Order)"
        elif rekomendasi_beli > 0:
            status = "PERLU RESTOCK"
        else:
            status = "AMAN"

        hasil_rows.append({
            "SKU": sku,
            "Nama Produk": nama_produk,
            "Pola Permintaan": res["info_pola"]["pola"],
            "Model": res["model_dipakai"].split(" (")[0],
            "Stok Saat Ini": round(stok_saat_ini, 1),
            f"Prediksi ({horizon_hari} Hr)": round(total_prediksi, 1),
            "Stok Pengaman": round(safety_stock, 1),
            "Rekomendasi Restock": int(rekomendasi_beli),
            "Est. Habis (Hari)": estimasi_hari_habis,
            "Harga Beli": harga_beli,
            "Estimasi Biaya (Rp)": round(rekomendasi_beli * harga_beli, 0),
            "Status": status,
        })

    df_hasil = pd.DataFrame(hasil_rows)
    if not df_hasil.empty:
        urutan_status = {"KRITIS (Segera Order)": 0, "PERLU RESTOCK": 1, "AMAN": 2}
        df_hasil["_urut"] = df_hasil["Status"].map(urutan_status).fillna(3)
        df_hasil = df_hasil.sort_values(["_urut", "Rekomendasi Restock"], ascending=[True, False]).drop(columns=["_urut"])
    return df_hasil.reset_index(drop=True)