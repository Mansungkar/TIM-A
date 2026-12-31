import streamlit as st

ICON_BOT_BLUE = (
    '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" '
    'stroke="#2563eb" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">'
    '<rect x="3" y="11" width="18" height="10" rx="2"/>'
    '<circle cx="12" cy="5" r="2"/>'
    '<path d="M12 7v4"/>'
    '<circle cx="9" cy="16" r="1" fill="#2563eb"/>'
    '<circle cx="15" cy="16" r="1" fill="#2563eb"/>'
    '</svg>'
)


def _cek_status_ollama() -> bool:
    try:
        from backend.ai_ollama import cek_koneksi_ollama
        return bool(cek_koneksi_ollama())
    except Exception:
        return False


def _kirim_ke_ollama(prompt: str, model_key: str, konteks_toko: str) -> str:
    try:
        from backend.ai_ollama import tanya_ollama
        return tanya_ollama(prompt=prompt, model=model_key, konteks=konteks_toko)
    except Exception:
        return (
            "Saat ini layanan **Ollama Offline**. Pastikan Anda sudah menjalankan "
            "`ollama serve` di terminal agar model lokal dapat memproses pertanyaan ini."
        )


def tampilkan_halaman_ai(
    nama_toko: str = "TakarRasa Demo",
    nama_user: str = "Akun Kasir",
    ringkasan_konteks: str = "",
) -> None:
    """Merender halaman Asisten Analisis Inventaris (Ollama)."""

    # 1. Hero Banner Biru
    st.markdown(
        f"""
        <div class="sp-hero-banner">
          <div class="sp-hero-pill">AI LOKAL PRIVASI TINGGI &bull; {nama_toko.upper()}</div>
          <h1 class="sp-hero-title">Asisten Analisis Inventaris (Ollama)</h1>
          <p class="sp-hero-sub">
            Diskusikan strategi kulakan, audit barang kritis, dan efisiensi modal dengan model
            Qwen atau Llama yang berjalan 100% offline.
          </p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    # 2. Kartu Status Ollama & Pilih Mesin AI Lokal
    ollama_online = _cek_status_ollama()
    with st.container(border=True):
        col_status, col_label, col_radio = st.columns([2.35, 1.0, 3.25], vertical_alignment="center")

        with col_status:
            if ollama_online:
                st.markdown(
                    """
                    <div class="sp-status-row">
                      <span class="sp-dot-online"></span>
                      <span class="sp-status-online-label">Ollama Online</span>
                      <span>&mdash; Siap melayani analisis lokal.</span>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )
            else:
                st.markdown(
                    """
                    <div class="sp-status-row">
                      <span class="sp-dot-offline"></span>
                      <span class="sp-status-offline-label">Ollama Offline</span>
                      <span>&mdash; Jalankan <span class="sp-inline-code">ollama serve</span> di terminal.</span>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

        with col_label:
            st.markdown(
                '<div class="sp-radio-title" style="text-align:right;padding-right:4px;">Pilih Mesin AI Lokal:</div>',
                unsafe_allow_html=True,
            )

        with col_radio:
            pilihan_model = st.radio(
                "Pilih Mesin AI Lokal",
                options=[
                    "Qwen (Analisis Angka & Audit Stok)",
                    "Llama (Strategi Bisnis & Negosiasi Supplier)",
                ],
                index=None,
                horizontal=True,
                label_visibility="collapsed",
                key="pilihan_model_ollama",
            )

    model_key = "llama3" if (pilihan_model and "Llama" in pilihan_model) else "qwen2.5"

    # 3. Kartu Izin Konteks Toko + Expander Ringkasan Data
    konteks_default = ringkasan_konteks or (
        f"Toko: {nama_toko}\n"
        f"Pengguna aktif: {nama_user}\n"
        "Cakupan data: Ringkasan stok gudang, item kritis, dan tren penjualan toko ini saja."
    )
    with st.container(border=True):
        st.markdown(
            """
            <div class="sp-context-line">
              <strong>Izin Konteks Toko:</strong> Aktif (AI membaca ringkasan stok toko ini saja).
            </div>
            """,
            unsafe_allow_html=True,
        )
        with st.expander("🔍 Lihat Ringkasan Konteks Data yang Dikirim ke AI Lokal", expanded=False):
            st.code(konteks_default, language="text")

    # 4. Inisialisasi Riwayat Chat
    if "riwayat_chat_ai" not in st.session_state:
        st.session_state["riwayat_chat_ai"] = [
            {
                "role": "assistant",
                "content": (
                    f"Halo {nama_user}! Saya siap membantu menganalisis data inventaris {nama_toko}. "
                    "Silakan pilih pertanyaan cepat di atas atau ketik pertanyaan Anda di bawah."
                ),
            }
        ]

    # 5. Kartu Percakapan & Input Chat
    with st.container(border=True):
        chat_html_parts = []
        for msg in st.session_state["riwayat_chat_ai"]:
            if msg["role"] == "assistant":
                chat_html_parts.append(
                    f"""
                    <div class="sp-chat-row">
                      <div class="sp-chat-avatar-ai">{ICON_BOT_BLUE}</div>
                      <div class="sp-chat-bubble-ai">{msg["content"]}</div>
                    </div>
                    """
                )
            else:
                chat_html_parts.append(
                    f"""
                    <div class="sp-chat-row user">
                      <div class="sp-chat-bubble-user">{msg["content"]}</div>
                    </div>
                    """
                )

        st.markdown("".join(chat_html_parts), unsafe_allow_html=True)

        st.markdown('<div class="sp-chat-input-wrap">', unsafe_allow_html=True)
        with st.form("form_chat_ai", clear_on_submit=True):
            col_inp, col_btn = st.columns([18, 1], vertical_alignment="center")
            with col_inp:
                prompt_user = st.text_input(
                    "Pesan",
                    placeholder="Tanyakan kondisi stok, prediksi penjualan, atau strategi kulakan...",
                    label_visibility="collapsed",
                    key="input_pesan_ai",
                )
            with col_btn:
                kirim = st.form_submit_button("➤")

            if kirim and prompt_user.strip():
                pesan = prompt_user.strip()
                st.session_state["riwayat_chat_ai"].append({"role": "user", "content": pesan})
                with st.spinner("Menganalisis data lokal..."):
                    balasan = _kirim_ke_ollama(pesan, model_key, konteks_default)
                st.session_state["riwayat_chat_ai"].append({"role": "assistant", "content": balasan})
                st.rerun()
        st.markdown("</div>", unsafe_allow_html=True)
