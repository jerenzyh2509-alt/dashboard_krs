import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

st.set_page_config(page_title="Dashboard KRS Informatika 2022–2024", layout="wide", initial_sidebar_state="expanded")

import os
# pakai file anonim (aman untuk GitHub); kalau tidak ada, pakai file asli di komputer sendiri
FILE = "data_krs_anonim.xlsx" if os.path.exists("data_krs_anonim.xlsx") else "Rekap Pengisian KRS Informatika 2022-2024.xlsx"
JAM, IPS, IPK, SKS = "Jam Kuliah per Minggu", "IPS Semester Sebelumnya", "IPK Awal", "SKS Diambil"
C_ANG = {"2022": "#E76F51", "2023": "#2A9D8F", "2024": "#6C7BFF"}
C_SEM = {"Gasal": "#5B8DEF", "Genap": "#F2A33A"}

st.markdown("""
<style>
.block-container{padding-top:1.5rem;max-width:1300px}
div[data-testid="stMetric"]{background:rgba(120,140,180,.12);border:1px solid rgba(120,140,180,.3);border-radius:14px;padding:14px 18px}
div[data-testid="stMetricValue"]{font-size:2.2rem}
.tanya{font-size:1.25rem;opacity:.75;margin:.2rem 0 .6rem}
.jawab{font-size:1.6rem;font-weight:700;border-left:8px solid #2A9D8F;background:rgba(42,157,143,.14);padding:14px 18px;border-radius:10px;margin:.4rem 0 1rem}
.kartu{border-radius:12px;padding:14px 16px;height:100%;font-size:1.15rem;line-height:1.45}
.kartu b{display:block;font-size:1.2rem;margin-bottom:6px}
.ctx{background:rgba(91,141,239,.16);border:1px solid #5B8DEF}
.cfl{background:rgba(242,163,58,.18);border:1px solid #F2A33A}
.res{background:rgba(42,157,143,.18);border:1px solid #2A9D8F}
.rek{border-radius:12px;padding:16px 22px;background:rgba(155,110,230,.15);border:1px solid #9B6EE6;font-size:1.1rem;line-height:1.55;margin-top:1.2rem}
.rek b{font-size:1.25rem}
.rek ul{margin:.3rem 0 0 1.1rem}
.rek p{margin:.4rem 0}
button[data-baseweb="tab"] p{font-size:1.1rem;font-weight:600}
</style>""", unsafe_allow_html=True)


@st.cache_data
def load():
    d = pd.read_excel(FILE, sheet_name="PBI Fakta KRS")
    d = d[d["Data Valid"] == "Ya"].copy()
    d["Sem"] = d["Semester"].str.split().str[0]
    d["Angkatan"] = d["Angkatan"].astype(str)
    d[JAM] = d[SKS] * 45 / 60   # jam kuliah per minggu = SKS x 45 menit / 60 (1 SKS = 45 menit tatap muka per minggu)
    return d.drop(columns=["NIM", "Nama"], errors="ignore")  # anonimisasi


raw = load()
# ---------- Filter (panel kiri) ----------
st.sidebar.header("Filter")
angk = st.sidebar.multiselect("Angkatan", sorted(raw["Angkatan"].unique()), default=sorted(raw["Angkatan"].unique()))
sem = st.sidebar.multiselect("Semester", ["Gasal", "Genap"], default=["Gasal", "Genap"])
bersih = st.sidebar.checkbox("Buang data tidak wajar", value=False,
                             help="Mati (bawaan): memakai semua data valid apa adanya. Nyala: membuang baris IPS = 0 dan baris SKS diambil > Max SKS.")
base = raw[(raw[IPS] > 0) & ~(raw[SKS] > raw["Max SKS"])] if bersih else raw   # dasar untuk teks jawaban
d = base[base["Angkatan"].isin(angk) & base["Sem"].isin(sem)]                  # data untuk grafik (ikut filter)
st.sidebar.caption(f"{len(raw) - len(base)} baris tidak wajar dibuang." if bersih else "Semua data valid dipakai (termasuk baris tidak wajar).")
st.sidebar.caption("Filter mengubah grafik dan angka di atas. Teks jawaban tetap membandingkan semua angkatan.")
if d.empty:
    st.warning("Tidak ada data untuk filter ini. Pilih minimal satu angkatan dan satu semester.")
    st.stop()


