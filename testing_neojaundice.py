"""Demo inferensi NeoJaundice. Jalankan: python testing_neojaundice.py"""
import argparse
import json
from ctypes import c_float
from math import isclose
from pathlib import Path

DATA = Path(__file__).resolve().parent / "data"
KELAS = ("rendah", "tinggi")
CONTOH = ("NJ-074", "NJ-007", "NJ-097", "NJ-002")


def skor_tinggi(pohon, fitur):
    """Baca 100 pohon dari model terlatih, dengan presisi input seperti scikit-learn."""
    nilai = [c_float(kanal).value for kanal in fitur]
    skor_daun = []
    for simpul in pohon:
        indeks = 0
        while isinstance(simpul[indeks], list):
            kanal, batas, kiri, kanan = simpul[indeks]
            indeks = kiri if nilai[kanal] <= batas else kanan
        skor_daun.append(simpul[indeks])
    return sum(skor_daun) / len(skor_daun)


def persen(jumlah, total):
    return f"{100 * jumlah / total:.1f}%".replace(".", ",")


def main():
    opsi = argparse.ArgumentParser(description=__doc__)
    opsi.add_argument("--kasus", help="Tampilkan satu ID bayi uji, misalnya NJ-097.")
    args = opsi.parse_args()
    model = json.loads((DATA / "model.json").read_text(encoding="utf-8"))
    tabel = json.loads((DATA / "features.json").read_text(encoding="utf-8"))
    if model["data_version"] != tabel["data_version"]:
        raise SystemExit("Versi model dan tabel fitur berbeda.")
    baris = {r["id"]: r for r in tabel["rows"]}
    # Daftar ini menetapkan kelompok uji. Prediksi dihitung ulang dari tiga fitur.
    referensi = {r["id"]: r for r in model["predictions"]}
    if args.kasus and args.kasus not in referensi:
        opsi.error("ID di luar kelompok uji. Contoh ID uji: NJ-007 atau NJ-097.")
    matriks = [[0, 0], [0, 0]]
    hasil = {}
    cocok_dengan_rilis = 0
    for identitas, tersimpan in referensi.items():
        r = baris[identitas]
        fitur = [r["L"], r["a"], r["b"]]
        skor = skor_tinggi(model["trees"], fitur)
        prediksi = int(skor > 0.5)
        rujukan = r["label"]
        matriks[rujukan][prediksi] += 1
        hasil[identitas] = (rujukan, prediksi, skor, fitur)
        if prediksi == tersimpan["predicted"] and isclose(skor, tersimpan["score"], rel_tol=0, abs_tol=1e-12):
            cocok_dengan_rilis += 1

    tn, fp = matriks[0]
    fn, tp = matriks[1]
    n = len(hasil)
    print(f"NEOJAUNDICE | {n} bayi uji | {len(model['trees'])} pohon")
    print("Rujukan / Prediksi    rendah  tinggi")
    print(f"Rendah                {tn:>6}  {fp:>6}")
    print(f"Tinggi                {fn:>6}  {tp:>6}")
    print(f"Akurasi       {tn + tp}/{n} = {persen(tn + tp, n)}")
    print(f"Sensitivitas  {tp}/{tp + fn} = {persen(tp, tp + fn)}")
    print(f"Spesifisitas  {tn}/{tn + fp} = {persen(tn, tn + fp)}")
    print()
    print("ID       Rujukan   Prediksi   Skor tinggi")
    for identitas in ([args.kasus] if args.kasus else CONTOH):
        rujukan, prediksi, skor, fitur = hasil[identitas]
        print(f"{identitas}   {KELAS[rujukan]:<8}  {KELAS[prediksi]:<8}   {skor:.3f}".replace(".", ","))
        if args.kasus:
            print(f"Fitur warna L*={fitur[0]:.2f}, a*={fitur[1]:.2f}, b*={fitur[2]:.2f}")
    if cocok_dengan_rilis != n:
        raise SystemExit(f"Periksa model: hanya {cocok_dengan_rilis}/{n} skor dan kelas cocok dengan rilis.")
    print(f"Reproduksi kode: {cocok_dengan_rilis}/{n} skor dan kelas cocok dengan rilis.")


if __name__ == "__main__":
    main()
