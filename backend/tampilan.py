from pathlib import Path
from urllib.parse import quote
import streamlit as st

BASE_DIR = Path(__file__).resolve().parent.parent
ASSETS_DIR = BASE_DIR / "assets"
COMPONENTS_DIR = ASSETS_DIR / "components"

_SVG_ICONS = {
    "box": '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M21 16V8a2 2 0 0 0-1-1.73l-7-4a2 2 0 0 0-2 0l-7 4A2 2 0 0 0 3 8v8a2 2 0 0 0 1 1.73l7 4a2 2 0 0 0 2 0l7-4A2 2 0 0 0 21 16z"/><polyline points="3.27 6.96 12 12.01 20.73 6.96"/><line x1="12" y1="22.08" x2="12" y2="12"/></svg>',
    "chart": '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><line x1="18" y1="20" x2="18" y2="10"/><line x1="12" y1="20" x2="12" y2="4"/><line x1="6" y1="20" x2="6" y2="14"/></svg>',
    "trend": '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polyline points="23 6 13.5 15.5 8.5 10.5 1 18"/><polyline points="17 6 23 6 23 12"/></svg>',
    "wa": '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M15 3h4a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2h-4"/><polyline points="10 17 15 12 10 7"/><line x1="15" y1="12" x2="3" y2="12"/></svg>',
    "ai": '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="11" width="18" height="10" rx="2"/><circle cx="12" cy="5" r="2"/><path d="M12 7v4"/><line x1="8" y1="16" x2="8" y2="16"/><line x1="16" y1="16" x2="16" y2="16"/></svg>',
    "gear": '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="3"/><path d="M19.4 15a1.65 1.65 0 0 0 .33 1.82l.06.06a2 2 0 0 1-2.83 2.83l-.06-.06a1.65 1.65 0 0 0-1.82-.33 1.65 1.65 0 0 0-1 1.51V21a2 2 0 0 1-4 0v-.09A1.65 1.65 0 0 0 9 19.4a1.65 1.65 0 0 0-1.82.33l-.06.06a2 2 0 0 1-2.83-2.83l.06-.06a1.65 1.65 0 0 0 .33-1.82 1.65 1.65 0 0 0-1.51-1H3a2 2 0 0 1 0-4h.09A1.65 1.65 0 0 0 4.6 9a1.65 1.65 0 0 0-.33-1.82l-.06-.06a2 2 0 0 1 2.83-2.83l.06.06a1.65 1.65 0 0 0 1.82.33H9a1.65 1.65 0 0 0 1-1.51V3a2 2 0 0 1 4 0v.09a1.65 1.65 0 0 0 1 1.51 1.65 1.65 0 0 0 1.82-.33l.06-.06a2 2 0 0 1 2.83 2.83l-.06.06a1.65 1.65 0 0 0-.33 1.82V9a1.65 1.65 0 0 0 1.51 1H21a2 2 0 0 1 0 4h-.09a1.65 1.65 0 0 0-1.51 1z"/></svg>',
    "book": '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M4 19.5A2.5 2.5 0 0 1 6.5 17H20"/><path d="M6.5 2H20v20H6.5A2.5 2.5 0 0 1 4 19.5v-15A2.5 2.5 0 0 1 6.5 2z"/></svg>',
}


def _baca_komponen(nama_file: str) -> str:
    """Membaca file template HTML dari folder assets/components."""
    path_file = COMPONENTS_DIR / nama_file
    if path_file.exists():
        return path_file.read_text(encoding="utf-8")
    return ""


