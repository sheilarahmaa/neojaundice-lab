"""Jalankan dari folder proyek dengan: python -m streamlit run app.py"""
import hashlib
import io
import json
from pathlib import Path

import numpy as np
import pandas as pd
import streamlit as st
from PIL import Image, ImageDraw, ImageOps, UnidentifiedImageError

from extract_neojaundice import color_features
from model import predict_features, train_model

ROOT = Path(__file__).resolve().parent
st.set_page_config(page_title="NeoJaundice Lab", page_icon="🟨", layout="centered")


@st.cache_data
def read_json(name):
    return json.loads((ROOT / "data" / name).read_text(encoding="utf-8"))


samples = read_json("examples.json")
data = read_json("features.json")
if "forest" not in st.session_state:
    st.session_state.forest = read_json("model.json")

st.title("NeoJaundice Lab")
page = st.radio("Halaman", ["Analisis foto", "Pelatihan & evaluasi", "Panduan"], horizontal=True)
if page == "Pelatihan & evaluasi":
    st.subheader("Pelatihan pada data warna kulit dada")
    st.write("744 foto unik. Sebanyak 595 bayi untuk pelatihan dan 149 untuk pengujian.")
    if st.button("Latih ulang model", type="primary"):
        with st.spinner("Melatih Random Forest dan menghitung validasi silang…"):
            st.session_state.forest = train_model(data)
        st.success("Pelatihan selesai. Model aktif untuk sesi ini.")
    model = st.session_state.forest
    t = model["test"]
    for col, title, key in zip(st.columns(3), ["Akurasi", "Sensitivitas", "Spesifisitas"], ["accuracy", "sensitivity", "specificity"]):
        col.metric(title, f"{100*t[key]:.1f}%")
    st.table(pd.DataFrame([[t["tn"],t["fp"]],[t["fn"],t["tp"]]],
                          index=["Rujukan rendah","Rujukan tinggi"],columns=["Prediksi rendah","Prediksi tinggi"]))
    st.write(f"ROC-AUC {t['auc']:.3f} · Presisi kelas tinggi {t['precision']:.3f} · F1 {t['f1']:.3f}.")
    st.write(f"Patokan selalu rendah {model['baseline']:.1%}. Rata-rata validasi silang 5 lipatan pada data latih {np.mean(model['cv']):.1%}.")
    df = pd.DataFrame(model["predictions"]).rename(columns={"label":"label_rujukan","score":"skor_kelas_tinggi","predicted":"prediksi"})
    st.download_button("Unduh prediksi uji", df.to_csv(index=False), "prediksi_uji.csv","text/csv")
elif page == "Panduan":
    st.write("Pilih satu foto kulit dada, tentukan area kulit, lalu tekan Analisis foto. Model merangkum median L*, a*, b* dan menghitung rata-rata skor dari 100 pohon keputusan. Skor di atas 0,5 menghasilkan kelompok tinggi.")
    st.write("Kelas tinggi pada dataset ini berarti bilirubin serum di atas 12,9 mg/dL. Penggunaan foto HP di luar riset belum divalidasi. Gunakan fitur contoh uji untuk membandingkan prediksi dengan label rujukan.")
    st.markdown("[Dataset terbuka di Figshare](https://doi.org/10.6084/m9.figshare.22302559.v1) · [Publikasi sumber](https://doi.org/10.1038/s41597-023-02460-0)")
    st.download_button("Unduh catatan model", (ROOT / "MODEL_CARD.md").read_bytes(), "MODEL_CARD.md", "text/markdown")
else:
    st.caption("Prototipe pembelajaran. Foto kamera digunakan sebagai demonstrasi.")
    source = st.radio("Sumber foto", ["Contoh uji", "Unggah", "Kamera"], horizontal=True)
    if source == "Contoh uji":
        sample = st.selectbox("Fitur warna dari data uji", samples, format_func=lambda row: row["name"])
        row = next(row for row in data["rows"] if row["id"] == sample["id"])
        values = [row[key] for key in ("L", "a", "b")]
        score = predict_features(st.session_state.forest, values)
        st.caption("Contoh ini memakai tiga nilai warna yang diekstrak dari bingkai tengah foto asli.")
        st.subheader("Kelompok bilirubin " + ("tinggi" if score > 0.5 else "rendah"))
        st.write(f"Skor model untuk kelas tinggi {score:.3f}.")
        st.write(" · ".join(f"{name}* {value:.1f}" for name, value in zip(("L","a","b"), values)))
        with st.expander("Lihat label rujukan"):
            st.write("Tinggi" if row["label"] else "Rendah")
        st.stop()
    file = st.file_uploader("Pilih foto", type=["jpg","jpeg","png"]) if source == "Unggah" else st.camera_input("Ambil foto kulit dada")
    if not file:
        st.stop()
    if file.size > 20 * 1024 * 1024:
        st.error("Pilih foto hingga 20 MB.")
        st.stop()
    raw = file.getvalue()
    try:
        with Image.open(io.BytesIO(raw)) as src:
            if min(src.size)<64 or src.width*src.height>55_000_000:
                raise ValueError("Gunakan foto minimal 64 piksel per sisi dan maksimal 55 megapiksel.")
            img = ImageOps.exif_transpose(src).convert("RGBA")
    except (ValueError,OSError,UnidentifiedImageError,Image.DecompressionBombError) as err:
        st.error(f"Foto tidak bisa diproses. {err}"); st.stop()
    signature = hashlib.sha256(raw).hexdigest()[:16]
    with st.expander("Atur area kulit"):
        cx=st.slider("Posisi mendatar (%)",0,100,50,key=signature+"x")/100
        cy=st.slider("Posisi vertikal (%)",0,100,50,key=signature+"y")/100
    side=min(img.size)//5
    left=max(0,min(img.width-side,int(np.floor(img.width*cx-side/2))))
    top=max(0,min(img.height-side,int(np.floor(img.height*cy-side/2))))
    box=(left,top,left+side,top+side)
    preview=img.convert("RGB"); pen=ImageDraw.Draw(preview)
    pen.rectangle((left,top,left+side-1,top+side-1),outline="#f7ce69",width=max(2,side//38))
    st.image(preview,caption="Bingkai menunjukkan area kulit yang dibaca.",width=min(img.width,420))
    if st.button("Analisis foto",type="primary"):
        patch=np.asarray(img.crop(box))
        visible=patch[:,:,3]>=250
        if visible.mean()<0.8:
            st.warning("Bingkai terlalu transparan. Geser ke area kulit."); st.stop()
        rgb=patch[:,:,:3][visible]
        v=rgb.astype(float)/255
        lin=np.where(v<=0.04045,v/12.92,((v+0.055)/1.055)**2.4)
        luminance=lin @ np.array([0.2126729,0.7151522,0.0721750])
        if np.mean((luminance<0.002)|(luminance>0.95))>0.9:
            st.warning("Bingkai terlalu gelap atau terang. Geser ke area kulit."); st.stop()
        features=color_features(Image.fromarray(rgb.reshape(-1,1,3)))
        values=[features[name] for name in ("L","a","b")]
        score=predict_features(st.session_state.forest,values)
        st.subheader("Kelompok bilirubin "+("tinggi" if score>0.5 else "rendah"))
        st.write(f"Skor model untuk kelas tinggi {score:.3f}.")
        st.write(" · ".join(f"{name}* {value:.1f}" for name,value in zip(("L","a","b"),values)))
