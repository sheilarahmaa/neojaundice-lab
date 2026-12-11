"""Satu alur pelatihan untuk website, Streamlit, dan notebook Google Colab."""
import math
from collections import Counter

import numpy as np
import sklearn
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score, confusion_matrix, f1_score, precision_score, roc_auc_score
from sklearn.model_selection import StratifiedKFold, train_test_split

SEED = 42
FEATURES = ["L", "a", "b"]
PARAMS = dict(n_estimators=100, max_depth=5, min_samples_leaf=5,
              max_features=2, class_weight="balanced_subsample", random_state=SEED, n_jobs=1)


def split_patients(rows):
    """Pisahkan ID sebelum membuat matriks fitur."""
    labels = {}
    for row in rows:
        uid = row["id"]
        if uid in labels:
            raise ValueError("Dataset dada harus memiliki satu baris per bayi.")
        labels[uid] = int(row["label"])
    ids = sorted(labels)
    train, test = train_test_split(ids, test_size=0.2, random_state=SEED,
                                  stratify=[labels[uid] for uid in ids])
    return sorted(train), sorted(test)


def wilson(successes, total):
    """Interval Wilson 95% untuk satu proporsi."""
    p = successes / total
    z = 1.959963984540054
    den = 1 + z*z/total
    center = (p + z*z/(2*total)) / den
    margin = z * math.sqrt(p*(1-p)/total + z*z/(4*total**2)) / den
    return [center - margin, center + margin]


def summarize(y, scores):
    # Pada skor tepat 0,5, scikit-learn memilih kelas pertama, yaitu 0.
    binary = (scores > 0.5).astype(int)
    tn, fp, fn, tp = map(int, confusion_matrix(y, binary, labels=[0, 1]).ravel())
    return dict(accuracy=float(accuracy_score(y, binary)), sensitivity=tp/(tp+fn),
                specificity=tn/(tn+fp), precision=float(precision_score(y, binary, zero_division=0)),
                f1=float(f1_score(y, binary, zero_division=0)), auc=float(roc_auc_score(y,scores)),
                balanced_accuracy=(tp/(tp+fn)+tn/(tn+fp))/2,
                tn=tn, fp=fp, fn=fn, tp=tp, accuracy_ci=wilson(tp+tn,len(y)),
                sensitivity_ci=wilson(tp,tp+fn))


def export_tree(estimator):
    """Struktur pohon dan skor daun untuk prediksi foto secara lokal di browser."""
    tree = estimator.tree_
    nodes = []
    for i in range(tree.node_count):
        left = int(tree.children_left[i])
        if left == -1:
            counts = tree.value[i, 0]
            nodes.append(float(counts[1] / counts.sum()))
        else:
            nodes.append([int(tree.feature[i]), float(tree.threshold[i]),
                          left, int(tree.children_right[i])])
    return nodes


def train_model(dataset):
    rows = dataset["rows"]
    by_id = {row["id"]: row for row in rows}
    train_ids, test_ids = split_patients(rows)

    def arrays(ids):
        x = [[by_id[uid][col] for col in FEATURES] for uid in ids]
        y = [by_id[uid]["label"] for uid in ids]
        return np.asarray(x, dtype=float), np.asarray(y, dtype=int)

    x_train, y_train = arrays(train_ids)
    x_test, y_test = arrays(test_ids)
    # Nilai stabilitas dihitung di data latih saja. Data uji tidak dipakai memilih parameter.
    cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=SEED)
    fold_accuracy = []
    for fit, valid in cv.split(x_train, y_train):
        fold_model = RandomForestClassifier(**PARAMS).fit(x_train[fit], y_train[fit])
        fold_accuracy.append(float(fold_model.score(x_train[valid], y_train[valid])))
    forest = RandomForestClassifier(**PARAMS).fit(x_train, y_train)
    scores = forest.predict_proba(x_test)[:, 1]
    majority = Counter(map(int,y_train)).most_common(1)[0][0]
    return dict(
        method="rf-lab-chest-v1", sklearn=sklearn.__version__, seed=SEED,
        params=PARAMS, trees=[export_tree(tree) for tree in forest.estimators_],
        feature_importance=forest.feature_importances_.tolist(),
        train=dict(n=len(train_ids), high=int(y_train.sum()), accuracy=float(forest.score(x_train,y_train))),
        test=dict(n=len(test_ids), high=int(y_test.sum()), **summarize(y_test,scores)),
        baseline=float(np.mean(y_test==majority)), cv=fold_accuracy,
        predictions=[dict(id=uid, label=int(y), score=float(p), predicted=int(p>0.5))
                     for uid,y,p in zip(test_ids,y_test,scores)],
        data_version=dataset["data_version"],
    )


def predict_features(trained, features):
    """Prediksi dengan pohon yang sama seperti pada website."""
    x = np.asarray(features, dtype=np.float32)
    votes = []
    for nodes in trained["trees"]:
        i = 0
        while isinstance(nodes[i], list):
            feature, threshold, left, right = nodes[i]
            i = left if x[feature] <= threshold else right
        votes.append(nodes[i])
    return sum(votes)/len(votes)
