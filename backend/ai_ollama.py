from typing import Dict, List, Tuple

import pandas as pd
import requests

OLLAMA_BASE_URL = "http://localhost:11434"
MODEL_QWEN = "qwen2.5:0.5b"
MODEL_LLAMA = "llama3.1:8b"


def cek_status_ollama() -> Tuple[bool, List[str]]:
    """
    Memeriksa apakah layanan Ollama lokal aktif di localhost:11434
    dan mengambil daftar model yang sudah terpasang di komputer/server.
    """
    try:
        resp = requests.get(f"{OLLAMA_BASE_URL}/api/tags", timeout=3)
        if resp.status_code == 200:
            data = resp.json()
            daftar_model = [m.get("name", "") for m in data.get("models", [])]
            return True, daftar_model
        return False, []
    except Exception:
        return False, []


def _pilih_model_tersedia(target_prefix: str, daftar_model: List[str], fallback: str) -> str:
    """Mencocokkan nama model Ollama yang terpasang (misal qwen2.5:0.5b atau llama3.1:8b)."""
    for nama in daftar_model:
        if target_prefix.lower() in nama.lower():
            return nama
    return daftar_model[0] if daftar_model else fallback


def susun_konteks_toko(
    store_name: str,
    df_rekomendasi: pd.DataFrame,
    df_evaluasi: pd.DataFrame = None,
    dampak_bisnis: Dict = None,
) -> str:
    """
    Merangkum kondisi inventaris khusus milik 1 toko (tenant isolation) menjadi teks ringkas
    yang aman dikirim ke LLM lokal tanpa mengekspos data mentah pribadi pelanggan.
    """
    if df_rekomendasi is None or df_rekomendasi.empty:
        return f"Toko: {store_name}. Belum ada data transaksi atau stok yang diunggah."

    kritis = df_rekomendasi[df_rekomendasi["Status"] == "KRITIS (Segera Order)"]
    perlu_restock = df_rekomendasi[df_rekomendasi["Status"] == "PERLU RESTOCK"]
    total_biaya = float(df_rekomendasi["Estimasi Biaya (Rp)"].sum())

    baris_kritis = []
    for _, r in kritis.head(8).iterrows():
        baris_kritis.append(
            f"- {r['Nama Produk']} (SKU: {r['SKU']}): Stok {r['Stok Saat Ini']}, "
            f"Rekomendasi Beli {r['Rekomendasi Restock']} unit, Est. Habis {r['Est. Habis (Hari)']} hari"
        )

    baris_restock = []
    for _, r in perlu_restock.head(6).iterrows():
        baris_restock.append(
            f"- {r['Nama Produk']}: Stok {r['Stok Saat Ini']}, Beli {r['Rekomendasi Restock']} unit"
        )

    teks = [
        f"PROFIL TOKO: {store_name}",
        f"Total SKU Dipantau: {len(df_rekomendasi)} produk",
        f"Jumlah Barang Kritis: {len(kritis)} SKU | Perlu Restock: {len(perlu_restock)} SKU",
        f"Total Estimasi Anggaran Kulakan: Rp {total_biaya:,.0f}",
        "\nDAFTAR BARANG KRITIS (PRIORITAS UTAMA):",
        "\n".join(baris_kritis) if baris_kritis else "- Tidak ada barang kritis.",
        "\nDAFTAR BARANG PERLU RESTOCK:",
        "\n".join(baris_restock) if baris_restock else "- Tidak ada tambahan restock mendesak.",
    ]

    if df_evaluasi is not None and not df_evaluasi.empty:
        terbaik = df_evaluasi.iloc[0]
        teks.append(
            f"\nPERFORMA MODEL PREDIKSI TERBAIK: {terbaik['Model']} "
            f"(WAPE: {terbaik['WAPE (%)']}%, RMSE: {terbaik['RMSE']})"
        )

    if dampak_bisnis and dampak_bisnis.get("produk_dianalisis", 0) > 0:
        teks.append(
            f"\nSIMULASI DAMPAK BISNIS (28 HARI): Kejadian stok kosong turun dari "
            f"{dampak_bisnis['stockout_sebelum']} kali menjadi {dampak_bisnis['stockout_sesudah']} kali; "
            f"nilai overstock berubah dari Rp {dampak_bisnis['overstock_rp_sebelum']:,.0f} "
            f"menjadi Rp {dampak_bisnis['overstock_rp_sesudah']:,.0f}."
        )

    return "\n".join(teks)


