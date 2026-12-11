# NeoJaundice Lab

Prototipe pembelajaran untuk memprediksi kategori bilirubin pada dataset NeoJaundice dari warna kulit dada bayi. Pengguna dapat mencoba empat contoh fitur uji, mengunggah gambar, mengambil gambar melalui kamera, dan melatih ulang model di CPU. Model mengeluarkan kelas rendah atau tinggi sesuai definisi dataset. Pengembangan dan evaluasi berlangsung pada data dari satu rumah sakit. Penggunaan klinis memerlukan evaluasi tersendiri.

[Demo website proyek](https://neojaundice-lab-izaz.djmaster94.chatgpt.site) · [Catatan model dan hasil uji](MODEL_CARD.md) · [Dataset NeoJaundice v1](https://doi.org/10.6084/m9.figshare.22302559.v1)

## Membuka website di laptop

Dari folder yang memuat `index.html`, jalankan perintah berikut dengan Python.

```shell
python -m http.server 8000 --bind 127.0.0.1
```

Buka **http://localhost:8000**. Pada menu **Contoh uji**, pilih contoh untuk melihat skor dan membuka label rujukan. Contoh memakai tiga fitur yang sudah diekstrak. Pada menu **Unggah** atau **Kamera**, pilih gambar uji yang kamu berhak gunakan, arahkan kotak ke kulit dada, lalu pilih **Analisis foto**. Kamera memerlukan izin peramban serta koneksi HTTPS atau localhost.

Pada website statis, citra diproses di perangkat. Model terlatih dimuat dari `data/model.json`. Tombol **Latih ulang** memuat Pyodide 0.27.7 dan paket Python dari jsDelivr melalui internet, lalu melatih model di perangkat. Tautan demo di atas membuka versi proyek yang juga memuat contoh foto dari dataset publik.

## Menguji model siap pakai

Dari folder proyek, jalankan `python testing_neojaundice.py` dengan Python 3. Pengujian ini menghitung ulang prediksi 149 bayi dengan pustaka standar Python dan menampilkan hasilnya di terminal. Untuk melihat satu kasus, jalankan `python testing_neojaundice.py --kasus NJ-097`. [Panduan demo dan hasil yang diharapkan](TESTING_NeoJaundice.md)

## Mengulang pelatihan pada CPU

Gunakan Python **3.11 atau 3.12**. Dari folder proyek, buat lingkungan virtual dan aktifkan. Pada Windows PowerShell, jalankan tiga baris berikut.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements-ml.txt
```

Pada macOS atau Linux, ganti baris aktivasi dengan `source .venv/bin/activate`. Jika aktivasi PowerShell dibatasi, jalankan perintah Python berikutnya dengan `.\.venv\Scripts\python.exe` sebagai pengganti `python`.

```shell
python train.py
```

Skrip melatih model dari `data/features.json`, menampilkan metrik, dan menyimpan model beserta prediksi individual ke `outputs/model.json`. Referensi untuk mencocokkan hasil ada di `data/model.json`. Seluruh pelatihan dari tabel fitur dapat dilakukan tanpa mengunduh foto.

**Untuk versi Streamlit di laptop** jalankan dua perintah di bawah. Foto diproses oleh proses Python yang menjalankan Streamlit. Bila Streamlit ditempatkan di server lain, berkas unggahan dikirim ke server tersebut.

```shell
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

**Untuk Google Colab** buka `Praktikum_NeoJaundice.ipynb`, pilih runtime CPU, lalu jalankan sel dari atas ke bawah. Unggah ZIP repositori ketika diminta. Notebook juga dapat dijalankan di Jupyter dari folder ini. [Buka Colab](https://colab.research.google.com/)

## Sumber data dan hasil

Rilis v1 dari Xuzhou Central Hospital berisi 2.235 gambar dari 745 bayi. Proyek mengambil satu tampilan yang diinterpretasikan sebagai dada per bayi dan mengeluarkan satu gambar identik sebelum membagi data. Tabel fitur memuat 744 baris berkode. Model memakai median L*, a*, dan b* dari area tengah. Empat contoh interaktif mengacu pada baris data uji. Citra bayi mentah tersedia di repositori sumber. [Dataset dan lisensi CC0 1.0](https://doi.org/10.6084/m9.figshare.22302559.v1) · [Artikel sumber dan Gambar 4b](https://doi.org/10.1038/s41597-023-02460-0)

Hasil uji internal pada 149 bayi adalah **akurasi 71,8%, sensitivitas 79,0%, spesifisitas 66,7%, dan ROC-AUC 0,777**. Rincian tentang ambang, pembanding, dan 13 kasus tinggi yang terlewat tersedia di [catatan model](MODEL_CARD.md).

## Berkas yang perlu dibuka

| Berkas | Fungsi |
|---|---|
| `index.html`, `app.js`, `lab.js`, `style.css` | Website, pengambilan area kulit, ekstraksi warna, dan prediksi di peramban |
| `train-worker.js` | Pelatihan Python di peramban tanpa menghentikan interaksi halaman |
| `model.py`, `train.py` | Pembagian per bayi, pelatihan Random Forest, evaluasi, dan perintah untuk mereproduksi hasil |
| `extract_neojaundice.py` | Pemeriksaan arsip Figshare, pemilihan gambar, penghapusan duplikat, dan ekstraksi fitur |
| `data/features.json`, `data/model.json`, `data/examples.json` | Fitur dan label berkode, model referensi, dan daftar contoh |
| `app.py`, `Praktikum_NeoJaundice.ipynb` | Antarmuka Streamlit dan praktikum di Colab |
| `requirements-ml.txt`, `requirements.txt` | Versi dependensi CPU untuk pelatihan dan aplikasi |

Untuk menghitung fitur kembali dari JPEG, instal `requirements.txt`, unduh `NeoJaundice.zip` v1 dari Figshare, lalu simpan sebagai `data/raw/NeoJaundice.zip`. Jalankan perintah dari folder proyek.

```shell
python extract_neojaundice.py data/raw/NeoJaundice.zip --out outputs/features.json
python train.py --features outputs/features.json
```

Kode versi data yang diharapkan adalah `f69d1472a29672e0`. Lisensi font DM Sans dan DM Serif Text tersedia dalam folder `assets/`. Runtime Pyodide menggunakan lisensi distribusinya. [Pyodide 0.27.7](https://pyodide.org/en/0.27.7/)
