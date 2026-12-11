"""Latih ulang model referensi dari tabel fitur dan simpan hasil di outputs/."""
import argparse
import json
from pathlib import Path

from model import train_model

ROOT = Path(__file__).resolve().parent


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--features", type=Path, default=ROOT / "data" / "features.json")
    parser.add_argument("--out", type=Path, default=ROOT / "outputs" / "model.json")
    args = parser.parse_args()
    dataset = json.loads(args.features.read_text(encoding="utf-8"))
    trained = train_model(dataset)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(trained, allow_nan=False, separators=(",", ":")) + "\n", encoding="utf-8")
    test = trained["test"]
    print(f"{trained['train']['n']} bayi latih dan {test['n']} bayi uji")
    for label, key in [("Akurasi", "accuracy"), ("Sensitivitas", "sensitivity"),
                       ("Spesifisitas", "specificity"), ("Presisi", "precision")]:
        print(f"{label:<14} {test[key]:.1%}")
    print(f"F1 {test['f1']:.3f} | ROC-AUC {test['auc']:.3f}")
    print(f"TN {test['tn']} | FP {test['fp']} | FN {test['fn']} | TP {test['tp']}")
    print(f"Hasil tersimpan di {args.out}")


if __name__ == "__main__":
    main()