def tanya_ai_lokal(
    pertanyaan: str,
    konteks_toko: str,
    mode_model: str = "Qwen (Analisis Angka & Audit Stok)",
    ai_data_sharing: int = 1,
    riwayat_chat: List[Dict] = None,
) -> str:
    """
    Mengirim prompt ke Ollama lokal (Qwen atau Llama) dengan menjaga privasi tenant:
    - Jika Owner mematikan izin akses data (ai_data_sharing == 0), AI hanya menjawab
      pertanyaan umum manajemen toko tanpa menyertakan angka inventaris toko.
    """
    aktif, daftar_model = cek_status_ollama()
    if not aktif:
        return (
            "⚠️ **Server Ollama Lokal Belum Aktif.**\n\n"
            "Pastikan aplikasi **Ollama** sudah berjalan di komputer/server Anda "
            "(`ollama serve`) dan model sudah terpasang (`qwen2.5:0.5b` atau `llama3.1:8b`)."
        )

    if "Qwen" in mode_model:
        model_dipakai = _pilih_model_tersedia("qwen", daftar_model, MODEL_QWEN)
        peran_sistem = (
            "Anda adalah Qwen, analis data rantai pasok dan inventaris UMKM yang presisi. "
            "Fokus membedah angka stok, risiko kehabisan barang (stockout), efisiensi modal kulakan, "
            "dan akurasi prediksi dalam bahasa Indonesia yang ringkas, terstruktur, dan berbasis data."
        )
    else:
        model_dipakai = _pilih_model_tersedia("llama", daftar_model, MODEL_LLAMA)
        peran_sistem = (
            "Anda adalah Llama, asisten konsultan bisnis UMKM dan penyusun pesan supplier yang ramah, "
            "praktis, dan solutif. Bantu pemilik toko mengambil keputusan operasional sehari-hari "
            "dan menyusun draf komunikasi ke supplier dalam bahasa Indonesia yang profesional."
        )

    if ai_data_sharing == 1:
        instruksi_konteks = (
            f"{peran_sistem}\n\n"
            "Gunakan HANYA data ringkasan toko berikut sebagai acuan (jangan mengarang angka di luar data):\n"
            f"=== DATA INVENTARIS TOKO ===\n{konteks_toko}\n============================"
        )
    else:
        instruksi_konteks = (
            f"{peran_sistem}\n\n"
            "CATATAN PRIVASI: Pemilik toko menonaktifkan berbagi data inventaris ke AI. "
            "Jawab pertanyaan secara konseptual dan umum tanpa meminta atau menyebutkan angka stok toko."
        )

    messages = [{"role": "system", "content": instruksi_konteks}]
    if riwayat_chat:
        for msg in riwayat_chat[-6:]:
            messages.append({"role": msg["role"], "content": msg["content"]})
    messages.append({"role": "user", "content": pertanyaan})

    try:
        resp = requests.post(
            f"{OLLAMA_BASE_URL}/api/chat",
            json={
                "model": model_dipakai,
                "messages": messages,
                "stream": False,
                "options": {"temperature": 0.3},
            },
            timeout=90,
        )
        if resp.status_code == 200:
            return resp.json().get("message", {}).get("content", "Tidak ada respons dari model.")
        return f"Gagal memanggil Ollama (Status {resp.status_code}): {resp.text}"
    except Exception as exc:
        return f"Terjadi kendala koneksi ke Ollama lokal: {exc}"


def buat_draf_order_wa_ai(
    store_name: str,
    df_order: pd.DataFrame,
    ai_data_sharing: int = 1,
) -> str:
    """
    Meminta model Llama lokal menyusun pesan order WhatsApp yang sopan dan rapi
    berdasarkan daftar barang yang perlu dikulak.
    """
    if df_order.empty:
        return "Semua stok masih aman, belum ada barang yang perlu dipesan ke supplier."

    daftar_item = "\n".join(
        f"- {r['Nama Produk']} ({r['SKU']}): {int(r['Rekomendasi Restock'])} unit"
        for _, r in df_order.iterrows()
    )

    aktif, daftar_model = cek_status_ollama()
    if not aktif or ai_data_sharing == 0:
        return (
            f"Halo Bapak/Ibu Supplier,\n\n"
            f"Kami dari *{store_name}* ingin melakukan pemesanan restock barang berikut:\n\n"
            f"{daftar_item}\n\n"
            f"Mohon informasi ketersediaan stok serta total tagihannya. Terima kasih."
        )

    model_llama = _pilih_model_tersedia("llama", daftar_model, MODEL_LLAMA)
    prompt = (
        f"Buatkan draf pesan WhatsApp pemesanan barang ke supplier atas nama toko '{store_name}'. "
        f"Gunakan bahasa Indonesia yang sopan, singkat, dan siap kirim tanpa basa-basi pembuka/penutup dari AI.\n\n"
        f"Daftar pesanan:\n{daftar_item}"
    )

    try:
        resp = requests.post(
            f"{OLLAMA_BASE_URL}/api/chat",
            json={
                "model": model_llama,
                "messages": [{"role": "user", "content": prompt}],
                "stream": False,
                "options": {"temperature": 0.4},
            },
            timeout=60,
        )
        if resp.status_code == 200:
            return resp.json().get("message", {}).get("content", "").strip()
    except Exception:
        pass

    return (
        f"Halo Bapak/Ibu Supplier,\n\n"
        f"Kami dari *{store_name}* ingin melakukan pemesanan restock barang berikut:\n\n"
        f"{daftar_item}\n\n"
        f"Mohon konfirmasi ketersediaan dan estimasi pengirimannya. Terima kasih."
    )