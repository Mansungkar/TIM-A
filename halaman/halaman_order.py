import urllib.parse
import streamlit as st

from backend.ai_ollama import buat_draf_order_wa_ai
from backend.database import load_current_stock, load_sales_data
from backend.model_prediksi import hitung_rekomendasi_restock_semua
from backend.tampilan import tampilkan_banner, tampilkan_kpi


def _ambil_stok_terbaru(store_id: str):
    """Mengambil stok dari session_state jika ada edit aktif, atau dari database."""
    state_key = f"stok_draft_{store_id}"
    if state_key in st.session_state and not st.session_state[state_key].empty:
        return st.session_state[state_key].copy()
    return load_current_stock(store_id)


def render_order_page(user: dict):
    """Menampilkan halaman Rekap Kulakan & Pembuatan Pesan Order WhatsApp ke Supplier."""
    store_id = user["store_id"]
    store_name = user["store_name"]
    role = user["role"]
    lead_time = int(user.get("lead_time_days", 3))
    safety_factor = float(user.get("safety_factor", 1.5))
    wa_supplier = str(user.get("wa_supplier", "")).strip()
    ai_sharing = int(user.get("ai_data_sharing", 1))

    tampilkan_banner(
        badge=f"PENGADAAN & SUPPLIER • {store_name.upper()}",
        title="Order Kulakan WhatsApp Otomatis",
        subtitle="Susun daftar belanja barang kritis dan kirimkan pesan pemesanan siap kirim ke WhatsApp supplier dengan bantuan AI lokal.",
    )

    if role == "Kasir":
        st.warning(
            "🔒 **Akses Terbatas:** Peran **Kasir** tidak memiliki izin untuk membuat pesanan pembelian ke supplier. "
            "Silakan hubungi **Owner** atau **Admin Gudang**."
        )
        return

    df_sales = load_sales_data(store_id)
    df_stock = _ambil_stok_terbaru(store_id)

    if df_sales.empty or df_stock.empty:
        st.info(
            "📭 **Belum ada data transaksi atau stok.**\n\n"
            "Silakan unggah data transaksi terlebih dahulu di menu **📦 Input & Stok Gudang**."
        )
        return

    col_f1, col_f2 = st.columns([1.5, 2])
    with col_f1:
        horizon_hari = st.selectbox(
            "Kebutuhan Stok Untuk",
            options=[7, 14, 21, 28],
            index=1,
            format_func=lambda x: f"{x} Hari Ke Depan",
        )
    with col_f2:
        filter_status = st.multiselect(
            "Filter Prioritas Barang yang Dipesan",
            options=["KRITIS (Segera Order)", "PERLU RESTOCK"],
            default=["KRITIS (Segera Order)", "PERLU RESTOCK"],
        )

    df_rekom = hitung_rekomendasi_restock_semua(
        df_sales=df_sales,
        df_stock=df_stock,
        horizon_hari=horizon_hari,
        lead_time_days=lead_time,
        safety_factor=safety_factor,
    )

    df_order = df_rekom[
        (df_rekom["Status"].isin(filter_status)) & (df_rekom["Rekomendasi Restock"] > 0)
    ].copy()

    if df_order.empty:
        st.success("✅ **Semua stok barang dalam kondisi aman!** Tidak ada barang yang perlu dipesan saat ini.")
        return

    st.subheader("1️⃣ Sesuaikan Jumlah Pesanan (Bisa Diedit Sebelum Dikirim)")

    edited_order = st.data_editor(
        df_order[["SKU", "Nama Produk", "Status", "Stok Saat Ini", "Rekomendasi Restock", "Harga Beli"]],
        use_container_width=True,
        hide_index=True,
        disabled=["SKU", "Nama Produk", "Status", "Stok Saat Ini"],
        column_config={
            "Rekomendasi Restock": st.column_config.NumberColumn("Jumlah Order (Unit)", min_value=0, step=1),
            "Harga Beli": st.column_config.NumberColumn("Harga Modal (Rp)", format="Rp %d"),
        },
    )

    df_final_order = edited_order[edited_order["Rekomendasi Restock"] > 0].copy()

    # KPI Dinamis: otomatis menghitung ulang setelah user mengedit kuantitas di tabel
    total_item = len(df_final_order)
    total_unit = int(df_final_order["Rekomendasi Restock"].sum()) if not df_final_order.empty else 0
    total_tagihan = (
        float((df_final_order["Rekomendasi Restock"] * df_final_order["Harga Beli"]).sum())
        if not df_final_order.empty
        else 0.0
    )

    k1, k2, k3 = st.columns(3)
    with k1:
        tampilkan_kpi("Jenis Produk Dipesan", f"{total_item} SKU", "Aktual sesuai tabel", "blue")
    with k2:
        tampilkan_kpi("Total Kuantitas Belanja", f"{total_unit:,} Unit", f"Untuk {horizon_hari} hari", "amber")
    with k3:
        tampilkan_kpi("Estimasi Total Tagihan", f"Rp {total_tagihan:,.0f}", "Otomatis terhitung ulang", "green")

    if df_final_order.empty:
        st.warning("⚠️ Semua kuantitas order diatur ke `0`. Isi minimal 1 produk untuk membuat pesan WhatsApp.")
        return

    st.markdown("---")
    st.subheader("2️⃣ Buat & Kirim Pesan Order WhatsApp")

    col_btn1, col_btn2 = st.columns([1.5, 2.5])
    with col_btn1:
        if st.button("✨ Susun Draf Otomatis (AI Llama)", type="primary", use_container_width=True):
            with st.spinner("Menyusun draf pesan WhatsApp yang sopan..."):
                draf = buat_draf_order_wa_ai(
                    store_name=store_name,
                    df_order=df_final_order,
                    ai_data_sharing=ai_sharing,
                )
                st.session_state["draf_wa_aktif"] = draf

    if "draf_wa_aktif" not in st.session_state:
        st.session_state["draf_wa_aktif"] = buat_draf_order_wa_ai(
            store_name=store_name,
            df_order=df_final_order,
            ai_data_sharing=0,
        )

    pesan_wa = st.text_area(
        "Pratinjau & Edit Pesan WhatsApp:",
        value=st.session_state["draf_wa_aktif"],
        height=230,
    )

    nomor_tujuan = st.text_input(
        "Nomor WhatsApp Supplier (format 628xxx, tanpa spasi/tanda +):",
        value=wa_supplier,
        placeholder="contoh: 6281234567890",
    )

    pesan_bersih = pesan_wa.strip()
    pesan_encoded = urllib.parse.quote(pesan_bersih)
    if nomor_tujuan.strip():
        nomor_bersih = "".join(filter(str.isdigit, nomor_tujuan))
        if nomor_bersih.startswith("0"):
            nomor_bersih = "62" + nomor_bersih[1:]
        link_wa = f"https://wa.me/{nomor_bersih}?text={pesan_encoded}"
    else:
        link_wa = f"https://wa.me/?text={pesan_encoded}"

    st.link_button(
        label="📲 Buka WhatsApp & Kirim Pesanan Sekarang",
        url=link_wa,
        type="primary",
        disabled=not bool(pesan_bersih),
    )
