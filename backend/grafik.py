from typing import Dict, Optional

import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots


def buat_grafik_prediksi(
    df_histori: pd.DataFrame,
    df_forecast: pd.DataFrame,
    nama_produk: str,
    model_dipakai: str,
    hari_histori_tampil: int = 90,
    safety_stock_harian: Optional[float] = None,
) -> go.Figure:
    """
    Membuat grafik interaktif bergaya IHSG / Market Terminal dengan:
    1. Kurva utama hijau/merah (otomatis mendeteksi apakah tren sedang naik atau turun)
    2. Garis acuan baseline (titik buka periode) & garis Safety Stock harian
    3. Garis proyeksi masa depan + pita Tingkat Kepercayaan 95% (Confidence Interval)
    4. Sub-panel histogram volume harian (hijau = naik dari hari sebelumnya, merah = turun)
    5. Tombol filter rentang waktu cepat (7H, 14H, 1B, 3B, Semua)
    """
    hist = df_histori.tail(hari_histori_tampil).copy().reset_index(drop=True)

    # Tentukan warna tren IHSG (Hijau jika nilai akhir >= nilai awal periode, Merah jika turun)
    nilai_awal = float(hist["terjual"].iloc[0]) if not hist.empty else 0.0
    nilai_akhir = float(hist["terjual"].iloc[-1]) if not hist.empty else 0.0
    sedang_naik = nilai_akhir >= nilai_awal

    warna_utama = "#16A34A" if sedang_naik else "#DC2626"
    warna_area = "rgba(22, 163, 74, 0.14)" if sedang_naik else "rgba(220, 38, 38, 0.14)"

    # Hitung perubahan harian untuk warna batang volume di panel bawah
    perubahan_harian = hist["terjual"].diff().fillna(0.0)
    warna_batang = [
        "rgba(22, 163, 74, 0.65)" if delta >= 0 else "rgba(220, 38, 38, 0.65)"
        for delta in perubahan_harian
    ]

    # Buat 2 baris subplot: Atas (75%) = Kurva Tren & Prediksi, Bawah (25%) = Batang Pergerakan Harian
    fig = make_subplots(
        rows=2,
        cols=1,
        shared_xaxes=True,
        vertical_spacing=0.04,
        row_heights=[0.75, 0.25],
    )

    # 1. Kurva Utama Penjualan Aktual (Gaya IHSG Area Line)
    fig.add_trace(
        go.Scatter(
            x=hist["tanggal"],
            y=hist["terjual"],
            mode="lines",
            name="Aktual Penjualan",
            line=dict(color=warna_utama, width=2.3, shape="spline", smoothing=0.35),
            fill="tozeroy",
            fillcolor=warna_area,
            hovertemplate="<b>%{x|%d %b %Y}</b><br>Terjual: <b>%{y:.1f} unit</b><extra></extra>",
        ),
        row=1,
        col=1,
    )

    # 2. Garis Acuan Pembukaan Periode (Seperti garis Previous Close di IHSG)
    fig.add_hline(
        y=nilai_awal,
        line_dash="dot",
        line_color="#64748B",
        line_width=1.2,
        annotation_text=f"Acuan Awal: {nilai_awal:.1f}",
        annotation_position="top left",
        annotation_font=dict(size=11, color="#475569"),
        row=1,
        col=1,
    )

    # Garis Ambang Safety Stock Harian (Ala StockPredict Market View)
    if safety_stock_harian is not None and safety_stock_harian > 0:
        fig.add_hline(
            y=safety_stock_harian,
            line_dash="dashdot",
            line_color="#D97706",
            line_width=1.4,
            annotation_text=f"Batas Aman Harian: {safety_stock_harian:.1f} unit",
            annotation_position="bottom left",
            annotation_font=dict(size=11, color="#B45309"),
            row=1,
            col=1,
        )

    # 3. Proyeksi Masa Depan + Pita Confidence Interval 95%
    if not df_forecast.empty:
        titik_sambung = pd.DataFrame({
            "tanggal": [hist["tanggal"].iloc[-1]],
            "prediksi": [hist["terjual"].iloc[-1]],
            "batas_bawah": [hist["terjual"].iloc[-1]],
            "batas_atas": [hist["terjual"].iloc[-1]],
        })
        fc_plot = pd.concat([titik_sambung, df_forecast], ignore_index=True)

        # Pita Confidence Interval 95%
        fig.add_trace(
            go.Scatter(
                x=fc_plot["tanggal"],
                y=fc_plot["batas_atas"],
                mode="lines",
                line=dict(width=0),
                showlegend=False,
                hoverinfo="skip",
            ),
            row=1,
            col=1,
        )
        fig.add_trace(
            go.Scatter(
                x=fc_plot["tanggal"],
                y=fc_plot["batas_bawah"],
                mode="lines",
                line=dict(width=0),
                fill="tonexty",
                fillcolor="rgba(37, 99, 235, 0.16)",
                name="Confidence Interval 95%",
                hovertemplate="Batas Bawah: %{y:.1f} unit<extra></extra>",
            ),
            row=1,
            col=1,
        )

        # Garis Prediksi Utama (Biru Kontras)
        fig.add_trace(
            go.Scatter(
                x=fc_plot["tanggal"],
                y=fc_plot["prediksi"],
                mode="lines+markers",
                name=f"Proyeksi ({model_dipakai.split(' (')[0]})",
                line=dict(color="#2563EB", width=2.6, dash="dash"),
                marker=dict(size=5, color="#1D4ED8"),
                hovertemplate="<b>%{x|%d %b %Y}</b><br>Prediksi: <b>%{y:.1f} unit</b><extra></extra>",
            ),
            row=1,
            col=1,
        )

    # 4. Panel Bawah: Histogram Volume Transaksi Harian (Hijau/Merah)
    fig.add_trace(
        go.Bar(
            x=hist["tanggal"],
            y=hist["terjual"],
            name="Volume Harian",
            marker_color=warna_batang,
            showlegend=False,
            hovertemplate="Volume: %{y:.1f} unit<extra></extra>",
        ),
        row=2,
        col=1,
    )

    # Hitung persentase perubahan periode untuk judul ala ticker saham
    persen_ubah = ((nilai_akhir - nilai_awal) / nilai_awal * 100.0) if nilai_awal > 0 else 0.0
    tanda = "+" if persen_ubah >= 0 else ""
    warna_teks_status = "#16A34A" if persen_ubah >= 0 else "#DC2626"

    fig.update_layout(
        title=dict(
            text=(
                f"<b>{nama_produk}</b>  "
                f"<span style='color:{warna_teks_status}; font-size:14px;'>"
                f"{nilai_akhir:.1f} unit ({tanda}{persen_ubah:.1f}%)</span>"
            ),
            font=dict(size=16, color="#0F172A"),
        ),
        hovermode="x unified",
        template="plotly_white",
        paper_bgcolor="#FFFFFF",
        plot_bgcolor="#FFFFFF",
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
        margin=dict(l=15, r=20, t=70, b=20),
        height=470,
        xaxis=dict(
            rangeselector=dict(
                buttons=list([
                    dict(count=7, label="7H", step="day", stepmode="backward"),
                    dict(count=14, label="14H", step="day", stepmode="backward"),
                    dict(count=1, label="1B", step="month", stepmode="backward"),
                    dict(count=3, label="3B", step="month", stepmode="backward"),
                    dict(step="all", label="Semua"),
                ]),
                bgcolor="#F1F5F9",
                activecolor="#2563EB",
                font=dict(size=11, color="#0F172A"),
            ),
            showspikes=True,
            spikemode="across",
            spikesnap="cursor",
            spikecolor="#94A3B8",
            spikethickness=1,
        ),
        xaxis2=dict(
            showspikes=True,
            spikemode="across",
            spikecolor="#94A3B8",
            spikethickness=1,
        ),
    )

    # Sumbu Y dipindah ke kanan persis seperti terminal pasar/IHSG
    fig.update_yaxes(title_text="Unit", side="right", gridcolor="#F1F5F9", row=1, col=1)
    fig.update_yaxes(title_text="Vol", side="right", showgrid=False, row=2, col=1)

    return fig