def f(x, n=2):
    return f"{x:.{n}f}".replace(".", ",")


def rekomendasi(analisis, saran):
    li = "".join(f"<li>{x}</li>" for x in saran)
    st.markdown(f'<div class="rek"><b>💡 Analisis & Rekomendasi</b><p>{analisis}</p><ul>{li}</ul></div>', unsafe_allow_html=True)


def tanya(t):
    st.markdown(f'<div class="tanya">❓ {t}</div>', unsafe_allow_html=True)


def jawab(t):
    st.markdown(f'<div class="jawab">{t}</div>', unsafe_allow_html=True)


def ccr(c, k, r):
    for col, (cls, j, isi) in zip(st.columns(3), [("ctx", "Context", c), ("cfl", "Conflict", k), ("res", "Resolution", r)]):
        col.markdown(f'<div class="kartu {cls}"><b>{j}</b>{isi}</div>', unsafe_allow_html=True)


def tampil(fig, h=420, top=85):
    fig.update_layout(height=h, font_size=16, margin=dict(t=top, b=20, l=10, r=10),
                      legend=dict(orientation="h", y=-0.2, title_text=""), title_font_size=20)
    st.plotly_chart(fig, use_container_width=True)


# ---------- angka yang dipakai di teks ----------
mj = base.groupby("Angkatan")[[JAM, SKS]].mean()
lo = mj[JAM].idxmin()                                   # angkatan dengan jam paling sedikit
hi = [a for a in mj.index if a != lo]
jam_hi = f"{f(mj.loc[hi, JAM].min(), 1)}–{f(mj.loc[hi, JAM].max(), 1)}"   # mis. 15,9–16,4
jam_lo = f(mj.loc[lo, JAM], 1)                                                  # mis. 7,6
pv = base.groupby(["Angkatan", "Sem"])[[IPS, IPK]].mean().unstack()
naik = [a for a in pv.index if pv[(IPS, "Genap")][a] > pv[(IPS, "Gasal")][a]]
turun = [a for a in pv.index if a not in naik]
xc = base.dropna(subset=[IPS, JAM])      # untuk teks & korelasi
xf = d.dropna(subset=[IPS, JAM])         # untuk scatter (ikut filter)
cor = pd.DataFrame([{"Angkatan": a, "n": len(g), "r": g[IPS].corr(g[JAM])} for a, g in xc.groupby("Angkatan")]).set_index("Angkatan")
besar = cor[cor["n"] >= 40].index.tolist()
kecil = cor[cor["n"] < 40].index.tolist()
pct_berat = (base[SKS] >= 19).mean() * 100
pct_ips_rendah = (base[IPS] < 3).mean() * 100
n_risiko = int(((base[IPS] < 2) & (base[SKS] >= 19)).sum())
def kategori(r):
    """Skala interpretasi koefisien korelasi (pedoman yang umum dipakai, mis. Sugiyono)."""
    r = abs(r)
    return "sangat lemah" if r < 0.2 else "lemah" if r < 0.4 else "sedang" if r < 0.6 else "kuat" if r < 0.8 else "sangat kuat"


if besar:
    _k1, _k2 = kategori(cor.loc[besar, "r"].abs().min()), kategori(cor.loc[besar, "r"].abs().max())
    kat_besar = _k1 if _k1 == _k2 else f"{_k1} hingga {_k2}"
else:
    kat_besar = "—"
r_txt = ", ".join(f"{a_} (r = {f(cor.loc[a_, 'r'])})" for a_ in besar)

