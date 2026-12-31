import streamlit as st

from backend.database import load_current_stock, load_sales_data
from backend.evaluasi_model import simulasi_dampak_bisnis
from backend.model_prediksi import hitung_rekomendasi_restock_semua
from backend.olah_data import ekspor_laporan_excel
from backend.tampilan import tampilkan_banner, tampilkan_kpi


def render_dashboard_page(user: dict):
    """Menampilkan halaman Ringkasan Bisnis, KPI Inventaris, dan Filter Peringatan Stok Kritis."""
    store_id = user["store_id"]
    store_name = user["store_name"]
    lead_time = int(user.get("lead_time_days", 3))
    safety_factor = float(user.get("safety_factor", 1.5))

    tampilkan_banner(
        badge=f"RINGKASAN OPERASIONAL • {store_name.upper()}",
        title="Dasbor Pemantauan Inventaris",
        subtitle="Pantau kesehatan stok gudang, filter cepat barang kritis, dan dampak efisiensi biaya kulakan secara real-time.",
    )

    df_sales = load_sales_data(store_id)
    df_stock = load_current_stock(store_id)

    if df_sales.empty or df_stock.empty:
        st.info(
            "📭 **Belum ada data transaksi atau stok untuk toko ini.**\n\n"
            "Silakan buka menu **📦 Input & Stok Gudang** (klik **☰** di kiri atas atau tab **📦 Stok** di bawah) untuk mengunggah file CSV/Excel penjualan."
        )
        return

    col_opt1, col_opt2 = st.columns([1.6, 2.4])
    with col_opt1:
        horizon_hari = st.selectbox(
            "Periode Proyeksi Kebutuhan",
            options=[7, 14, 21, 28],
            index=1,
            format_func=lambda x: f"{x} Hari Ke Depan",
        )

    with st.spinner("Menghitung proyeksi stok dan rekomendasi kulakan seluruh produk..."):
        df_rekom = hitung_rekomendasi_restock_semua(
            df_sales=df_sales,
            df_stock=df_stock,
            horizon_hari=horizon_hari,
            lead_time_days=lead_time,
            safety_factor=safety_factor,
        )

    if df_rekom.empty:
        st.warning("Data histori belum cukup untuk menghasilkan perhitungan rekomendasi.")
        return

    total_sku = len(df_rekom)
    jml_kritis = int((df_rekom["Status"] == "KRITIS (Segera Order)").sum())
    jml_restock = int((df_rekom["Status"] == "PERLU RESTOCK").sum())
    jml_aman = int((df_rekom["Status"] == "AMAN").sum())
    total_biaya = float(df_rekom["Estimasi Biaya (Rp)"].sum())

    # 4 Kartu KPI Sejajar
    k1, k2, k3, k4 = st.columns(4)
    with k1:
        tampilkan_kpi(
            label="Total SKU Dipantau",
            value=f"{total_sku} Produk",
            subtitle="Aktif di gudang toko",
            variant="blue",
        )
    with k2:
        tampilkan_kpi(
            label="Stok Kritis (Segera Order)",
            value=f"{jml_kritis} SKU",
            subtitle=f"Habis ≤ {lead_time} hari lead time",
            variant="red" if jml_kritis > 0 else "green",
            sub_color="#DC2626" if jml_kritis > 0 else "#16A34A",
        )
    with k3:
        tampilkan_kpi(
            label="Perlu Restock Terjadwal",
            value=f"{jml_restock} SKU",
            subtitle=f"Untuk kebutuhan {horizon_hari} hari",
            variant="amber" if jml_restock > 0 else "green",
            sub_color="#D97706" if jml_restock > 0 else "#16A34A",
        )
    with k4:
        tampilkan_kpi(
            label="Estimasi Anggaran Kulakan",
            value=f"Rp {total_biaya:,.0f}",
            subtitle="Total rekomendasi belanja",
            variant="green",
        )

    st.markdown("---")

    # Header & Tombol Unduh Excel
    col_head, col_dl = st.columns([3, 1])
    with col_head:
        st.subheader("🚨 Daftar Prioritas Stok & Rekomendasi Belanja")
    with col_dl:
        excel_bytes = ekspor_laporan_excel(df_rekom)
        st.download_button(
            label="📥 Unduh Laporan (.xlsx)",
            data=excel_bytes,
            file_name=f"Rekomendasi_Restock_{store_name.replace(' ', '_')}.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            use_container_width=True,
        )

    # Baris Filter Status Pil Cepat + Pencarian Produk (Ala StockPredict)
    if "filter_status_dash" not in st.session_state:
        st.session_state["filter_status_dash"] = "Semua"

    f1, f2, f3, f4, f_search = st.columns([1.1, 1.2, 1.4, 1.1, 2.2])
    opsi_filter = [
        ("Semua", f"Semua ({total_sku})"),
        ("KRITIS (Segera Order)", f"🔴 Kritis ({jml_kritis})"),
        ("PERLU RESTOCK", f"🟡 Restock ({jml_restock})"),
        ("AMAN", f"🟢 Aman ({jml_aman})"),
    ]
    for col_btn, (kode_status, label_btn) in zip([f1, f2, f3, f4], opsi_filter):
        with col_btn:
            if st.button(
                label_btn,
                key=f"btn_filter_{kode_status}",
                type="primary" if st.session_state["filter_status_dash"] == kode_status else "secondary",
                use_container_width=True,
            ):
                st.session_state["filter_status_dash"] = kode_status
                st.rerun()

    with f_search:
        kata_cari = st.text_input(
            "Cari SKU / Produk",
            placeholder="🔍 Cari nama produk atau SKU...",
            label_visibility="collapsed",
        )

    # Terapkan Filter ke Tabel
    df_tampil = df_rekom.copy()
    if st.session_state["filter_status_dash"] != "Semua":
        df_tampil = df_tampil[df_tampil["Status"] == st.session_state["filter_status_dash"]]
    if kata_cari.strip():
        q = kata_cari.strip().lower()
        df_tampil = df_tampil[
            df_tampil["Nama Produk"].str.lower().str.contains(q, na=False)
            | df_tampil["SKU"].str.lower().str.contains(q, na=False)
        ]

    st.dataframe(
        df_tampil,
        use_container_width=True,
        hide_index=True,
        column_config={
            "Estimasi Biaya (Rp)": st.column_config.NumberColumn(format="Rp %d"),
            "Harga Beli": st.column_config.NumberColumn(format="Rp %d"),
        },
    )

    st.markdown("---")

    st.subheader("📊 Simulasi Dampak Bisnis (28 Hari Terakhir: Konvensional vs StokPintar)")
    st.caption(
        "Membandingkan cara kulakan rata-rata manual dengan metode prediksi + stok pengaman dinamis pada produk dengan histori ≥ 35 hari."
    )

    dampak = simulasi_dampak_bisnis(
        df_sales=df_sales,
        df_stock=df_stock,
        lead_time_days=lead_time,
        safety_factor=safety_factor,
    )

    if dampak["produk_dianalisis"] > 0:
        b1, b2, b3 = st.columns(3)
        with b1:
            selisih_so = dampak["stockout_sebelum"] - dampak["stockout_sesudah"]
            tampilkan_kpi(
                label="Kejadian Stok Kosong (Stockout)",
                value=f"{dampak['stockout_sesudah']} Kali",
                subtitle=f"Sebelumnya: {dampak['stockout_sebelum']} kali (Turun {selisih_so}x)",
                variant="green" if selisih_so >= 0 else "amber",
                sub_color="#16A34A",
            )
        with b2:
            tampilkan_kpi(
                label="Nilai Stok Berlebih (Overstock)",
                value=f"Rp {dampak['overstock_rp_sesudah']:,.0f}",
                subtitle=f"Sebelumnya: Rp {dampak['overstock_rp_sebelum']:,.0f}",
                variant="blue",
            )
        with b3:
            tampilkan_kpi(
                label="Produk Teruji Backtest",
                value=f"{dampak['produk_dianalisis']} SKU",
                subtitle="Evaluasi kronologis 28 hari",
                variant="blue",
            )
    else:
        st.info("Unggah histori transaksi minimal 35 hari untuk melihat simulasi perbandingan dampak bisnis sebelum vs sesudah.")
