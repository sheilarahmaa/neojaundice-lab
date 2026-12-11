# Pengujian NeoJaundice Lab

**Tujuan.** Menguji apakah kode menghasilkan kembali prediksi model dari tiga fitur warna kulit, lalu mengukur berapa prediksi yang sesuai dengan label bilirubin serum pada data uji.

## Demo di VS Code

Ekstrak paket, lalu pilih **File → Open Folder** dan buka folder yang berisi `testing_neojaundice.py`. Tekan **Ctrl+Shift+V** saat membuka dokumen ini untuk menampilkan pratinjau. Buka **Terminal → New Terminal**. Demo memakai pustaka standar Python 3 dan dapat dijalankan luring.

```shell
python testing_neojaundice.py
python testing_neojaundice.py --kasus NJ-097
```

Jika Windows mengenali perintah `py`, gunakan `py` sebagai pengganti `python`.

## Apa yang diuji?

Model Random Forest yang sudah dilatih membaca median L* (kecerahan), a* (hijau–merah), dan b* (biru–kuning). Skrip menghitung ulang skor dari 100 pohon untuk 149 bayi uji. Skor >0,5 menghasilkan prediksi tinggi. Label rujukan diambil dari tabel fitur. Daftar ID uji dan skor rilis dipakai untuk memeriksa reproduksi.

| Rujukan pada 149 bayi | Prediksi rendah | Prediksi tinggi |
|---|---:|---:|
| Rendah | 58 | 29 |
| Tinggi | 13 | 49 |

**Akurasi 71,8%** (107/149), **sensitivitas 79,0%** (49/62), dan **spesifisitas 66,7%** (58/87). Saat diuji, seluruh 149 skor dan kelas cocok dengan keluaran versi rilis. Sebanyak 107 prediksi cocok dengan label pemeriksaan.

## Dua contoh untuk dipaparkan ke dosen

| ID uji | Label rujukan | Skor kelas tinggi | Prediksi model | Makna |
|---|---|---:|---|---|
| NJ-007 | Tinggi | 0,830 | Tinggi | Model mengenali kasus tinggi. |
| NJ-097 | Tinggi | 0,336 | Rendah | Salah satu dari 13 kasus tinggi yang terlewat. |

**Kalimat presentasi.** “Saya menguji model pada 149 bayi yang dipisahkan dari data latih. Model mengenali 49 dari 62 bayi dengan label bilirubin tinggi. Pada contoh NJ-097, skornya 0,336 sehingga model memprediksi rendah meskipun label rujukannya tinggi. Hasil ini menunjukkan keterbatasan model pada pengujian internal.”

## Jika ingin menunjukkan website

Buka NeoJaundice Lab, pilih **Unggah**, masukkan `uji_warna.png`, lalu klik **Analisis foto**. Berkas ini berupa bidang warna sintetis untuk menguji alur unggah. Hasil yang diharapkan adalah skor **0,658**, dengan L* **61,6**, a* **10,4**, dan b* **26,8**. Gambar ini tidak memiliki label pasien dan tidak termasuk dalam perhitungan akurasi. [Buka website](https://neojaundice-lab-izaz.djmaster94.chatgpt.site)

Sumber foto dan label adalah NeoJaundice v1. Paket demo memuat fitur berkode dan model terlatih. [Dataset Figshare](https://doi.org/10.6084/m9.figshare.22302559.v1)