# ---------- judul + 3 angka utama ----------
st.title("Dashboard Jam Kuliah vs IPS/IPK — Informatika 2022–2024")
st.caption(f"Rekap KRS Gasal & Genap 2025/2026 · {len(d)} baris data (tanpa NIM/nama) · jam kuliah per minggu = SKS × 45 menit ÷ 60")
k = st.columns(3)
k[0].metric("Rata-rata jam kuliah / minggu", f(d[JAM].mean(), 1))
k[1].metric("Rata-rata SKS diambil", f(d[SKS].mean(), 1))
k[2].metric("Rata-rata IPK awal", f(d[IPK].mean()))

tabs = st.tabs(["Ringkasan", "1 · Jam Kuliah", "2 · IPS & IPK", "3 · Hubungan IPS–Jam"])

# ================= RINGKASAN =================
with tabs[0]:
    st.subheader("Jawaban singkat 3 pertanyaan analitik")
    a, b, c = st.columns(3)
    a.markdown(f'<div class="kartu ctx"><b>1 · Jam kuliah</b>Angkatan {" & ".join(hi)} ≈ {jam_hi} jam/minggu, '
               f'angkatan {lo} hanya ≈ {jam_lo} jam.</div>', unsafe_allow_html=True)
    b.markdown(f'<div class="kartu cfl"><b>2 · IPS & IPK</b>IPS naik di angkatan {", ".join(naik)}, turun di angkatan '
               f'{", ".join(turun) or "—"}. IPK naik di semua angkatan.</div>', unsafe_allow_html=True)
    c.markdown(f'<div class="kartu res"><b>3 · Hubungan</b>Di angkatan {" & ".join(besar)}, makin tinggi IPS '
               f'makin banyak jam kuliah diambil.</div>', unsafe_allow_html=True)
    rekomendasi("Gambaran umum: beban kuliah angkatan " + " & ".join(hi) + f" jauh lebih tinggi daripada angkatan {lo}, dan IPS angkatan {', '.join(turun) or '—'} menurun.",
                [f"Prodi menelusuri kenapa angkatan {lo} hanya mengambil ±{jam_lo} jam/minggu (sisa mata kuliah, tugas akhir, atau cuti).",
                 f"Dosen wali mendampingi angkatan {', '.join(turun) or '—'} yang IPS-nya turun dan mahasiswa ber-IPS di bawah 3,0.",
                 "Gunakan IPS semester sebelumnya sebagai salah satu bahan saran jumlah SKS saat KRS."])

# ================= 1. JAM KULIAH =================
with tabs[1]:
    tanya("Bagaimana perbandingan rata-rata jam kuliah per minggu antar angkatan 2022, 2023, dan 2024?")
    jawab(f"Angkatan {' & '.join(hi)} ≈ {jam_hi} jam/minggu, angkatan {lo} hanya ≈ {jam_lo} jam.")
    a, b = st.columns(2)
    with a:   # diagram batang
        g = d.groupby("Angkatan", as_index=False)[JAM].mean()
        fig = px.bar(g, x="Angkatan", y=JAM, color="Angkatan", color_discrete_map=C_ANG, text_auto=".1f",
                     title="Rata-rata jam kuliah per minggu tiap angkatan<br><sup>Makin tinggi batang = makin banyak jam kuliah yang diambil</sup>")
        fig.update_layout(showlegend=False)
        fig.update_traces(textfont_size=22, textfont_color="white", textposition="inside")
        fig.update_xaxes(type="category", title="")   # angkatan = kategori, bukan angka
        fig.update_traces(hovertemplate="Angkatan %{x}<br>%{y:.1f} jam/minggu<extra></extra>")
        tampil(fig)
    with b:   # pie / donut
        kel = pd.cut(d[SKS], [-1, 12, 18, 100], labels=["Ringan (≤ 12 SKS)", "Sedang (13–18 SKS)", "Berat (≥ 19 SKS)"])
        pk = kel.value_counts().reset_index()
        pk.columns = ["Beban", "n"]
        fig = px.pie(pk, names="Beban", values="n", hole=0.45, title="Proporsi mahasiswa menurut beban SKS<br><sup>Ringan ≤ 12 · Sedang 13–18 · Berat ≥ 19 SKS per semester</sup>",
                     color="Beban", color_discrete_map={"Ringan (≤ 12 SKS)": "#F2A33A", "Sedang (13–18 SKS)": "#5B8DEF", "Berat (≥ 19 SKS)": "#2A9D8F"})
        fig.update_traces(texttemplate="%{percent:.0%}", textfont_size=20, textfont_color="white", textposition="inside")
        tampil(fig)
    ccr(f"Jam kuliah dihitung dari SKS yang diambil. Angkatan {' & '.join(hi)} rata-rata ±{f(mj.loc[hi, SKS].mean(), 0)} SKS.",
        f"Angkatan {lo} hanya ±{f(mj.loc[lo, SKS], 0)} SKS, kurang dari separuh angkatan lain.",
        f"Beban normal ≈ {jam_hi} jam/minggu. Beban angkatan {lo} rendah, diduga sisa mata kuliah/TA (perlu konfirmasi prodi).")
    rekomendasi(f"Sekitar {f(pct_berat, 0)}% mahasiswa mengambil beban berat (≥ 19 SKS). Angkatan {lo} didominasi beban ringan.",
                [f"Konfirmasi ke prodi penyebab angkatan {lo} mengambil SKS sedikit, lalu pastikan tidak ada yang tertunda tanpa alasan.",
                 f"Jadikan ≈ {jam_hi} jam/minggu sebagai acuan beban normal saat menyusun jadwal dan kapasitas kelas.",
                 "Tetap pantau mahasiswa beban berat, terutama yang IPS-nya di bawah 3,0."])

