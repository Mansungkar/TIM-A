from pathlib import Path
import streamlit as st

MENU_UTAMA = [
    ("beranda", "📊  Dasbor Ringkasan"),
    ("stok", "📦  Input & Stok Gudang"),
    ("prediksi", "📈  Peramalan & Evaluasi ML"),
    ("order", "↪  Order Kulakan WhatsApp"),
    ("ai", "🤖  Asisten AI & Konsultan"),
    ("tim", "⚙️  Tim, Parameter & Privasi"),
    ("info_model", "📖  Model Card & Panduan"),
]

ICON_BOX = (
    '<svg width="19" height="19" viewBox="0 0 24 24" fill="none" '
    'stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">'
    '<path d="M21 16V8a2 2 0 0 0-1-1.73l-7-4a2 2 0 0 0-2 0l-7 4A2 2 0 0 0 3 8v8'
    'a2 2 0 0 0 1 1.73l7 4a2 2 0 0 0 2 0l7-4A2 2 0 0 0 21 16z"/>'
    '<polyline points="3.27 6.96 12 12.01 20.73 6.96"/>'
    '<line x1="12" y1="22.08" x2="12" y2="12"/>'
    '</svg>'
)

ICON_BAR = (
    '<svg width="15" height="15" viewBox="0 0 24 24" fill="none" '
    'stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">'
    '<line x1="18" y1="20" x2="18" y2="10"/>'
    '<line x1="12" y1="20" x2="12" y2="4"/>'
    '<line x1="6" y1="20" x2="6" y2="14"/>'
    '</svg>'
)

ICON_TREND = (
    '<svg width="15" height="15" viewBox="0 0 24 24" fill="none" '
    'stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">'
    '<polyline points="23 6 13.5 15.5 8.5 10.5 1 18"/>'
    '<polyline points="17 6 23 6 23 12"/>'
    '</svg>'
)

ICON_CUBE_SM = (
    '<svg width="15" height="15" viewBox="0 0 24 24" fill="none" '
    'stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">'
    '<path d="M21 16V8a2 2 0 0 0-1-1.73l-7-4a2 2 0 0 0-2 0l-7 4A2 2 0 0 0 3 8v8'
    'a2 2 0 0 0 1 1.73l7 4a2 2 0 0 0 2 0l7-4A2 2 0 0 0 21 16z"/>'
    '</svg>'
)

ICON_BOT = (
    '<svg width="15" height="15" viewBox="0 0 24 24" fill="none" '
    'stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">'
    '<rect x="3" y="11" width="18" height="10" rx="2"/>'
    '<circle cx="12" cy="5" r="2"/>'
    '<path d="M12 7v4"/>'
    '<line x1="8" y1="16" x2="8" y2="16"/>'
    '<line x1="16" y1="16" x2="16" y2="16"/>'
    '</svg>'
)

ICON_STORE = (
    '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" '
    'stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">'
    '<path d="M3 9l1-5h16l1 5"/>'
    '<path d="M5 9v10a1 1 0 0 0 1 1h12a1 1 0 0 0 1-1V9"/>'
    '<path d="M9 20v-6h6v6"/>'
    '</svg>'
)

ICON_USER = (
    '<svg width="12" height="12" viewBox="0 0 24 24" fill="none" '
    'stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">'
    '<path d="M20 21v-2a4 4 0 0 0-4-4H8a4 4 0 0 0-4 4v2"/>'
    '<circle cx="12" cy="7" r="4"/>'
    '</svg>'
)

ICON_LOCK = (
    '<svg width="11" height="11" viewBox="0 0 24 24" fill="none" '
    'stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round">'
    '<rect x="3" y="11" width="18" height="11" rx="2" ry="2"/>'
    '<path d="M7 11V7a5 5 0 0 1 10 0v4"/>'
    '</svg>'
)

ICON_KEY = (
    '<svg width="13" height="13" viewBox="0 0 24 24" fill="none" '
    'stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">'
    '<circle cx="7.5" cy="15.5" r="5.5"/>'
    '<path d="M21 2l-9.6 9.6"/>'
    '<path d="M15.5 7.5l3 3L22 7l-3-3"/>'
    '</svg>'
)


