# Catatan model NeoJaundice Lab

## Tujuan dan keluaran

Model mengelompokkan citra menurut label bilirubin pada dataset NeoJaundice v1 untuk penelitian retrospektif dan praktikum Teknologi Kedokteran. Keluaran berupa kelas dan skor rata-rata 100 pohon. Skor >0,5 menghasilkan kelas tinggi. Skor tepat 0,5 menghasilkan kelas rendah. Interpretasi klinis, diagnosis, dan keputusan fototerapi berada di luar cakupan validasi ini.

## Dari data ke model

| Tahap | Pelaksanaan |
|---|---|
| Sumber | NeoJaundice v1, Xuzhou Central Hospital, Tiongkok. Tiga foto per bayi, total 745 bayi. |
| Label rujukan | Kolom `Treatment` dari rilis data. Verifikasi pada rilis v1 memetakan label 1 ke bilirubin serum >12,9 mg/dL dan label 0 ke ≤12,9 mg/dL. Definisi kelas mengikuti rilis dataset. |
| Pemilihan citra | Satu berkas `-3.jpg` per bayi. CSV tidak memberi nama anatomi tiap berkas. Interpretasi sebagai dada mengikuti dua contoh yang dapat dicocokkan dengan Gambar 4b publikasi. |
| Pemeriksaan duplikat | Sidik SHA-256 atas piksel RGB menemukan satu pasangan citra identik pada dua ID proyek. NJ-390 dipertahankan dan NJ-391 dikeluarkan sebelum pembagian. Tersisa 744 baris, 310 kelas tinggi dan 434 kelas rendah. |
| Area dan warna | Persegi tengah dengan panjang sisi 20% dari dimensi terpendek. Tiap piksel sRGB dikonversi ke CIELAB dengan putih acuan D65. Median L*, a*, dan b* menjadi tiga fitur. Pengguna website juga dapat menggeser posisi persegi. |
| Pembagian | Satu baris per ID bayi. Pemisahan berstrata memakai seed 42. Ada 595 bayi latih dan 149 bayi uji. Validasi silang lima lipatan hanya pada kelompok latih. |
| Algoritma | Random Forest scikit-learn 1.6.1, 100 pohon, kedalaman maksimum 5, minimal 5 observasi per daun, 2 fitur per pemisahan, bobot kelas `balanced_subsample`. |
| Masukan model | Hanya L*, a*, dan b*. ID, label, dan bilirubin serum tidak digunakan sebagai prediktor. |

## Evaluasi internal

| Rujukan pada 149 bayi | Prediksi rendah | Prediksi tinggi |
|---|---:|---:|
| Rendah | 58 | 29 |
| Tinggi | 13 | 49 |

| Ukuran | Hasil |
|---|---|
| Akurasi | 107/149 = 71,8% (IK 95% Wilson 64,1–78,4%) |
| Sensitivitas kelas tinggi | 49/62 = 79,0% (IK 95% Wilson 67,4–87,3%) |
| Spesifisitas | 58/87 = 66,7% |
| Presisi kelas tinggi | 49/78 = 62,8% |
| F1 kelas tinggi | 0,700 |
| ROC-AUC | 0,777 |
| Pembanding dengan selalu memilih kelas mayoritas data latih (rendah) | 87/149 = 58,4% |

Sebanyak 13 dari 62 kasus dengan label tinggi diprediksi rendah. Hasil berlaku untuk pemisahan internal ini. Data berasal dari satu rumah sakit. Pencahayaan dan posisi bingkai dapat memengaruhi warna, model tidak mengoreksi warna dengan kartu kalibrasi, dan skor belum dikalibrasi sebagai probabilitas klinis. Performa pada bayi dari rumah sakit lain, rentang warna kulit lain, dan foto kamera pengguna belum diuji secara independen.

## Sumber dan versi

- Wang D, Wang X, Wang L, et al. NeoJaundice: Neonatal Jaundice Evaluation in Demographic Images. Figshare. Versi 1. Lisensi CC0 1.0. [Dataset](https://doi.org/10.6084/m9.figshare.22302559.v1) · [Metadata lisensi](https://api.figshare.com/v2/articles/22302559)
- Wang D, Wang X, Wang L, et al. A Real-world Dataset and Benchmark For Foundation Model Adaptation in Medical Image Classification. Sci Data. 2023;10:574. [Artikel](https://doi.org/10.1038/s41597-023-02460-0)
- Penanda versi tabel fitur `f69d1472a29672e0`. MD5 arsip Figshare v1 `7330ef5106eeff4099b072f4d98d96b6`.
