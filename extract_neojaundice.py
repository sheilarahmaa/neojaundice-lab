"""Ekstrak tiga fitur CIELAB dari foto dada NeoJaundice v1.

Dari folder kerja, jalankan:
    python -m pip install numpy pillow
    python extract_neojaundice.py NeoJaundice.zip --out features.json
    python extract_neojaundice.py NeoJaundice.zip --out features.json --examples NJ-001 NJ-002

Arsip asli: https://doi.org/10.6084/m9.figshare.22302559.v1 (CC0).
Sufiks -3 dicocokkan dengan panel Chest pada Gambar 4b artikel
Wang dkk., https://doi.org/10.1038/s41597-023-02460-0 .
"""

import argparse
import csv
import hashlib
import io
import json
from collections import defaultdict
from pathlib import Path
from zipfile import ZipFile

import numpy as np
from PIL import Image, ImageOps


ARCHIVE_MD5 = "7330ef5106eeff4099b072f4d98d96b6"
IMAGE_DIR = "NeoJaundice/images/"
TABLE = "NeoJaundice/chd_jaundice_published_2.csv"
# Baris untuk X, Y, Z. Putih acuan illuminant D65 (Y = 1).
SRGB_TO_XYZ = np.array([
    [0.4124564, 0.3575761, 0.1804375],
    [0.2126729, 0.7151522, 0.0721750],
    [0.0193339, 0.1191920, 0.9503041],
])
D65_WHITE = np.array([0.95047, 1.0, 1.08883])


def center_patch(photo):
    """Kotak tengah bersisi 20% dari dimensi terpendek."""
    width, height = photo.size
    side = max(1, min(width, height) // 5)
    left = (width - side) // 2
    top = (height - side) // 2
    return photo.crop((left, top, left + side, top + side))


def color_features(patch):
    """Ubah tiap piksel sRGB menjadi Lab, lalu ambil median tiap kanal."""
    srgb = np.asarray(patch, dtype=np.float64) / 255
    linear_rgb = np.where(srgb <= 0.04045, srgb / 12.92, ((srgb + 0.055) / 1.055) ** 2.4)
    xyz = (linear_rgb @ SRGB_TO_XYZ.T) / D65_WHITE
    delta = 6.0 / 29.0
    transformed = np.where(xyz > delta ** 3, np.cbrt(xyz), xyz / (3 * delta ** 2) + 4 / 29)
    x, y, z = np.moveaxis(transformed, -1, 0)
    channels = (116 * y - 16, 500 * (x - y), 200 * (y - z))
    return {key: round(float(np.median(values)), 4) for key, values in zip(("L", "a", "b"), channels)}


def chest_records(archive):
    """Periksa tiga tampilan, satu label, dan satu foto terpilih per bayi."""
    patients = defaultdict(dict)
    with archive.open(TABLE) as member:
        for row in csv.DictReader(io.TextIOWrapper(member, encoding="utf-8-sig")):
            patient, filename = row["patient_id"], row["image_idx"]
            if filename in patients[patient]:
                raise ValueError(f"Nama foto ganda di CSV: {filename}")
            patients[patient][filename] = int(row["Treatment"])
    if len(patients) != 745:
        raise ValueError("Jumlah pasien pada arsip berbeda dari rilis v1.")
    for index, patient in enumerate(sorted(patients), start=1):
        views = patients[patient]
        if set(views) != {f"{patient}-{view}.jpg" for view in (1, 2, 3)}:
            raise ValueError(f"Tiga sudut pengambilan foto tidak lengkap untuk {patient}.")
        labels = set(views.values())
        if len(labels) != 1 or not labels <= {0, 1}:
            raise ValueError(f"Label antar-pandangan tidak konsisten untuk {patient}.")
        filename = f"{patient}-3.jpg"
        yield f"NJ-{index:03}", filename, views[filename]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path, help="Arsip NeoJaundice.zip asli")
    parser.add_argument("--out", type=Path, default=Path("features.json"))
    parser.add_argument("--examples", nargs="*", default=[], help="ID contoh, misalnya NJ-001")
    parser.add_argument("--examples-dir", type=Path, default=Path("examples"))
    args = parser.parse_args()

    # MD5 dari penerbit hanya dipakai untuk memeriksa kesesuaian rilis arsip.
    with args.archive.open("rb") as raw:
        if hashlib.file_digest(raw, "md5").hexdigest() != ARCHIVE_MD5:
            raise ValueError("Sidik berkas arsip berbeda dari NeoJaundice v1 di Figshare.")
    requested = set(args.examples)
    rows = []
    seen_pixels = {}
    with ZipFile(args.archive) as archive:
        records = list(chest_records(archive))
        unknown = requested - {record[0] for record in records}
        if unknown:
            raise ValueError(f"ID contoh di luar dataset: {', '.join(sorted(unknown))}")
        for sample_id, filename, label in records:
            with Image.open(io.BytesIO(archive.read(IMAGE_DIR + filename))) as jpeg:
                photo = ImageOps.exif_transpose(jpeg).convert("RGB")
            # Dua ID bayi dalam rilis berisi salinan identik foto dada. Ambil
            # hanya yang muncul lebih dulu agar sebuah foto tidak melintasi split.
            fingerprint = hashlib.sha256(photo.tobytes()).hexdigest()
            if fingerprint in seen_pixels:
                original_id, original_label = seen_pixels[fingerprint]
                if label != original_label:
                    raise ValueError("Satu foto identik memiliki dua label berbeda.")
                if sample_id in requested:
                    raise ValueError(f"Foto {sample_id} duplikat, gunakan {original_id}.")
                print(f"{sample_id} dilewati: piksel identik dengan {original_id}.")
                continue
            seen_pixels[fingerprint] = (sample_id, label)
            features = color_features(center_patch(photo))
            rows.append({"id": sample_id, "label": label, **features})
            if sample_id in requested:
                # Bangun ulang dari piksel. Metadata kamera dari JPEG tidak disertakan.
                args.examples_dir.mkdir(parents=True, exist_ok=True)
                clean = Image.fromarray(np.asarray(photo))
                clean.save(args.examples_dir / f"{sample_id}.png", optimize=True)
    result = {"features": ["L", "a", "b"], "rows": rows}
    serialized = json.dumps(rows, sort_keys=True, separators=(",", ":")).encode("utf-8")
    result["data_version"] = hashlib.sha256(serialized).hexdigest()[:16]
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(result, separators=(",", ":"), allow_nan=False) + "\n", encoding="utf-8")
    print(f"{len(rows)} foto unik, {sum(row['label'] for row in rows)} label tinggi. Fitur disimpan di {args.out}.")


if __name__ == "__main__":
    main()
