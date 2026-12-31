import streamlit as st

from backend.database import init_db
from backend.tampilan import (
    muat_css,
    tampilkan_bottom_dock,
    tampilkan_menu_sidebar,
    tampilkan_profil_toko,
    tampilkan_topbar,
)
from halaman.halaman_ai import render_ai_page
from halaman.halaman_beranda import render_dashboard_page
from halaman.halaman_info_model import render_info_model_page
from halaman.halaman_login import render_login_page
from halaman.halaman_order import render_order_page
from halaman.halaman_prediksi import render_forecasting_page
from halaman.halaman_stok import render_stock_page
from halaman.halaman_tim import render_team_settings_page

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

    if "user" not in st.session_state or st.session_state["user"] is None:
        render_login_page()
        return

    user = st.session_state["user"]
    role = user["role"]

    menu_opsi = [
        ("chart", "Dasbor Ringkasan"),
        ("box", "Input & Stok Gudang"),
        ("trend", "Peramalan & Evaluasi ML"),
    ]
    if role in ("Owner", "Admin Gudang"):
        menu_opsi.append(("wa", "Order Kulakan WhatsApp"))

    menu_opsi.extend(
        [
            ("ai", "Asisten AI & Konsultan"),
            ("gear", "Tim, Parameter & Privasi"),
            ("book", "Model Card & Panduan"),
        ]
    )

    daftar_nama_menu = [nama for _, nama in menu_opsi]

    # Baca perpindahan menu dari query parameter URL (?nav=...)
    nav_param = st.query_params.get("nav", None)
    if nav_param in daftar_nama_menu:
        st.session_state["halaman_aktif"] = nav_param

    if (
        "halaman_aktif" not in st.session_state
        or st.session_state["halaman_aktif"] not in daftar_nama_menu
    ):
        st.session_state["halaman_aktif"] = "Dasbor Ringkasan"

    halaman_aktif = st.session_state["halaman_aktif"]

    # 1. Sidebar Drawer (Profil + Menu Pil HTML Murni + Logout)
    tampilkan_profil_toko(
        store_name=user["store_name"],
        user_name=user["full_name"],
        role=role,
    )
    tampilkan_menu_sidebar(menu_opsi, halaman_aktif)

    st.sidebar.markdown("---")
    st.sidebar.caption(f"🔑 Kode Undangan Toko: **{user['invite_code']}**")

    if st.sidebar.button("🚪 Keluar Akun (Logout)", use_container_width=True):
        st.session_state["user"] = None
        st.session_state.pop("halaman_aktif", None)
        st.query_params.clear()
        st.rerun()

    # 2. Top Navigation Bar Gelap Penuh
    tampilkan_topbar()

    # 3. Konten Halaman Aktif
    if halaman_aktif == "Dasbor Ringkasan":
        render_dashboard_page(user)
    elif halaman_aktif == "Input & Stok Gudang":
        render_stock_page(user)
    elif halaman_aktif == "Peramalan & Evaluasi ML":
        render_forecasting_page(user)
    elif halaman_aktif == "Order Kulakan WhatsApp":
        render_order_page(user)
    elif halaman_aktif == "Asisten AI & Konsultan":
        render_ai_page(user)
    elif halaman_aktif == "Tim, Parameter & Privasi":
        render_team_settings_page(user)
    elif halaman_aktif == "Model Card & Panduan":
        render_info_model_page(user)

    # 4. Bottom Navigation Dock Gelap Melayang
    tab_bawah = [
        ("chart", "Dasbor", "Dasbor Ringkasan"),
        ("box", "Stok", "Input & Stok Gudang"),
        ("trend", "Prediksi", "Peramalan & Evaluasi ML"),
        (
            "wa" if role in ("Owner", "Admin Gudang") else "ai",
            "Order WA" if role in ("Owner", "Admin Gudang") else "Asisten AI",
            "Order Kulakan WhatsApp" if role in ("Owner", "Admin Gudang") else "Asisten AI & Konsultan",
        ),
    ]
    tampilkan_bottom_dock(tab_bawah, halaman_aktif)


if __name__ == "__main__":
    main()