def buat_grafik_feature_importance(importances: Dict[str, float]) -> go.Figure:
    """
    Membuat grafik batang horizontal untuk Explainability model XGBoost
    (menunjukkan fitur lag/kalender mana yang paling memengaruhi prediksi).
    """
    if not importances:
        return go.Figure()

    label_ramah = {
        "lag_1": "Penjualan 1 Hari Lalu (Lag-1)",
        "lag_2": "Penjualan 2 Hari Lalu (Lag-2)",
        "lag_3": "Penjualan 3 Hari Lalu (Lag-3)",
        "lag_7": "Penjualan 1 Minggu Lalu (Lag-7)",
        "lag_14": "Penjualan 2 Minggu Lalu (Lag-14)",
        "roll_mean_7": "Rata-rata 7 Hari Terakhir",
        "roll_std_7": "Fluktuasi 7 Hari Terakhir",
        "roll_mean_14": "Rata-rata 14 Hari Terakhir",
        "dayofweek": "Hari dalam Seminggu",
        "day": "Tanggal dalam Bulan",
        "is_weekend": "Akhir Pekan (Sabtu/Minggu)",
    }

    items = list(importances.items())[:8]
    items.reverse()

    fitur_labels = [label_ramah.get(k, k) for k, _ in items]
    skor_persen = [round(v * 100, 1) for _, v in items]

    fig = go.Figure(
        go.Bar(
            x=skor_persen,
            y=fitur_labels,
            orientation="h",
            marker=dict(
                color=skor_persen,
                colorscale=[[0, "#60A5FA"], [1, "#1D4ED8"]],
            ),
            text=[f" {s}%" for s in skor_persen],
            textposition="outside",
            textfont=dict(color="#0F172A", weight="bold"),
        )
    )

    fig.update_layout(
        title=dict(
            text="Faktor Penggerak Prediksi (Explainability)",
            font=dict(size=15, color="#0F172A"),
        ),
        xaxis_title="Kontribusi Pengaruh (%)",
        yaxis_title="",
        template="plotly_white",
        paper_bgcolor="#FFFFFF",
        plot_bgcolor="#FFFFFF",
        xaxis=dict(gridcolor="#F1F5F9", range=[0, max(skor_persen) * 1.18 if skor_persen else 100]),
        margin=dict(l=20, r=40, t=50, b=20),
        height=350,
    )
    return fig
