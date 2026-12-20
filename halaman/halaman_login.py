import streamlit as st

from backend.database import (
    authenticate_user,
    join_existing_store,
    register_new_store,
)
from backend.tampilan import tampilkan_banner


def _login_instan_demo(role: str):
    """Login cepat untuk pengujian RBAC lokal tanpa mengubah alur DB multi-toko."""
    st.session_state["user"] = {
        "user_id": f"demo_{role.lower()}",
        "store_id": "demo_store",
        "store_name": "TakarRasa Demo",
        "invite_code": "DEMO-001",
        "full_name": f"Akun {role}",
        "role": role,
        "is_demo": True,
    }
    st.rerun()


def render_login_page():
    """Menampilkan halaman gerbang autentikasi multi-toko (Login, Daftar Toko Baru, Gabung Staf)."""
    tampilkan_banner(
        badge="SAAS INVENTARIS UMKM • AI LOKAL",
        title="StokPintar UMKM",
        subtitle="Sistem Peramalan Permintaan & Rekomendasi Restock Multi-Toko Berbasis Machine Learning dan AI Lokal.",
    )

    col_kiri, col_tengah, col_kanan = st.columns([1, 2.2, 1])

    with col_tengah:
        tab_login, tab_toko_baru, tab_gabung = st.tabs(
            ["🔑 Masuk Akun", "🏪 Daftar Toko Baru (Owner)", "👥 Gabung Tim Toko (Staf)"]
        )

        # TAB 1: LOGIN AKUN
        with tab_login:
            with st.form("form_login", clear_on_submit=False):
                st.subheader("Masuk ke Ruang Kerja Toko")
                username = st.text_input("Username", placeholder="contoh: owner_toko")
                password = st.text_input("Kata Sandi", type="password", placeholder="Masukkan kata sandi")
                submit_login = st.form_submit_button("Masuk Sekarang", use_container_width=True, type="primary")

                if submit_login:
                    if not username.strip() or not password:
                        st.warning("Harap isi username dan kata sandi terlebih dahulu.")
                    else:
                        profil = authenticate_user(username, password)
                        if profil:
                            st.session_state["user"] = profil
                            st.success(f"Selamat datang kembali, {profil['full_name']}!")
                            st.rerun()
                        else:
                            st.error("Username/kata sandi salah atau akun Anda sedang dinonaktifkan oleh Owner.")

            st.caption("Akses cepat pengujian RBAC (mode lokal):")
            c1, c2 = st.columns(2)
            with c1:
                if st.button("👑 Login Instan Owner", use_container_width=True):
                    _login_instan_demo("Owner")
            with c2:
                if st.button("🧾 Login Instan Kasir", use_container_width=True):
                    _login_instan_demo("Kasir")

        # TAB 2: DAFTAR TOKO BARU (OWNER)
        with tab_toko_baru:
            with st.form("form_daftar_toko", clear_on_submit=True):
                st.subheader("Buat Ruang Toko Baru")
                st.caption("Setiap toko mendapat database terisolasi dan Kode Undangan unik untuk staf.")
                nama_toko = st.text_input("Nama Toko / Usaha UMKM", placeholder="contoh: Toko Sembako Berkah")
                nama_owner = st.text_input("Nama Lengkap Pemilik (Owner)", placeholder="contoh: Kirman Sungkar")
                user_owner = st.text_input("Username Login Owner", placeholder="contoh: kirman_owner")
                pass_owner = st.text_input("Kata Sandi", type="password", placeholder="Minimal 6 karakter")
                submit_daftar = st.form_submit_button("Buat Toko & Akun Owner", use_container_width=True, type="primary")

                if submit_daftar:
                    if not all([nama_toko.strip(), nama_owner.strip(), user_owner.strip(), pass_owner]):
                        st.warning("Semua kolom wajib diisi.")
                    elif len(pass_owner) < 6:
                        st.warning("Kata sandi minimal 6 karakter demi keamanan akun.")
                    else:
                        sukses, pesan = register_new_store(nama_toko, nama_owner, user_owner, pass_owner)
                        if sukses:
                            st.success(pesan)
                            st.info("Silakan pindah ke tab **🔑 Masuk Akun** untuk mulai menggunakan aplikasi.")
                        else:
                            st.error(pesan)

        # TAB 3: GABUNG KE TOKO VIA KODE UNDANGAN
        with tab_gabung:
            with st.form("form_gabung_staf", clear_on_submit=True):
                st.subheader("Bergabung ke Toko Sebagai Staf")
                st.caption("Minta Kode Undangan (contoh: TK-4821) dari Pemilik Toko Anda.")
                kode_undangan = st.text_input("Kode Undangan Toko", placeholder="contoh: TK-4821")
                nama_staf = st.text_input("Nama Lengkap Staf", placeholder="contoh: Maira")
                peran_staf = st.selectbox("Peran / Hak Akses", ["Admin Gudang", "Kasir"])
                user_staf = st.text_input("Username Login", placeholder="contoh: maira_gudang")
                pass_staf = st.text_input("Kata Sandi", type="password", placeholder="Minimal 6 karakter")
                submit_gabung = st.form_submit_button("Gabung ke Toko", use_container_width=True, type="primary")

                if submit_gabung:
                    if not all([kode_undangan.strip(), nama_staf.strip(), user_staf.strip(), pass_staf]):
                        st.warning("Harap lengkapi semua data pendaftaran staf.")
                    elif len(pass_staf) < 6:
                        st.warning("Kata sandi minimal 6 karakter.")
                    else:
                        sukses, pesan = join_existing_store(
                            kode_undangan, nama_staf, user_staf, pass_staf, peran_staf
                        )
                        if sukses:
                            st.success(pesan)
                            st.info("Silakan masuk melalui tab **🔑 Masuk Akun**.")
                        else:
                            st.error(pesan)