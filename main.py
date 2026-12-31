import streamlit as st

from backend.database import init_db
from backend.tampilan import muat_css, tampilkan_profil_toko
from halaman.halaman_ai import render_ai_page
from halaman.halaman_beranda import render_dashboard_page
from halaman.halaman_info_model import render_info_model_page
from halaman.halaman_login import render_login_page
from halaman.halaman_order import render_order_page
from halaman.halaman_prediksi import render_forecasting_page
from halaman.halaman_stok import render_stock_page
from halaman.halaman_tim import render_team_settings_page

# Konfigurasi halaman wajib dipanggil pertama kali
st.set_page_config(
    page_title="StokPintar UMKM — Peramalan & Restock AI",
    page_icon="📦",
    layout="wide",
    initial_sidebar_state="expanded",
)


def main():
    """Alur utama aplikasi multi-tenant StokPintar UMKM."""
    init_db()
    muat_css()

    # Jika pengguna belum login, tampilkan gerbang autentikasi multi-toko
    if "user" not in st.session_state or st.session_state["user"] is None:
        render_login_page()
        return

    user = st.session_state["user"]
    role = user["role"]

    # Sidebar: Profil Toko, Peran & Badge Privasi Lokal
    tampilkan_profil_toko(
        store_name=user["store_name"],
        user_name=user["full_name"],
        role=role,
    )

    st.sidebar.markdown("### 🧭 Menu Navigasi")

    # Susun menu berdasarkan Hak Akses (Role-Based Access Control)
    menu_opsi = [
        "📊 Dasbor Ringkasan",
        "📦 Input & Stok Gudang",
        "📈 Peramalan & Evaluasi ML",
    ]
    if role in ("Owner", "Admin Gudang"):
        menu_opsi.append("📲 Order Kulakan WhatsApp")

    menu_opsi.append("🤖 Asisten AI Lokal (Ollama)")
    menu_opsi.append("⚙️ Tim, Parameter & Privasi")
    menu_opsi.append("📘 Model Card & Panduan")

    halaman_aktif = st.sidebar.radio(
        "Pilih Halaman:",
        options=menu_opsi,
        label_visibility="collapsed",
    )

    st.sidebar.markdown("---")
    st.sidebar.caption(f"🔑 Kode Undangan Toko: **{user['invite_code']}**")

    if st.sidebar.button("🚪 Keluar Akun (Logout)", use_container_width=True):
        st.session_state["user"] = None
        st.rerun()

    # Routing ke halaman terpilih
    if halaman_aktif == "📊 Dasbor Ringkasan":
        render_dashboard_page(user)
    elif halaman_aktif == "📦 Input & Stok Gudang":
        render_stock_page(user)
    elif halaman_aktif == "📈 Peramalan & Evaluasi ML":
        render_forecasting_page(user)
    elif halaman_aktif == "📲 Order Kulakan WhatsApp":
        render_order_page(user)
    elif halaman_aktif == "🤖 Asisten AI Lokal (Ollama)":
        render_ai_page(user)
    elif halaman_aktif == "⚙️ Tim, Parameter & Privasi":
        render_team_settings_page(user)
    elif halaman_aktif == "📘 Model Card & Panduan":
        render_info_model_page(user)


if __name__ == "__main__":
    main()