def muat_css():
    """Memuat stylesheet utama dari assets/style.css + gaya navigasi HTML murni."""
    css_path = ASSETS_DIR / "style.css"
    css_teks = css_path.read_text(encoding="utf-8") if css_path.exists() else ""

    nav_css = """
    /* Frame Gelap & Navigasi HTML Murni (Exact Pro SaaS Look) */
    header[data-testid="stHeader"] {
        background-color: #0F172A !important;
        border-bottom: 1px solid rgba(148, 163, 184, 0.14) !important;
    }
    header[data-testid="stHeader"] * { color: #F8FAFC !important; }
    .stApp { background-color: #E2E8F0 !important; }
    .block-container { padding-top: 3.1rem !important; max-width: 1280px !important; }

    /* Top Bar */
    .sp-html-topbar {
        display: flex;
        align-items: center;
        justify-content: space-between;
        gap: 1rem;
        background: linear-gradient(90deg, #0F172A 0%, #162033 100%);
        border: 1px solid rgba(148, 163, 184, 0.22);
        border-radius: 14px;
        padding: 0.85rem 1.35rem;
        margin-bottom: 1.2rem;
        box-shadow: 0 8px 24px rgba(15, 23, 42, 0.22);
        flex-wrap: wrap;
    }
    .sp-html-topbar-left { display: flex; align-items: center; gap: 0.8rem; }
    .sp-html-logo {
        width: 40px; height: 40px; border-radius: 10px;
        background: rgba(37, 99, 235, 0.22);
        border: 1px solid rgba(96, 165, 250, 0.45);
        display: inline-flex; align-items: center; justify-content: center;
        color: #60A5FA !important;
    }
    .sp-html-brand-title { font-size: 1.12rem; font-weight: 800; color: #FFFFFF !important; line-height: 1.2; }
    .sp-html-badge {
        background: #2563EB; color: #FFFFFF !important; font-size: 0.64rem; font-weight: 700;
        padding: 0.16rem 0.52rem; border-radius: 999px; margin-left: 0.35rem; vertical-align: middle;
    }
    .sp-html-brand-sub { font-size: 0.76rem; color: #94A3B8 !important; margin-top: 0.12rem; }
    .sp-html-topbar-actions { display: flex; align-items: center; gap: 0.6rem; }
    .sp-html-topbtn {
        display: inline-flex; align-items: center; gap: 0.45rem;
        background: #1E293B; border: 1px solid rgba(148, 163, 184, 0.3);
        color: #F1F5F9 !important; text-decoration: none !important;
        padding: 0.5rem 0.95rem; border-radius: 10px; font-size: 0.84rem; font-weight: 600;
        transition: all 0.18s ease;
    }
    .sp-html-topbtn:hover { background: #2563EB; border-color: #60A5FA; color: #FFFFFF !important; }

    /* Sidebar Pil Menu HTML Murni */
    section[data-testid="stSidebar"] { background-color: #0F172A !important; }
    .sp-html-nav-title {
        font-size: 0.7rem; font-weight: 700; letter-spacing: 0.08em;
        color: #94A3B8 !important; margin: 0.35rem 0 0.55rem 0.2rem; text-transform: uppercase;
    }
    .sp-html-nav-list { display: flex; flex-direction: column; gap: 0.42rem; margin-bottom: 0.8rem; }
    .sp-html-nav-item {
        display: flex; align-items: center; gap: 0.65rem; width: 100%;
        padding: 0.66rem 0.92rem; border-radius: 10px;
        background: #1E293B; border: 1px solid rgba(148, 163, 184, 0.18);
        color: #E2E8F0 !important; text-decoration: none !important;
        font-size: 0.87rem; font-weight: 600; transition: all 0.18s ease;
        box-sizing: border-box;
    }
    .sp-html-nav-item:hover { background: #27354F; border-color: rgba(96, 165, 250, 0.45); color: #FFFFFF !important; }
    .sp-html-nav-item.active {
        background: linear-gradient(135deg, #2563EB 0%, #1D4ED8 100%);
        border-color: rgba(147, 197, 253, 0.45);
        color: #FFFFFF !important;
        box-shadow: 0 6px 16px rgba(37, 99, 235, 0.42);
    }

    /* Bottom Dock Gelap Melayang */
    .sp-html-dock-spacer { height: 4.8rem; }
    .sp-html-dock {
        position: fixed; bottom: 0.85rem; left: 50%; transform: translateX(-50%);
        display: flex; align-items: center; gap: 0.4rem;
        background: #0F172A; border: 1px solid rgba(148, 163, 184, 0.3);
        border-radius: 16px; padding: 0.42rem 0.5rem;
        box-shadow: 0 14px 36px rgba(15, 23, 42, 0.42); z-index: 9999;
    }
    .sp-html-dock-tab {
        display: inline-flex; align-items: center; gap: 0.45rem;
        padding: 0.5rem 0.95rem; border-radius: 11px;
        color: #CBD5E1 !important; text-decoration: none !important;
        font-size: 0.84rem; font-weight: 600; white-space: nowrap;
        transition: all 0.18s ease;
    }
    .sp-html-dock-tab:hover { background: #1E293B; color: #FFFFFF !important; }
    .sp-html-dock-tab.active {
        background: #FFFFFF; color: #0F172A !important; font-weight: 700;
        box-shadow: 0 4px 12px rgba(0, 0, 0, 0.25);
    }
    """
    st.markdown(f"<style>{css_teks}\n{nav_css}</style>", unsafe_allow_html=True)


