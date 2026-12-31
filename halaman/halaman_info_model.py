import pandas as pd
import streamlit as st

from backend.tampilan import tampilkan_banner


def render_info_model_page(user: dict):
    """Menampilkan halaman Model Card (Transparansi AI) dan Panduan Pengguna StokPintar UMKM."""
    store_name = user["store_name"]

    tampilkan_banner(
        badge=f"DOKUMENTASI & EDUKASI SISTEM • {store_name.upper()}",
        title="Model Card & Panduan Pengguna",
        subtitle="Transparansi cara kerja algoritma peramalan AI, rumus logistik pengadaan, dan panduan operasional harian untuk Owner maupun Kasir.",
    )

    tab_mc, tab_panduan = st.tabs(
        ["🧠 Model Card (Transparansi AI)", "📖 Panduan Pengguna & Rumus Stok"]
    )

    # =========================================================
    # TAB 1: MODEL CARD (ETIKA, ARSITEKTUR & BATASAN AI)
    # =========================================================
    with tab_mc:
        st.subheader("1. Informasi Umum & Tujuan Penggunaan")
        col1, col2 = st.columns(2)
        with col1:
            with st.container(border=True):
                st.markdown("**🎯 Kegunaan Utama (Intended Use)**")
                st.markdown(
                    "- Membantu pemilik UMKM memperkirakan kebutuhan stok harian/mingguan.\n"
                    "- Memberikan rekomendasi kuantitas kulakan (*restock*) dan titik pemesanan ulang (*Reorder Point*).\n"
                    "- Menyusun draf pesanan WhatsApp ke supplier secara cepat."
                )
        with col2:
            with st.container(border=True):
                st.markdown("**⚠️ Batasan & Larangan Penggunaan**")
                st.markdown(
                    "- **Bukan pengganti audit akuntansi/pajak** resmi perusahaan.\n"
                    "- Tidak dirancang untuk memprediksi lonjakan tak terduga akibat bencana alam, larangan impor, atau perubahan harga ekstrem.\n"
                    "- Keputusan akhir belanja tetap berada di tangan pemilik toko."
                )

        st.markdown("---")
        st.subheader("2. Arsitektur 5 Algoritma Peramalan")
        st.caption("Sistem otomatis mengevaluasi seluruh algoritma menggunakan pembagian data berbasis waktu (*time-based split*) dan memilih model dengan galat terkecil.")

        df_algo = pd.DataFrame([
            {
                "Algoritma": "Moving Average (Baseline)",
                "Karakteristik Data": "Penjualan harian stabil tanpa tren tajam",
                "Kelebihan": "Sederhana, tahan terhadap fluktuasi acak sesaat",
                "Keterbatasan": "Lambat merespons lonjakan promo atau hari raya",
            },
            {
                "Algoritma": "Seasonal Naive (Baseline)",
                "Karakteristik Data": "Pola berulang mingguan (ramai akhir pekan)",
                "Kelebihan": "Menangkap ritme hari kerja vs akhir pekan secara langsung",
                "Keterbatasan": "Menganggap penjualan minggu depan sama persis minggu lalu",
            },
            {
                "Algoritma": "SARIMA",
                "Karakteristik Data": "Deret waktu dengan tren & musiman teratur (≥ 6 bulan)",
                "Kelebihan": "Kuat memodelkan autokorelasi & siklus musiman",
                "Keterbatasan": "Membutuhkan riwayat data cukup panjang agar stabil",
            },
            {
                "Algoritma": "XGBoost Regressor",
                "Karakteristik Data": "Dipengaruhi fitur kalender, harga, promo, libur & cuaca",
                "Kelebihan": "Akurasi tinggi pada pola non-linier & efek promosi",
                "Keterbatasan": "Butuh minimal ~25 hari transaksi per SKU",
            },
            {
                "Algoritma": "Croston Method",
                "Karakteristik Data": "Produk Intermittent (sering 0 penjualan / slow-moving)",
                "Kelebihan": "Memisahkan interval jeda beli dan ukuran permintaan",
                "Keterbatasan": "Tidak memodelkan tren naik-turun musiman yang tajam",
            },
        ])
        st.dataframe(df_algo, use_container_width=True, hide_index=True)

        st.markdown("---")
        st.subheader("3. Cara Membaca Metrik Evaluasi & Risiko Bias")
        m1, m2, m3 = st.columns(3)
        with m1:
            with st.container(border=True):
                st.markdown("**📉 WAPE (Metrik Utama)**")
                st.write(
                    "*Weighted Absolute Percentage Error* mengukur total selisih prediksi dibagi total penjualan aktual. "
                    "Tahan terhadap hari dengan penjualan `0`."
                )
        with m2:
            with st.container(border=True):
                st.markdown("**📊 MAPE (%)**")
                st.write(
                    "Rata-rata persentase kesalahan per hari. Efektif untuk barang *fast-moving* yang selalu laku setiap hari."
                )
        with m3:
            with st.container(border=True):
                st.markdown("**📏 RMSE (Unit)**")
                st.write(
                    "*Root Mean Squared Error* memberi penalti lebih besar pada kesalahan prediksi yang meleset jauh."
                )

        st.info(
            "💡 **Catatan Risiko Data (*Cold Start* & Histori Pendek):** Produk baru yang belum memiliki riwayat transaksi "
            "cukup (di bawah 14–30 hari) akan diarahkan ke metode *baseline* sederhana sampai data historisnya terkumpul."
        )

    # =========================================================
    # TAB 2: PANDUAN PENGGUNA & RUMUS PERSEDIAAN
    # =========================================================
    with tab_panduan:
        st.subheader("1. Panduan Alur Kerja Berdasarkan Peran")
        p1, p2 = st.columns(2)
        with p1:
            with st.container(border=True):
                st.markdown("**👑 Peran Owner / Admin Gudang**")
                st.markdown(
                    "1. Buka **📦 Input & Stok Gudang** $\\rightarrow$ unggah file CSV/Excel riwayat penjualan (atau gunakan Template CSV).\n"
                    "2. Perbarui jumlah **Stok Fisik** dan **Harga Beli** tiap produk.\n"
                    "3. Buka **📈 Peramalan & Evaluasi** untuk melihat tren permintaan 7–28 hari ke depan.\n"
                    "4. Buka **🛒 Order WhatsApp** untuk memeriksa barang kritis dan kirim pesan kulakan otomatis ke supplier.\n"
                    "5. Atur *Lead Time* pengiriman dan privasi AI di menu **⚙️ Pengaturan & Tim**."
                )
        with p2:
            with st.container(border=True):
                st.markdown("**🧾 Peran Kasir**")
                st.markdown(
                    "1. Login menggunakan akun **Kasir** yang didaftarkan oleh Owner.\n"
                    "2. Pantau status barang **🚨 Kritis** di halaman **🏠 Beranda**.\n"
                    "3. Buka **📦 Input & Stok Gudang** $\\rightarrow$ tab **Kelola Stok Fisik Gudang** untuk memperbarui sisa stok barang di rak.\n"
                    "4. Akses ke pengunggahan data massal, pengaturan toko, dan pengiriman PO ke supplier dikunci otomatis demi keamanan operasional."
                )

        st.markdown("---")
        st.subheader("2. Rumus Perhitungan Rekomendasi Restock")
        st.markdown(
            "Agar toko tidak kehabisan barang saat menunggu pengiriman (*stockout*) namun tidak menumpuk modal (*overstock*), "
            "sistem menghitung kebutuhan belanja dengan rumus berikut:"
        )

        st.latex(r"\text{Safety Stock} = Z \times \sigma_{\text{harian}} \times \sqrt{\text{Lead Time}}")
        st.latex(r"\text{Reorder Point (ROP)} = (\text{Rata-rata Penjualan Harian} \times \text{Lead Time}) + \text{Safety Stock}")
        st.latex(r"\text{Rekomendasi Order} = \max\Big(0,\; \text{Prediksi Horizon} + \text{Safety Stock} - \text{Stok Saat Ini}\Big)")

        with st.expander("📌 Lihat Contoh Perhitungan Nyata (Studi Kasus Toko Kelontong)"):
            st.markdown(
                "- **Produk:** Kopi Arabika 1kg | **Rata-rata laku:** 10 unit/hari | **Simpangan baku ($\\sigma$):** 3 unit\n"
                "- **Lead Time Supplier:** 4 hari | **Faktor Keamanan ($Z$):** 1.5 | **Stok di Rak:** 25 unit\n"
                "- **Safety Stock:** $1.5 \\times 3 \\times \\sqrt{4} = 9\\text{ unit}$\n"
                "- **Titik Order Ulang (ROP):** $(10 \\times 4) + 9 = 49\\text{ unit}$ (Karena stok 25 < 49, status otomatis **🚨 KRITIS**)\n"
                "- **Rekomendasi Belanja (untuk 14 hari):** $(140 + 9) - 25 = \\mathbf{124\\text{ unit}}$."
            )
