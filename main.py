import streamlit as st
from backend.tampilan import muat_css, render_topbar, render_sidebar, render_bottom_dock
from halaman.halaman_ai import tampilkan_halaman_ai

st.set_page_config(
    page_title="StokPintar UMKM",
    layout="wide",
    initial_sidebar_state="expanded",
)

# 1. Muat CSS global
muat_css("assets/style.css")

# 2. Tampilkan topbar navy di atas
render_topbar()

# 3. Tentukan halaman aktif (default langsung ke "ai" agar sesuai screenshot)
halaman_aktif = st.query_params.get("page", st.session_state.get("halaman_aktif", "ai"))

# 4. Tampilkan sidebar kiri
halaman = render_sidebar(
    nama_toko="TakarRasa Demo",
    nama_user="Akun Kasir",
    role="Kasir",
    kode_undangan="DEMO-001",
    halaman_aktif=halaman_aktif,
)

# 5. Render halaman sesuai menu yang dipilih
if halaman == "ai":
    tampilkan_halaman_ai(nama_toko="TakarRasa Demo", nama_user="Akun Kasir")
else:
    st.info(f"Halaman **{halaman}** siap disambungkan ke modul lamamu.")

# 6. Tampilkan menu melayang di bawah
render_bottom_dock(halaman_aktif=halaman)
