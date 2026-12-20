import streamlit as st

from backend.database import (
    delete_all_store_data,
    get_store_members,
    update_member_role_or_status,
    update_store_settings,
)
from backend.tampilan import tampilkan_banner


def render_team_settings_page(user: dict):
    """Menampilkan halaman Manajemen Anggota Tim (RBAC), Parameter Restock & Kontrol Privasi Toko."""
    store_id = user["store_id"]
    store_name = user["store_name"]
    role = user["role"]
    invite_code = user["invite_code"]

    tampilkan_banner(
        badge=f"ADMINISTRASI & KEAMANAN • {store_name.upper()}",
        title="Pengaturan Tim, Parameter & Privasi",
        subtitle="Kelola hak akses staf toko, waktu tunggu supplier (lead time), serta izin akses data untuk AI lokal.",
    )

    if role != "Owner":
        st.warning(
            f"🔒 **Akses Khusus Pemilik Toko (Owner):** Akun Anda saat ini masuk sebagai **{role}**. "
            "Hanya **Owner** yang dapat mengubah hak akses staf, parameter stok pengaman, atau menghapus data toko."
        )
        st.info(f"🏪 **Nama Toko:** {store_name}  |  🔑 **Kode Undangan Toko:** `{invite_code}`")
        return

    tab_tim, tab_param, tab_privasi = st.tabs(
        ["👥 Anggota Tim & Hak Akses", "⚙️ Parameter Restock & Supplier", "🛡️ Kontrol Privasi & Data"]
    )

    # =================================================================
    # TAB 1: MANAJEMEN ANGGOTA TIM & KODE UNDANGAN (RBAC)
    # =================================================================
    with tab_tim:
        st.success(
            f"🔑 **Kode Undangan Staf Toko Anda:** `{invite_code}`\n\n"
            "Bagikan kode ini kepada **Admin Gudang** atau **Kasir** agar mereka dapat mendaftar dan bergabung "
            "ke ruang kerja toko ini."
        )

        df_members = get_store_members(store_id)
        st.subheader("Daftar Pengguna Terdaftar di Toko Ini")
        st.dataframe(
            df_members.drop(columns=["user_id"]),
            use_container_width=True,
            hide_index=True,
        )

        # Form ubah peran atau nonaktifkan staf (selain akun Owner sendiri)
        current_user_id = user.get("user_id")
        if current_user_id is not None and not df_members.empty and "user_id" in df_members.columns:
            staf_df = df_members[df_members["user_id"] != current_user_id]
        else:
            staf_df = df_members.copy()
        if not staf_df.empty:
            st.markdown("---")
            st.subheader("Ubah Peran atau Status Akun Staf")
            opsi_staf = dict(zip(staf_df["user_id"], staf_df["Nama"] + " (" + staf_df["Username"] + ")"))

            with st.form("form_kelola_staf"):
                target_id = st.selectbox(
                    "Pilih Anggota Staf",
                    options=list(opsi_staf.keys()),
                    format_func=lambda uid: opsi_staf[uid],
                )
                c1, c2 = st.columns(2)
                with c1:
                    peran_baru = st.selectbox("Peran Baru", ["Admin Gudang", "Kasir"])
                with c2:
                    status_baru = st.selectbox("Status Akun", ["Aktif", "Nonaktif"])

                if st.form_submit_button("Simpan Perubahan Staf", type="primary"):
                    aktif_int = 1 if status_baru == "Aktif" else 0
                    berhasil = update_member_role_or_status(store_id, target_id, peran_baru, aktif_int)
                    if berhasil:
                        st.success("Peran dan status staf berhasil diperbarui!")
                        st.rerun()
        else:
            st.info("Belum ada staf yang bergabung. Bagikan Kode Undangan di atas kepada tim Anda.")

    # =================================================================
    # TAB 2: PARAMETER RESTOCK (LEAD TIME, SAFETY STOCK & WA SUPPLIER)
    # =================================================================
    with tab_param:
        st.subheader("Pengaturan Kalkulasi Stok Pengaman & Kontak Supplier")
        with st.form("form_parameter_toko"):
            lead_time = st.number_input(
                "Rata-rata Waktu Tunggu Pengiriman Supplier / Lead Time (Hari)",
                min_value=1,
                max_value=30,
                value=int(user.get("lead_time_days", 3)),
                help="Berapa hari barang tiba sejak dipesan ke supplier.",
            )
            safety_factor = st.slider(
                "Faktor Keamanan Stok Pengaman (Safety Factor)",
                min_value=1.0,
                max_value=3.0,
                value=float(user.get("safety_factor", 1.5)),
                step=0.1,
                help="1.0 = standar minimal, 1.5 = seimbang (disarankan), 2.5+ = sangat aman untuk barang cepat habis.",
            )
            wa_supplier = st.text_input(
                "Nomor WhatsApp Utama Supplier (contoh: 6281234567890)",
                value=str(user.get("wa_supplier", "")),
            )

            if st.form_submit_button("💾 Simpan Parameter Toko", type="primary"):
                update_store_settings(
                    store_id=store_id,
                    lead_time_days=int(lead_time),
                    safety_factor=float(safety_factor),
                    wa_supplier=wa_supplier,
                    ai_data_sharing=int(user.get("ai_data_sharing", 1)),
                )
                # Perbarui session_state aktif
                st.session_state["user"]["lead_time_days"] = int(lead_time)
                st.session_state["user"]["safety_factor"] = float(safety_factor)
                st.session_state["user"]["wa_supplier"] = wa_supplier.strip()
                st.success("✅ Parameter restock dan kontak supplier berhasil diperbarui!")

    # =================================================================
    # TAB 3: KONTROL PRIVASI AI LOKAL & PENGHAPUSAN DATA TENANT
    # =================================================================
    with tab_privasi:
        st.subheader("Izin Akses Data untuk Asisten AI Lokal (Ollama)")
        st.caption(
            "Seluruh pemrosesan AI berjalan lokal di komputer/server Anda tanpa mengirim data ke cloud luar."
        )

        izin_sekarang = bool(int(user.get("ai_data_sharing", 1)))
        izin_baru = st.toggle(
            "Izinkan Asisten AI Lokal membaca ringkasan stok & prediksi toko ini",
            value=izin_sekarang,
        )

        if st.button("Simpan Pengaturan Privasi AI"):
            nilai_int = 1 if izin_baru else 0
            update_store_settings(
                store_id=store_id,
                lead_time_days=int(user.get("lead_time_days", 3)),
                safety_factor=float(user.get("safety_factor", 1.5)),
                wa_supplier=str(user.get("wa_supplier", "")),
                ai_data_sharing=nilai_int,
            )
            st.session_state["user"]["ai_data_sharing"] = nilai_int
            st.success("✅ Pengaturan privasi AI berhasil disimpan!")

        st.markdown("---")
        st.subheader("⚠️ Zona Berbahaya (Reset Data Toko)")
        st.warning(
            "Tindakan ini akan menghapus seluruh riwayat transaksi penjualan dan daftar stok gudang milik "
            f"**{store_name}** secara permanen. Akun pengguna dan toko tetap dipertahankan."
        )
        konfirmasi_hapus = st.checkbox("Saya mengerti dan ingin menghapus seluruh data transaksi & stok toko ini.")
        if st.button("🗑️ Hapus Semua Data Transaksi & Stok", type="primary", disabled=not konfirmasi_hapus):
            delete_all_store_data(store_id)
            st.success("Seluruh data transaksi dan stok untuk toko ini telah dikosongkan.")
            st.rerun()