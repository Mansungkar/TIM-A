import streamlit as st

from backend.ai_ollama import (
    cek_status_ollama,
    susun_konteks_toko,
    tanya_ai_lokal,
)
from backend.database import load_current_stock, load_sales_data
from backend.evaluasi_model import simulasi_dampak_bisnis
from backend.model_prediksi import hitung_rekomendasi_restock_semua
from backend.tampilan import tampilkan_banner


def render_ai_page(user: dict):
    """Menampilkan halaman Konsultasi Asisten AI Lokal (Ollama: Qwen & Llama) yang terisolasi per toko."""
    store_id = user["store_id"]
    store_name = user["store_name"]
    lead_time = int(user.get("lead_time_days", 3))
    safety_factor = float(user.get("safety_factor", 1.5))
    ai_sharing = int(user.get("ai_data_sharing", 1))

    tampilkan_banner(
        badge=f"AI LOKAL PRIVASI TINGGI • {store_name.upper()}",
        title="Asisten Analisis Inventaris (Ollama)",
        subtitle="Diskusikan strategi kulakan, audit barang kritis, dan efisiensi modal dengan model Qwen atau Llama yang berjalan 100% offline.",
    )

    # Cek status koneksi server Ollama lokal
    ollama_aktif, daftar_model = cek_status_ollama()

    col_status, col_model = st.columns([1.4, 2.2])
    with col_status:
        if ollama_aktif:
            st.success(f"🟢 **Ollama Aktif** ({len(daftar_model)} model terdeteksi)")
        else:
            st.error("🔴 **Ollama Offline** — Jalankan `ollama serve` di terminal.")

        if ai_sharing == 1:
            st.caption("🔓 **Izin Konteks Toko: Aktif** (AI membaca ringkasan stok toko ini saja).")
        else:
            st.warning("🔒 **Mode Privasi Ketat:** Owner mematikan berbagi data stok ke AI.")

    with col_model:
        mode_model = st.radio(
            "Pilih Mesin AI Lokal:",
            options=[
                "Qwen (Analisis Angka & Audit Stok)",
                "Llama (Strategi Bisnis & Negosiasi Supplier)",
            ],
            horizontal=False,
        )

    # Susun konteks terisolasi khusus milik toko yang sedang login
    df_sales = load_sales_data(store_id)
    df_stock = load_current_stock(store_id)

    df_rekom = None
    dampak = None
    if not df_sales.empty and not df_stock.empty:
        df_rekom = hitung_rekomendasi_restock_semua(
            df_sales=df_sales,
            df_stock=df_stock,
            horizon_hari=14,
            lead_time_days=lead_time,
            safety_factor=safety_factor,
        )
        dampak = simulasi_dampak_bisnis(
            df_sales=df_sales,
            df_stock=df_stock,
            lead_time_days=lead_time,
            safety_factor=safety_factor,
        )

    konteks_toko = susun_konteks_toko(
        store_name=store_name,
        df_rekomendasi=df_rekom,
        dampak_bisnis=dampak,
    )

    with st.expander("🔍 Lihat Ringkasan Konteks Data yang Dikirim ke AI Lokal"):
        if ai_sharing == 1:
            st.code(konteks_toko, language="text")
        else:
            st.info("Berbagi konteks data dinonaktifkan oleh Owner pada menu Pengaturan Tim & Privasi.")

    st.markdown("---")

    # Tombol pertanyaan cepat (Quick Prompts) agar mudah dipakai saat presentasi/demo
    st.caption("💡 **Pertanyaan Cepat (Klik untuk langsung bertanya):**")
    q1, q2, q3 = st.columns(3)
    prompt_cepat = None
    with q1:
        if st.button("🚨 Produk mana paling kritis?", use_container_width=True):
            prompt_cepat = "Bedah produk mana saja yang statusnya paling kritis dan berapa rincian modal kulakan prioritasnya?"
    with q2:
        if st.button("💰 Cara hemat anggaran restock?", use_container_width=True):
            prompt_cepat = "Berikan strategi mengatur prioritas belanja stok agar modal tidak menumpuk di barang lambat laku."
    with q3:
        if st.button("🤝 Draf negosiasi tempo supplier", use_container_width=True):
            prompt_cepat = "Buatkan contoh pesan negosiasi ke supplier agar mendapatkan kelonggaran tempo pembayaran atau diskon grosir."

    # Simpan riwayat chat terpisah per store_id di session_state
    chat_key = f"chat_history_store_{store_id}"
    if chat_key not in st.session_state:
        st.session_state[chat_key] = [
            {
                "role": "assistant",
                "content": (
                    f"Halo **{user['full_name']}**! Saya siap membantu menganalisis data inventaris "
                    f"**{store_name}**. Silakan pilih pertanyaan cepat di atas atau ketik pertanyaan Anda di bawah."
                ),
            }
        ]

    # Tampilkan riwayat percakapan
    for msg in st.session_state[chat_key]:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])

    # Input pesan pengguna
    user_input = st.chat_input("Tanyakan kondisi stok, prediksi penjualan, atau strategi kulakan...")
    pertanyaan_final = prompt_cepat or user_input

    if pertanyaan_final:
        st.session_state[chat_key].append({"role": "user", "content": pertanyaan_final})
        with st.chat_message("user"):
            st.markdown(pertanyaan_final)

        with st.chat_message("assistant"):
            with st.spinner(f"Sedang berpikir menggunakan {mode_model.split(' (')[0]} lokal..."):
                jawaban = tanya_ai_lokal(
                    pertanyaan=pertanyaan_final,
                    konteks_toko=konteks_toko,
                    mode_model=mode_model,
                    ai_data_sharing=ai_sharing,
                    riwayat_chat=st.session_state[chat_key][:-1],
                )
                st.markdown(jawaban)

        st.session_state[chat_key].append({"role": "assistant", "content": jawaban})

    if len(st.session_state[chat_key]) > 1:
        if st.button("🗑️ Bersihkan Riwayat Percakapan"):
            del st.session_state[chat_key]
            st.rerun()