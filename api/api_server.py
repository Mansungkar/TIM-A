from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from backend.ai_ollama import cek_status_ollama, susun_konteks_toko, tanya_ai_lokal
from backend.database import (
    authenticate_user,
    init_db,
    load_current_stock,
    load_sales_data,
)
from backend.evaluasi_model import evaluasi_perbandingan_model
from backend.model_prediksi import (
    hitung_rekomendasi_restock_semua,
    jalankan_prediksi_sku,
)

app = FastAPI(
    title="StokPintar UMKM REST API",
    description="API Multi-Tenant untuk Peramalan Permintaan, Rekomendasi Restock, dan Konsultasi AI Lokal (Ollama).",
    version="1.0.0",
)


@app.on_event("startup")
def startup_event():
    init_db()


# =====================================================================
# SKEMA REQUEST (PYDANTIC)
# =====================================================================

class LoginRequest(BaseModel):
    username: str
    password: str


class PrediksiRequest(BaseModel):
    store_id: int
    sku: str
    horizon_hari: int = Field(default=14, ge=1, le=60)
    pilihan_model: str = "Otomatis (Rekomendasi Sistem)"


class RestockRequest(BaseModel):
    store_id: int
    horizon_hari: int = Field(default=14, ge=1, le=60)
    lead_time_days: int = Field(default=3, ge=1, le=30)
    safety_factor: float = Field(default=1.5, ge=0.5, le=4.0)


class TanyaAIRequest(BaseModel):
    store_id: int
    store_name: str
    pertanyaan: str
    mode_model: str = "Qwen (Analisis Angka & Audit Stok)"
    ai_data_sharing: int = 1


# =====================================================================
# ENDPOINTS REST API
# =====================================================================

@app.get("/")
def health_check():
    """Memeriksa status layanan API dan koneksi server Ollama lokal."""
    ollama_aktif, daftar_model = cek_status_ollama()
    return {
        "status": "online",
        "layanan": "StokPintar UMKM API",
        "ollama_aktif": ollama_aktif,
        "model_ollama_tersedia": daftar_model,
    }


@app.post("/api/login")
def api_login(payload: LoginRequest):
    """Autentikasi pengguna dan mengembalikan profil beserta store_id terisolasi."""
    profil = authenticate_user(payload.username, payload.password)
    if not profil:
        raise HTTPException(status_code=401, detail="Username/kata sandi salah atau akun nonaktif.")
    profil.pop("password_hash", None)
    profil.pop("salt", None)
    return {"sukses": True, "user": profil}


@app.get("/api/toko/{store_id}/stok")
def api_get_stok(store_id: int):
    """Mengambil daftar stok fisik terkini khusus milik store_id tertentu."""
    df_stock = load_current_stock(store_id)
    return {
        "store_id": store_id,
        "total_sku": len(df_stock),
        "data": df_stock.to_dict(orient="records"),
    }


@app.post("/api/prediksi")
def api_prediksi_sku(payload: PrediksiRequest):
    """Menjalankan peramalan deret waktu dan evaluasi akurasi model untuk 1 SKU."""
    df_sales = load_sales_data(payload.store_id)
    if df_sales.empty:
        raise HTTPException(status_code=404, detail="Data transaksi untuk toko ini belum tersedia.")

    hasil = jalankan_prediksi_sku(
        df_sales=df_sales,
        sku=payload.sku.strip().upper(),
        horizon_hari=payload.horizon_hari,
        pilihan_model=payload.pilihan_model,
    )
    if not hasil["sukses"]:
        raise HTTPException(status_code=404, detail=hasil["pesan"])

    df_eval, _ = evaluasi_perbandingan_model(df_sales, payload.sku.strip().upper())

    df_fc = hasil["forecast"].copy()
    df_fc["tanggal"] = df_fc["tanggal"].dt.strftime("%Y-%m-%d")

    return {
        "sukses": True,
        "store_id": payload.store_id,
        "sku": hasil["sku"],
        "model_dipakai": hasil["model_dipakai"],
        "info_pola": hasil["info_pola"],
        "total_prediksi": round(hasil["total_prediksi"], 2),
        "rata_harian": round(hasil["rata_harian"], 2),
        "forecast": df_fc.to_dict(orient="records"),
        "evaluasi_model": df_eval.to_dict(orient="records") if not df_eval.empty else [],
    }


@app.post("/api/restock")
def api_rekomendasi_restock(payload: RestockRequest):
    """Menghitung rekomendasi kulakan seluruh SKU pada satu toko."""
    df_sales = load_sales_data(payload.store_id)
    df_stock = load_current_stock(payload.store_id)
    if df_sales.empty or df_stock.empty:
        raise HTTPException(status_code=404, detail="Data transaksi atau stok belum lengkap.")

    df_rekom = hitung_rekomendasi_restock_semua(
        df_sales=df_sales,
        df_stock=df_stock,
        horizon_hari=payload.horizon_hari,
        lead_time_days=payload.lead_time_days,
        safety_factor=payload.safety_factor,
    )
    return {
        "sukses": True,
        "store_id": payload.store_id,
        "total_sku": len(df_rekom),
        "rekomendasi": df_rekom.to_dict(orient="records"),
    }


@app.post("/api/ai/tanya")
def api_tanya_ai(payload: TanyaAIRequest):
    """Mengajukan pertanyaan inventaris ke AI lokal Ollama (Qwen / Llama)."""
    df_sales = load_sales_data(payload.store_id)
    df_stock = load_current_stock(payload.store_id)

    df_rekom = None
    if not df_sales.empty and not df_stock.empty:
        df_rekom = hitung_rekomendasi_restock_semua(df_sales, df_stock)

    konteks = susun_konteks_toko(payload.store_name, df_rekom)
    jawaban = tanya_ai_lokal(
        pertanyaan=payload.pertanyaan,
        konteks_toko=konteks,
        mode_model=payload.mode_model,
        ai_data_sharing=payload.ai_data_sharing,
    )
    return {
        "sukses": True,
        "store_id": payload.store_id,
        "model": payload.mode_model,
        "jawaban": jawaban,
    }