def muat_css(css_path: str = "assets/style.css") -> None:
    """Memuat file CSS global ke dalam halaman Streamlit."""
    path = Path(css_path)
    if path.exists():
        css = path.read_text(encoding="utf-8")
        st.markdown(f"<style>{css}</style>", unsafe_allow_html=True)


def render_topbar() -> None:
    """Merender topbar navy tetap di bagian atas aplikasi."""
    html = f"""
    <div class="sp-topbar">
      <div class="sp-topbar-left">
        <div class="sp-brand-icon">{ICON_BOX}</div>
        <div class="sp-brand-text">
          <div class="sp-brand-title-row">
            <span class="sp-brand-name">StokPintar UMKM</span>
            <span class="sp-brand-badge">UMKM</span>
          </div>
          <span class="sp-brand-sub">Klik ikon &#8801; di kiri atas untuk membuka laci menu lengkap</span>
        </div>
      </div>
      <div class="sp-topbar-actions">
        <a class="sp-topbar-btn" href="?page=beranda" target="_self">{ICON_BAR} Dasbor</a>
        <a class="sp-topbar-btn" href="?page=prediksi" target="_self">{ICON_TREND} Simulasi Prediksi</a>
      </div>
    </div>
    """
    st.markdown(html, unsafe_allow_html=True)


def render_sidebar(
    nama_toko: str = "TakarRasa Demo",
    nama_user: str = "Akun Kasir",
    role: str = "Kasir",
    kode_undangan: str = "DEMO-001",
    halaman_aktif: str = "ai",
) -> str:
    """Merender sidebar gelap dengan kartu profil toko, menu utama, kode undangan, dan logout."""
    with st.sidebar:
        profil_html = f"""
        <div class="sp-store-card">
          <div class="sp-store-top">
            <div class="sp-store-avatar">{ICON_STORE}</div>
            <div>
              <div class="sp-store-name">{nama_toko}</div>
              <div class="sp-store-role">{ICON_USER} {nama_user}</div>
            </div>
          </div>
          <div class="sp-store-badges">
            <span class="sp-pill-role">{role}</span>
            <span class="sp-pill-local">{ICON_LOCK} Lokal AI</span>
          </div>
        </div>
        <div class="sp-menu-label">MENU UTAMA</div>
        """
        st.markdown(profil_html, unsafe_allow_html=True)

        pilihan = halaman_aktif
        for key, label in MENU_UTAMA:
            btn_type = "primary" if key == halaman_aktif else "secondary"
            if st.button(label, key=f"nav_{key}", type=btn_type, use_container_width=True):
                pilihan = key
                st.session_state["halaman_aktif"] = key
                st.query_params["page"] = key
                st.rerun()

        st.markdown(
            f"""
            <div class="sp-sidebar-divider"></div>
            <div class="sp-invite-row">{ICON_KEY} Kode Undangan Toko: <strong>{kode_undangan}</strong></div>
            """,
            unsafe_allow_html=True,
        )

        st.markdown('<div class="sp-logout-wrap">', unsafe_allow_html=True)
        if st.button("↪  Keluar Akun (Logout)", key="btn_logout", use_container_width=True):
            st.session_state["logged_in"] = False
            st.session_state.pop("user", None)
            st.rerun()
        st.markdown("</div>", unsafe_allow_html=True)

    return pilihan


def render_bottom_dock(halaman_aktif: str = "ai") -> None:
    """Merender floating bottom navigation dock di bagian bawah area utama."""
    items = [
        ("beranda", "Dasbor", ICON_BAR),
        ("stok", "Stok", ICON_CUBE_SM),
        ("prediksi", "Prediksi", ICON_TREND),
        ("ai", "Asisten AI", ICON_BOT),
    ]
    links_html = []
    for key, label, icon in items:
        cls = "sp-dock-item active" if key == halaman_aktif else "sp-dock-item"
        links_html.append(f'<a class="{cls}" href="?page={key}" target="_self">{icon} {label}</a>')

    st.markdown(
        f'<div class="sp-bottom-dock">{"".join(links_html)}</div>',
        unsafe_allow_html=True,
    )
