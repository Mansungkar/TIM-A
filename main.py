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

# Konfigurasi halaman wajib dipanggil pertama kali (sidebar collapsed default seperti StockPredict)
st.set_page_config(
    page_title="StokPintar UMKM — Peramalan & Restock AI",
    page_icon="📦",
    layout="wide",
    initial_sidebar_state="collapsed",
)


def _pindah_halaman(target: str):
    """Callback sinkronisasi navigasi antara Top Bar, Sidebar Drawer, dan Bottom Bar."""
    st.session_state["halaman_aktif"] = target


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

    # Susun daftar menu berdasarkan Hak Akses (Role-Based Access Control)
    menu_opsi = [
        ("📊", "Dasbor Ringkasan"),
        ("📦", "Input & Stok Gudang"),
        ("📈", "Peramalan & Evaluasi ML"),
    ]
    if role in ("Owner", "Admin Gudang"):
        menu_opsi.append(("📲", "Order Kulakan WhatsApp"))

    menu_opsi.extend(
        [
            ("🤖", "Asisten AI & Konsultan"),
            ("⚙️", "Tim, Parameter & Privasi"),
            ("📘", "Model Card & Panduan"),
        ]
    )

    daftar_nama_menu = [nama for _, nama in menu_opsi]
    if (
        "halaman_aktif" not in st.session_state
        or st.session_state["halaman_aktif"] not in daftar_nama_menu
    ):
        st.session_state["halaman_aktif"] = "Dasbor Ringkasan"

    halaman_aktif = st.session_state["halaman_aktif"]

    # =========================================================
    # 1. SLIDE-OVER DRAWER SIDEBAR (Menu Pil Modern)
    # =========================================================
    tampilkan_profil_toko(
        store_name=user["store_name"],
        user_name=user["full_name"],
        role=role,
    )

    st.sidebar.markdown(
        '<p class="sp-nav-section-title">MENU UTAMA</p>',
        unsafe_allow_html=True,
    )

    for ikon, nama_menu in menu_opsi:
        is_aktif = halaman_aktif == nama_menu
        st.sidebar.button(
            f"{ikon}  {nama_menu}",
            key=f"nav_side_{nama_menu}",
            type="primary" if is_aktif else "secondary",
            use_container_width=True,
            on_click=_pindah_halaman,
            args=(nama_menu,),
        )

    st.sidebar.markdown("---")
    st.sidebar.caption(f"🔑 Kode Undangan Toko: **{user['invite_code']}**")

    if st.sidebar.button(
        "🚪 Keluar Akun (Logout)",
        key="btn_logout_sidebar",
        type="secondary",
        use_container_width=True,
    ):
        st.session_state["user"] = None
        st.session_state.pop("halaman_aktif", None)
        st.rerun()

    # =========================================================
    # 2. TOP NAVIGATION BAR (Identitas & Aksi Cepat)
    # =========================================================
    st.markdown('<div class="sp-topbar-anchor"></div>', unsafe_allow_html=True)
    col_brand, col_quick1, col_quick2 = st.columns([5.2, 2.4, 2.4])
    with col_brand:
        st.markdown(
            f"""
            <div class="sp-topbar-brand">
                <span class="sp-topbar-logo">📦</span>
                <div>
                    <div class="sp-topbar-title">StokPintar <span class="sp-topbar-tag">UMKM</span></div>
                    <div class="sp-topbar-sub">Klik ikon <b>☰</b> di kiri atas untuk membuka laci menu lengkap</div>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with col_quick1:
        st.button(
            "📊 Dasbor",
            key="top_dash",
            type="primary" if halaman_aktif == "Dasbor Ringkasan" else "secondary",
            use_container_width=True,
            on_click=_pindah_halaman,
            args=("Dasbor Ringkasan",),
        )
    with col_quick2:
        st.button(
            "📈 Simulasi Prediksi",
            key="top_pred",
            type="primary" if halaman_aktif == "Peramalan & Evaluasi ML" else "secondary",
            use_container_width=True,
            on_click=_pindah_halaman,
            args=("Peramalan & Evaluasi ML",),
        )

    # =========================================================
    # 3. KONTEN HALAMAN AKTIF
    # =========================================================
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

    # =========================================================
    # 4. BOTTOM NAVIGATION BAR (Navigasi Cepat Bawah Layar)
    # =========================================================
    st.markdown('<div class="sp-bottom-spacer"></div>', unsafe_allow_html=True)
    st.markdown('<div class="sp-bottom-nav-marker"></div>', unsafe_allow_html=True)

    tab_bawah = [
        ("📊 Dasbor", "Dasbor Ringkasan"),
        ("📦 Stok", "Input & Stok Gudang"),
        ("📈 Prediksi", "Peramalan & Evaluasi ML"),
        (
            "📲 Order WA" if role in ("Owner", "Admin Gudang") else "🤖 Asisten AI",
            "Order Kulakan WhatsApp" if role in ("Owner", "Admin Gudang") else "Asisten AI & Konsultan",
        ),
    ]
    cols_bawah = st.columns(len(tab_bawah))
    for idx, (label_tab, target_tab) in enumerate(tab_bawah):
        with cols_bawah[idx]:
            st.button(
                label_tab,
                key=f"bottom_nav_{target_tab}",
                type="primary" if halaman_aktif == target_tab else "secondary",
                use_container_width=True,
                on_click=_pindah_halaman,
                args=(target_tab,),
            )


if __name__ == "__main__":
    main()