# ================= 2. IPS & IPK =================
with tabs[2]:
    tanya("Bagaimana perbandingan IPS dan IPK antar angkatan pada semester Gasal dan Genap 2025/2026?")
    jawab(f"IPS naik di angkatan {', '.join(naik)} dan turun di angkatan {', '.join(turun) or '—'}. IPK naik di semua angkatan.")
    a, b = st.columns(2)
    with a:   # grafik garis (pilih IPS atau IPK)
        pilih = st.radio("Tampilkan", ["IPS", "IPK"], horizontal=True)
        col = IPS if pilih == "IPS" else IPK
        g = d.groupby(["Angkatan", "Sem"], as_index=False)[col].mean()
        lab = ({"Gasal": "IPS Genap 2024/25", "Genap": "IPS Gasal 2025/26"} if pilih == "IPS"
               else {"Gasal": "IPK s.d. Genap 24/25", "Genap": "IPK s.d. Gasal 25/26"})
        g["Periode"] = g["Sem"].map(lab)          # label jelas: IPS itu milik semester mana
        g = g.rename(columns={col: pilih})
        g[pilih] = g[pilih].round(2)
        fig = px.line(g, x="Periode", y=pilih, color="Angkatan", color_discrete_map=C_ANG, markers=True,
                      category_orders={"Periode": list(lab.values())}, title=f"Perubahan rata-rata {pilih} tiap angkatan<br><sup>Garis naik = {pilih} membaik, garis turun = {pilih} memburuk</sup>")
        fig.update_traces(line_width=4, marker_size=12)
        fig.update_xaxes(title="")
        fig.update_yaxes(range=[2.6, 4.0], title="")
        tampil(fig, 400)
    with b:   # pie / donut segmen (ikut pilihan IPS / IPK)
        seg = pd.cut(d[col], [-1, 2, 3, 5], right=False, labels=["< 2,0", "2,0–3,0", "≥ 3,0"]).value_counts().reset_index()
        seg.columns = ["Segmen", "n"]
        fig = px.pie(seg, names="Segmen", values="n", hole=0.45, title=f"Komposisi mahasiswa menurut {pilih}<br><sup>Persentase mahasiswa: kurang dari 2,0 · 2,0–3,0 · 3,0 ke atas</sup>",
                     color="Segmen", color_discrete_map={"< 2,0": "#E63946", "2,0–3,0": "#F2A33A", "≥ 3,0": "#2A9D8F"})
        fig.update_traces(texttemplate="%{percent:.0%}", textfont_size=20, textfont_color="white", textposition="inside")
        tampil(fig, 440)
    st.caption("IPS di KRS adalah IPS semester sebelumnya: KRS Gasal 2025/26 memuat IPS Genap 2024/25, KRS Genap 2025/26 memuat IPS Gasal 2025/26.")
    t = lambda a_: f"{f(pv[(IPS, 'Gasal')][a_])} → {f(pv[(IPS, 'Genap')][a_])}"
    dk = [pv[(IPK, "Genap")][a_] - pv[(IPK, "Gasal")][a_] for a_ in pv.index]
    ipk_txt = (f"IPK naik di semua angkatan (+{f(min(dk))} s.d. +{f(max(dk))})." if all(x > 0 for x in dk)
               else "IPK berubah tidak seragam antar angkatan.")
    turun_txt = ", ".join(f"{a_} ({t(a_)})" for a_ in turun) or "—"
    ccr("IPS dan IPK diambil dari KRS, yaitu nilai semester sebelumnya, lalu dibandingkan per angkatan.",
        f"IPS angkatan {turun_txt} turun, padahal angkatan {' & '.join(naik) or '—'} naik. {ipk_txt}",
        f"Cek penyebab turunnya IPS angkatan {', '.join(turun) or '—'}; angkatan yang naik perlu dijaga.")
    rekomendasi(f"IPS naik di angkatan {', '.join(naik) or '—'} dan turun di angkatan {', '.join(turun) or '—'}. IPK naik di semua angkatan. "
                f"Sekitar {f(pct_ips_rendah, 0)}% mahasiswa ber-IPS di bawah 3,0.",
                [f"Telusuri penyebab turunnya IPS angkatan {', '.join(turun) or '—'} (mis. mata kuliah semester akhir/TA); datanya sedikit, jadi perlu dikonfirmasi.",
                 "Dosen wali memberi pendampingan khusus bagi mahasiswa ber-IPS di bawah 3,0, terutama yang di bawah 2,0.",
                 f"Pertahankan dan dokumentasikan praktik baik di angkatan {', '.join(naik) or '—'} yang IPS-nya naik."])

