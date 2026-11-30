"""Collect the numbers quoted in reports/02-harmony-engine-paper.qmd.

Runs the same protocol as train.py (seed 3, 5-fold, 30 random negatives per held-out
combination, 200 epochs) and writes CSV/JSON under reports/data/. It never writes
engine/weights.bin — train.py owns that file.

Calibration is measured the only way that means anything: each fold's model scores the
combinations it was not trained on. Scoring the final model on its own training palettes
gives a median near 1.0, which measures memorisation, not plausibility.

    python3 engine/collect_metrics.py

Runtime is dominated by the five cross-validation fits plus one final fit; expect ~15 minutes.
"""
import csv
import json
import pathlib
import sys

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import train as T  # noqa: E402  (module-level data load only; main() is guarded)

OUT = pathlib.Path(__file__).resolve().parent.parent / "reports" / "data"


def score_of(model, ids):
    return float(model.forward(T.features(ids)[None])[0].ravel()[0])


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(T.SEED)
    pids = list(T.PAL)
    rng.shuffle(pids)
    folds = [pids[i::5] for i in range(5)]

    rows, oof = [], {}
    for i, fold in enumerate(folds):
        holdout = set(fold)
        train_ids = [p for p in pids if p not in holdout]
        eval_rng = np.random.default_rng(1000 + i)
        heuristic = T.rank_accuracy(T.heuristic, fold, eval_rng)
        model = T.fit(train_ids, T.EPOCHS, rng)
        engine = T.rank_accuracy(lambda ids: score_of(model, ids), fold, eval_rng)
        for pid in fold:
            oof[pid] = score_of(model, T.PAL[pid])
        rows.append(
            {
                "fold": i + 1,
                "held_out": len(fold),
                "heuristic": round(heuristic, 4),
                "engine": round(engine, 4),
                "margin": round(engine - heuristic, 4),
            }
        )
        print(f"fold {i + 1}: heuristic {heuristic:.3f}  engine {engine:.3f}", flush=True)

    final = T.fit(pids, T.EPOCHS, rng)
    train_scores = {p: score_of(final, T.PAL[p]) for p in sorted(T.PAL)}

    with (OUT / "scores.csv").open("w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["combination", "oof", "train"])
        for p in sorted(oof):
            w.writerow([p, f"{oof[p]:.6f}", f"{train_scores[p]:.6f}"])

    oof_vals = np.array([oof[p] for p in sorted(oof)])
    train_vals = np.array([train_scores[p] for p in sorted(train_scores)])

    layer_sizes = [
        ("member encoder W0", 4 * 48), ("b0", 48),
        ("encoder W1", 48 * 48), ("b1", 48),
        ("head W2", 96 * 128), ("b2", 128),
        ("head W3", 128 * 64), ("b3", 64),
        ("output W4", 64 * 1), ("b4", 1),
    ]
    summary = {
        "seed": T.SEED,
        "epochs": T.EPOCHS,
        "learning_rate": T.LR,
        "combinations": len(T.PAL),
        "inks": len(T.LAB),
        "parameters": final.params(),
        "weights_bytes": sum(p.size for p in final.W + final.b) * 4,
        "heuristic_mean": round(float(np.mean([r["heuristic"] for r in rows])), 4),
        "engine_mean": round(float(np.mean([r["engine"] for r in rows])), 4),
        "heuristic_sd": round(float(np.std([r["heuristic"] for r in rows], ddof=1)), 4),
        "engine_sd": round(float(np.std([r["engine"] for r in rows], ddof=1)), 4),
        "fold_wins": sum(1 for r in rows if r["engine"] > r["heuristic"]),
        "median_oof": round(float(np.median(oof_vals)), 4),
        "share_oof_below_0_10": round(float(np.mean(oof_vals < 0.10)), 4),
        "median_train": round(float(np.median(train_vals)), 4),
        "share_train_below_0_10": round(float(np.mean(train_vals < 0.10)), 4),
        "layers": [{"name": n, "weights": s} for n, s in layer_sizes],
    }
    (OUT / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")

    with (OUT / "folds.csv").open("w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)

    print(json.dumps({k: v for k, v in summary.items() if k != "layers"}, indent=2))


if __name__ == "__main__":
    main()
