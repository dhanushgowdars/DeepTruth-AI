# threshold_sweep.py
import numpy as np, csv, os
from sklearn.metrics import precision_recall_fscore_support, roc_auc_score

CSV = os.path.join(os.path.dirname(__file__), "preds.csv")
rows = []
with open(CSV) as f:
    r=csv.DictReader(f)
    for line in r:
        if line["prob"]=="":
            continue
        rows.append((line["path"], float(line["prob"]), int(line["label"])))
        
paths, probs, ys = zip(*rows)
probs = np.array(probs); ys = np.array(ys)

ths = np.linspace(0,1,101)
best = ("none", 0.0, 0.0, 0.0)
for t in ths:
    preds = (probs >= t).astype(int)
    prec, rec, f1, _ = precision_recall_fscore_support(ys, preds, average='binary', zero_division=0)
    if f1 > best[1]:
        best = (t, f1, prec, rec)
print("Best threshold by F1:", best)
print("AUC:", roc_auc_score(ys, probs))
