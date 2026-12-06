from pathlib import Path
import streamlit as st

BASE_DIR = Path(__file__).resolve().parent.parent
ASSETS_DIR = BASE_DIR / "assets"
COMPONENTS_DIR = ASSETS_DIR / "components"


def _baca_komponen(nama_file: str) -> str:
    """Membaca file template HTML dari folder assets/components."""
    path_file = COMPONENTS_DIR / nama_file
    if path_file.exists():
        return path_file.read_text(encoding="utf-8")
    return ""


def muat_css():
    """Memuat stylesheet utama dari assets/style.css ke aplikasi Streamlit."""
    css_path = ASSETS_DIR / "style.css"
    if css_path.exists():
        css_teks = css_path.read_text(encoding="utf-8")
        st.markdown(f"<style>{css_teks}</style>", unsafe_allow_html=True)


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