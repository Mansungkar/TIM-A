import pandas as pd
import streamlit as st

from backend.database import (
    load_current_stock,
    load_sales_data,
    save_sales_data,
    upsert_stock_items,
)
from backend.olah_data import (
    baca_file_unggahan,
    buat_template_csv,
    validasi_dan_bersihkan_data,
)
from backend.tampilan import tampilkan_banner


def render_stock_page(user: dict):
    """Menampilkan halaman Unggah Transaksi Penjualan & Manajemen Stok Fisik Gudang."""
    store_id = user["store_id"]
    store_name = user["store_name"]
    role = user["role"]

    tampilkan_banner(
        badge=f"MANAJEMEN DATA & GUDANG • {store_name.upper()}",
        title="Input Transaksi & Stok Gudang",
        subtitle="Unggah riwayat penjualan CSV/Excel untuk pelatihan model atau perbarui jumlah stok fisik produk di rak.",
    )

    tab_upload, tab_stok_fisik = st.tabs(
        ["📤 Unggah Riwayat Penjualan (CSV / Excel)", "📋 Kelola Stok Fisik Gudang"]
    )

    # TAB 1: UNGGAH DATA TRANSAKSI PENJUALAN
    with tab_upload:
        if role == "Kasir":
            st.warning(
                "🔒 **Akses Terbatas:** Peran **Kasir** hanya dapat melihat stok fisik. "
                "Hubungi **Owner** atau **Admin Gudang** untuk mengunggah data transaksi."
            )
        else:
            col_info, col_tpl = st.columns([3, 1.2])
            with col_info:
                st.markdown(
                    "Unggah file histori penjualan harian (disarankan **≥ 6 bulan / 180 hari**). "
                    "Sistem otomatis membersihkan duplikat, nilai kosong, dan menyesuaikan nama kolom."
                )
            with col_tpl:
                st.download_button(
                    label="📄 Unduh Template CSV",
                    data=buat_template_csv(),
                    file_name="Template_Penjualan_StokPintar.csv",
                    mime="text/csv",
                    use_container_width=True,
                )

            uploaded_file = st.file_uploader(
                "Pilih file transaksi (.csv atau .xlsx)",
                type=["csv", "xlsx", "xls"],
            )

            mode_simpan = st.radio(
                "Mode Penyimpanan Data:",
                options=["Ganti seluruh riwayat lama dengan file ini", "Tambahkan ke riwayat yang sudah ada"],
                horizontal=True,
            )

            if uploaded_file is not None:
                df_raw, err_baca = baca_file_unggahan(uploaded_file)
                if err_baca:
                    for e in err_baca:
                        st.error(e)
                else:
                    df_bersih, laporan = validasi_dan_bersihkan_data(df_raw)

                    if not laporan["valid"]:
                        for err in laporan["pesan_error"]:
                            st.error(err)
                    else:
                        st.success("✅ **Validasi Skema Berhasil!** Ringkasan kualitas data:")
                        m1, m2, m3, m4 = st.columns(4)
                        m1.metric("Baris Bersih", f"{laporan['baris_bersih']:,}")
                        m2.metric("Jumlah Produk (SKU)", f"{laporan['jumlah_sku']} SKU")
                        m3.metric("Rentang Data", f"{laporan['rentang_hari']} Hari")
                        m4.metric("Duplikat Dibersihkan", f"{laporan['duplikat_dihapus']} baris")

                        for warn in laporan["peringatan"]:
                            st.warning(f"⚠️ {warn}")

                        st.dataframe(df_bersih.head(15), use_container_width=True, hide_index=True)

                        if st.button("💾 Simpan Data Transaksi ke Database Toko", type="primary"):
                            replace = mode_simpan.startswith("Ganti")
                            save_sales_data(store_id, df_bersih, replace_existing=replace)
                            st.success(
                                f"Berhasil menyimpan {len(df_bersih):,} baris transaksi ke ruang data **{store_name}**!"
                            )
                            st.rerun()

        st.markdown("---")
        st.subheader("🗂️ Ringkasan Data Transaksi Tersimpan")
        df_existing = load_sales_data(store_id)
        if df_existing.empty:
            st.info("Belum ada riwayat transaksi tersimpan untuk toko ini.")
        else:
            tgl_min = df_existing["tanggal"].min().strftime("%d %b %Y")
            tgl_max = df_existing["tanggal"].max().strftime("%d %b %Y")
            st.caption(
                f"Tersimpan **{len(df_existing):,} baris** transaksi dari **{tgl_min}** s.d. **{tgl_max}** "
                f"({df_existing['sku'].nunique()} SKU)."
            )
            st.dataframe(df_existing.tail(20), use_container_width=True, hide_index=True)

    # TAB 2: KELOLA & EDIT STOK FISIK GUDANG
    with tab_stok_fisik:
        df_stock = load_current_stock(store_id)

        if role == "Kasir":
            st.info("Mode Lihat Saja (Kasir): Anda dapat memeriksa sisa stok gudang tanpa mengubah angka.")
            if df_stock.empty:
                st.warning("Daftar stok masih kosong.")
            else:
                st.dataframe(df_stock, use_container_width=True, hide_index=True)
            return

        st.markdown(
            "Ubah angka **Stok Saat Ini** atau **Harga Beli** langsung di tabel bawah (atau tambah baris produk baru), "
            "lalu klik **Simpan Perubahan Stok**."
        )

        if df_stock.empty:
            df_editor_init = pd.DataFrame(
                [{"sku": "BRG-001", "nama_produk": "Contoh Produk 1", "stok_saat_ini": 20.0, "harga_beli": 15000.0}]
            )
        else:
            df_editor_init = df_stock[["sku", "nama_produk", "stok_saat_ini", "harga_beli"]].copy()

        edited_df = st.data_editor(
            df_editor_init,
            num_rows="dynamic",
            use_container_width=True,
            hide_index=True,
            column_config={
                "sku": st.column_config.TextColumn("Kode SKU", required=True),
                "nama_produk": st.column_config.TextColumn("Nama Produk", required=True),
                "stok_saat_ini": st.column_config.NumberColumn("Stok Saat Ini (Unit)", min_value=0.0, step=1.0, required=True),
                "harga_beli": st.column_config.NumberColumn("Harga Beli / Modal (Rp)", min_value=0.0, step=500.0),
            },
        )

        if st.button("💾 Simpan Perubahan Stok Gudang", type="primary"):
            bersih_stok = edited_df.dropna(subset=["sku", "nama_produk"]).copy()
            bersih_stok["sku"] = bersih_stok["sku"].astype(str).str.strip().str.upper()
            bersih_stok["nama_produk"] = bersih_stok["nama_produk"].astype(str).str.strip()
            bersih_stok["stok_saat_ini"] = pd.to_numeric(bersih_stok["stok_saat_ini"], errors="coerce").fillna(0.0)
            bersih_stok["harga_beli"] = pd.to_numeric(bersih_stok["harga_beli"], errors="coerce").fillna(0.0)

            if bersih_stok.empty:
                st.warning("Tidak ada baris produk valid untuk disimpan.")
            else:
                upsert_stock_items(store_id, bersih_stok)
                st.success("✅ Stok fisik gudang berhasil diperbarui!")
                st.rerun()