# ================= 3. HUBUNGAN =================
with tabs[3]:
    tanya("Bagaimana hubungan antara IPS/IPK semester sebelumnya dan jam kuliah yang diambil pada tiap angkatan?")
    jawab(f"Di angkatan {' & '.join(besar)}, makin tinggi IPS makin banyak jam kuliah diambil. "
          f"Angkatan {', '.join(kecil) or '—'} datanya terlalu sedikit.")
    st.markdown("**Cara membaca grafik kiri:** tiap titik = satu mahasiswa. Makin ke **kanan** = IPS makin tinggi, makin ke **atas** = "
                "jam kuliah per minggu makin banyak. Garis putus-putus = arah tren tiap angkatan; kalau garis **naik ke kanan**, "
                "mahasiswa ber-IPS tinggi cenderung mengambil lebih banyak jam kuliah.")
    a, b = st.columns([2, 1])
    with a:   # scatter plot
        fig = px.scatter(xf, x=IPS, y=JAM, color="Angkatan", color_discrete_map=C_ANG, opacity=0.75,
                         title="Apakah IPS tinggi berarti jam kuliah lebih banyak?<br><sup>Satu titik = satu mahasiswa · garis putus-putus = arah tren tiap angkatan</sup>")
        fig.update_traces(marker_size=10)
        fig.update_xaxes(title="IPS semester sebelumnya (makin ke kanan = makin tinggi)")
        fig.update_yaxes(title="Jam kuliah per minggu")
        for a_ in sorted(xf["Angkatan"].unique()):
            x = xf[xf["Angkatan"] == a_]
            if len(x) > 2:
                cf = np.polyfit(x[IPS], x[JAM], 1)
                xs = np.array([x[IPS].min(), x[IPS].max()])
                fig.add_trace(go.Scatter(x=xs, y=np.polyval(cf, xs), mode="lines", showlegend=False,
                                         line=dict(color=C_ANG[a_], width=4, dash="dash")))
        tampil(fig, 440)
    with b:   # diagram batang korelasi
        cr = cor.reset_index()
        cr["Kekuatan"] = ["data sedikit" if n < 40 else kategori(r) for n, r in zip(cr["n"], cr["r"])]
        fig = px.bar(cr, x="Angkatan", y="r", color="Angkatan", color_discrete_map=C_ANG, text=[f"{f(r_)}<br>{k_}" for r_, k_ in zip(cr["r"], cr["Kekuatan"])],
                     title="Seberapa kuat hubungan<br>IPS dan jam kuliah?<br><sup>Korelasi (r) tiap angkatan, −1 sampai +1</sup>")
        fig.update_layout(showlegend=False)
        fig.update_yaxes(range=[-1, 1], title="")
        fig.update_xaxes(type="category", title="")
        fig.update_traces(textfont_size=15, textfont_color="white", textposition="inside", constraintext="none")
        tampil(fig, 440, top=125)
    st.markdown("#### Apa itu korelasi (r)?")
    st.caption("r adalah angka dari −1 sampai +1 yang menunjukkan seberapa kuat dua hal bergerak bersama.")
    e1, e2, e3 = st.columns(3)
    e1.markdown('<div class="kartu res"><b>r mendekati +1</b>IPS naik, jam kuliah ikut naik. Makin dekat ke 1, makin kuat.</div>', unsafe_allow_html=True)
    e2.markdown('<div class="kartu cfl"><b>r mendekati 0</b>Tidak ada pola. IPS tidak banyak berkaitan dengan jam kuliah.</div>', unsafe_allow_html=True)
    e3.markdown('<div class="kartu ctx"><b>r negatif</b>IPS naik, jam kuliah justru turun (berlawanan arah).</div>', unsafe_allow_html=True)
    st.caption("Skala yang dipakai: 0,00–0,19 sangat lemah · 0,20–0,39 lemah · 0,40–0,59 sedang · 0,60–0,79 kuat · 0,80–1,00 sangat kuat (nilai negatif dibaca sama, arahnya berlawanan). Angkatan dengan data < 40 baris tidak disimpulkan.")
    if besar:
        ex = besar[-1]
        st.info(f"Contoh pada data ini: angkatan {ex} punya r = {f(cor.loc[ex, 'r'])}, artinya hubungan {kategori(cor.loc[ex, 'r'])} — "
                "mahasiswa ber-IPS tinggi cenderung mengambil lebih banyak jam kuliah. Ini hubungan, **bukan** bukti bahwa IPS yang menyebabkannya.")
    ccr("Jatah SKS umumnya mengikuti IPS semester sebelumnya.",
        "Angkatan " + " & ".join(besar) + " berkorelasi positif; angkatan " + (", ".join(kecil) or "—") + " hanya sedikit data.",
        "IPS tinggi berjalan dengan jam kuliah lebih banyak. Ini korelasi, bukan sebab-akibat.")
    rekomendasi(f"Hubungan IPS dan jam kuliah tergolong {kat_besar} pada angkatan {r_txt}. Angkatan {', '.join(kecil) or '—'} datanya terlalu sedikit untuk disimpulkan.",
                ["Dosen wali dapat memakai IPS sebagai salah satu pertimbangan saran SKS, tetapi bukan satu-satunya dasar.",
                 (f"Tinjau {n_risiko} baris mahasiswa ber-IPS di bawah 2,0 yang mengambil ≥ 19 SKS: bebannya mungkin terlalu berat." if n_risiko
                  else "Tidak ada mahasiswa ber-IPS di bawah 2,0 yang mengambil ≥ 19 SKS, jadi tidak ada beban berlebih yang menonjol."),
                 "Untuk kesimpulan lebih kuat, tambahkan data beberapa semester lagi dan lengkapi angkatan 2022."])