def tampilkan_topbar():
    """Merender Top Navigation Bar gelap penuh dengan HTML murni."""
    url_dash = f"?nav={quote('Dasbor Ringkasan')}"
    url_pred = f"?nav={quote('Peramalan & Evaluasi ML')}"
    html = f"""
    <div class="sp-html-topbar">
        <div class="sp-html-topbar-left">
            <div class="sp-html-logo">{_SVG_ICONS['box']}</div>
            <div>
                <div class="sp-html-brand-title">StokPintar UMKM <span class="sp-html-badge">UMKM</span></div>
                <div class="sp-html-brand-sub">Klik ikon <b>☰</b> di kiri atas untuk membuka laci menu lengkap</div>
            </div>
        </div>
        <div class="sp-html-topbar-actions">
            <a class="sp-html-topbtn" href="{url_dash}" target="_self">{_SVG_ICONS['chart']} Dasbor</a>
            <a class="sp-html-topbtn" href="{url_pred}" target="_self">{_SVG_ICONS['trend']} Simulasi Prediksi</a>
        </div>
    </div>
    """
    st.markdown(html, unsafe_allow_html=True)


def tampilkan_menu_sidebar(menu_opsi: list, halaman_aktif: str):
    """Merender daftar menu navigasi sidebar berbentuk pil lebar penuh."""
    items_html = []
    for kode_ikon, nama_menu in menu_opsi:
        ikon_svg = _SVG_ICONS.get(kode_ikon, _SVG_ICONS["box"])
        cls_aktif = "active" if halaman_aktif == nama_menu else ""
        href = f"?nav={quote(nama_menu)}"
        items_html.append(
            f'<a class="sp-html-nav-item {cls_aktif}" href="{href}" target="_self">{ikon_svg}<span>{nama_menu}</span></a>'
        )
    html = f"""
    <div class="sp-html-nav-title">MENU UTAMA</div>
    <div class="sp-html-nav-list">{''.join(items_html)}</div>
    """
    st.sidebar.markdown(html, unsafe_allow_html=True)


def tampilkan_bottom_dock(tab_bawah: list, halaman_aktif: str):
    """Merender Bottom Navigation Dock gelap melayang di bawah layar."""
    tabs_html = []
    for kode_ikon, label_tab, target_tab in tab_bawah:
        ikon_svg = _SVG_ICONS.get(kode_ikon, _SVG_ICONS["chart"])
        cls_aktif = "active" if halaman_aktif == target_tab else ""
        href = f"?nav={quote(target_tab)}"
        tabs_html.append(
            f'<a class="sp-html-dock-tab {cls_aktif}" href="{href}" target="_self">{ikon_svg}<span>{label_tab}</span></a>'
        )
    html = f"""
    <div class="sp-html-dock-spacer"></div>
    <div class="sp-html-dock">{''.join(tabs_html)}</div>
    """
    st.markdown(html, unsafe_allow_html=True)


def tampilkan_banner(badge: str, title: str, subtitle: str):
    """Merender hero banner bagian atas halaman menggunakan template banner.html."""
    html = _baca_komponen("banner.html")
    if html:
        html = (
            html.replace("{{badge}}", badge)
            .replace("{{title}}", title)
            .replace("{{subtitle}}", subtitle)
        )
        st.markdown(html, unsafe_allow_html=True)
    else:
        st.title(title)
        st.caption(subtitle)


def tampilkan_kpi(
    label: str,
    value: str,
    subtitle: str = "",
    variant: str = "blue",
    sub_color: str = "",
):
    """Merender kartu metrik KPI menggunakan template kpi_card.html."""
    html = _baca_komponen("kpi_card.html")
    if html:
        html = (
            html.replace("{{variant}}", variant)
            .replace("{{label}}", label)
            .replace("{{value}}", value)
            .replace("{{subtitle}}", subtitle)
        )
        st.markdown(html, unsafe_allow_html=True)
    else:
        st.metric(label=label, value=value, delta=subtitle)


def tampilkan_profil_toko(store_name: str, user_name: str, role: str):
    """Merender kartu identitas toko & peran pengguna di sidebar menggunakan profil_toko.html."""
    html = _baca_komponen("profil_toko.html")
    if html:
        html = (
            html.replace("{{store_name}}", store_name)
            .replace("{{user_name}}", user_name)
            .replace("{{role}}", role)
        )
        st.sidebar.markdown(html, unsafe_allow_html=True)
    else:
        st.sidebar.markdown(f"### 🏪 {store_name}\n👤 {user_name} ({role})")
