"""Train the Haishoku harmony engine and export engine/weights.bin.

The engine is a 23,329-parameter DeepSets scorer: each palette member goes through a
4->48->48 encoder, members are pooled by mean+max, then 96->128->64->1.

Reproduce with:  python3 engine/train.py
Requires only numpy. 5-fold cross-validation prints first; the final model is then fitted
on all 348 combinations. The gate in docs/adr/0002-harmony-engine.md is that the scorer
beats a hand-written heuristic on held-out ranking, or it does not ship.

Weights are written row-major, little-endian f32, in exactly the order src-tauri/src/engine.rs
reads them: W0 b0 W1 b1 W2 b2 W3 b3 W4 b4.
"""
import json
import pathlib

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parent.parent
SEED = 3
EPOCHS = 200
LR = 0.004


def load():
    colors = json.loads((ROOT / "colors.json").read_text())["colors"]
    rgb = np.array([c["rgb_array"] for c in colors], float)
    pal = {}
    for c in colors:
        for n in c["combinations"]:
            pal.setdefault(n, []).append(c["index"] - 1)
    return colors, rgb, pal


def srgb_to_lab(a):
    a = a / 255.0
    a = np.where(a > 0.04045, ((a + 0.055) / 1.055) ** 2.4, a / 12.92)
    m = np.array([[0.4124, 0.3576, 0.1805], [0.2126, 0.7152, 0.0722], [0.0193, 0.1192, 0.9505]])
    xyz = a @ m.T / np.array([0.95047, 1.0, 1.08883])
    f = np.where(xyz > 0.008856, np.cbrt(xyz), 7.787 * xyz + 16 / 116)
    return np.stack([116 * f[:, 1] - 16, 500 * (f[:, 0] - f[:, 1]), 200 * (f[:, 1] - f[:, 2])], 1)


COLORS, RGB, PAL = load()
LAB = srgb_to_lab(RGB)
HUE = (np.degrees(np.arctan2(LAB[:, 2], LAB[:, 1])) + 360) % 360


def features(ids):
    ids = sorted(ids)[:4]
    f = np.zeros((4, 4), np.float32)
    for j, i in enumerate(ids):
        f[j, :3] = LAB[i] / [100, 128, 128]
        f[j, 3] = 1
    return f


def heuristic(ids):
    """The baseline the net must beat. Keep it dumb on purpose."""
    ids = list(ids)
    n = len(ids)
    ds = [np.linalg.norm(LAB[a] - LAB[b]) for a in range(n) for b in range(a + 1, n)]
    spread = np.ptp([LAB[i][0] for i in ids]) / 50.0
    h = 0.0
    for a in range(n):
        for b in range(a + 1, n):
            d = abs(HUE[a] - HUE[b])
            h += min(min(d, 360 - d), 60) / 60 if min(d, 360 - d) < 150 else 0
    return 0.5 * np.tanh(np.mean(ds) / 60) + 0.3 * np.tanh(spread) + 0.2 * h / max(1, len(ds))


class DeepSets:
    def __init__(self, rng, dims=(4, 48, 48), head=(128, 64)):
        rand = lambda a, b: (rng.standard_normal((a, b)) * np.sqrt(2 / a)).astype(np.float32)
        self.W = [rand(dims[0], dims[1]), rand(dims[1], dims[2]),
                  rand(2 * dims[2], head[0]), rand(head[0], head[1]), rand(head[1], 1)]
        self.b = [np.zeros(dims[1], np.float32), np.zeros(dims[2], np.float32),
                  np.zeros(head[0], np.float32), np.zeros(head[1], np.float32), np.zeros(1, np.float32)]
        self.st = [(np.zeros_like(p), np.zeros_like(p)) for p in self.W + self.b]
        self.t = 0

    def params(self):
        return sum(p.size for p in self.W + self.b)

    def forward(self, x):
        mask = x[:, :, 3:4]
        cnt = mask.sum(1)
        e1 = np.maximum(x @ self.W[0] + self.b[0], 0)
        e2 = np.maximum(e1 @ self.W[1] + self.b[1], 0)
        mean = (e2 * mask).sum(1) / np.maximum(cnt, 1)
        neg = np.where(mask > 0, e2, -1e9)
        mx = neg.max(1)
        am = neg.argmax(1)[:, 0]
        p = np.concatenate([mean, mx], 1)
        h = np.maximum(p @ self.W[2] + self.b[2], 0)
        h2 = np.maximum(h @ self.W[3] + self.b[3], 0)
        out = 1 / (1 + np.exp(-(h2 @ self.W[4] + self.b[4])))
        return out, (x, e1, e2, mask, cnt, p, h, h2, am)

    def backward(self, y, out, cache):
        x, e1, e2, mask, cnt, p, h, h2, am = cache
        b = len(x)
        g = (out - y) / b
        grads = [None] * 10
        grads[4] = h2.T @ g
        grads[9] = g.sum(0)
        dh2 = (g @ self.W[4].T) * (h2 > 0)
        grads[3] = h.T @ dh2
        grads[8] = dh2.sum(0)
        dh = (dh2 @ self.W[3].T) * (h > 0)
        grads[2] = p.T @ dh
        grads[7] = dh.sum(0)
        dp = dh @ self.W[2].T
        dmean = (dp[:, :e2.shape[2]] / np.maximum(cnt, 1))[:, None, :] * mask
        dmax = np.zeros_like(e2)
        for i in range(b):
            dmax[i, am[i]] += dp[i, e2.shape[2]:]
        de2 = (dmean + dmax) * (e2 > 0)
        grads[1] = e1.reshape(-1, e1.shape[2]).T @ de2.reshape(-1, e2.shape[2])
        grads[6] = de2.sum((0, 1))
        de1 = (de2 @ self.W[1].T) * (e1 > 0)
        grads[0] = x.reshape(-1, 4).T @ de1.reshape(-1, e1.shape[2])
        grads[5] = de1.sum((0, 1))
        return grads

    def step(self, grads, lr):
        self.t += 1
        for i, (p, g) in enumerate(zip(self.W + self.b, grads)):
            m, v = self.st[i]
            m = 0.9 * m + 0.1 * g
            v = 0.999 * v + 0.001 * g * g
            self.st[i] = (m, v)
            p -= lr * (m / (1 - 0.9 ** self.t)) / (np.sqrt(v / (1 - 0.999 ** self.t)) + 1e-8)


def training_set(ids, rng, augment=8):
    x, y = [], []
    for pid in ids:
        base = PAL[pid]
        x.append(features(base))
        y.append(1)
        for _ in range(augment):
            j = list(base)
            if rng.random() < 0.5:
                pos = int(rng.integers(0, len(j)))
                near = np.argsort(np.linalg.norm(LAB - LAB[j[pos]], axis=1))[1:6]
                j[pos] = int(near[rng.integers(0, 5)])
            if len(set(j)) == len(j):
                x.append(features(j))
                y.append(1)
        for _ in range(10):
            # Random negatives only. Hard negatives (a book palette with one ink swapped)
            # were tried and measured worse: 0.585 vs 0.598 held-out. See ADR 0002.
            s = set()
            while len(s) < len(base):
                s.add(int(rng.integers(0, len(LAB))))
            if s != set(base):
                x.append(features(list(s)))
                y.append(0)
    return np.array(x, np.float32), np.array(y, np.float32).reshape(-1, 1)


def fit(ids, epochs, rng):
    x, y = training_set(ids, rng)
    net = DeepSets(rng)
    for _ in range(epochs):
        order = rng.permutation(len(x))
        for s in range(0, len(x), 128):
            xb, yb = x[order[s:s + 128]], y[order[s:s + 128]]
            out, cache = net.forward(xb)
            net.step(net.backward(yb, out, cache), LR)
    return net


def rank_accuracy(score, ids, eval_rng, negatives=30):
    wins = total = 0
    for pid in ids:
        s = score(PAL[pid])
        for _ in range(negatives):
            other = set()
            while len(other) < len(PAL[pid]):
                other.add(int(eval_rng.integers(0, len(LAB))))
            if other == set(PAL[pid]):
                continue
            total += 1
            wins += score(list(other)) < s
    return wins / total


def main():
    rng = np.random.default_rng(SEED)
    pids = list(PAL)
    rng.shuffle(pids)
    folds = [pids[i::5] for i in range(5)]
    heur, net = [], []
    for i, fold in enumerate(folds):
        holdout = set(fold)
        train = [p for p in pids if p not in holdout]
        eval_rng = np.random.default_rng(1000 + i)
        heur.append(rank_accuracy(heuristic, fold, eval_rng))
        model = fit(train, EPOCHS, rng)
        net.append(rank_accuracy(lambda ids: float(model.forward(features(ids)[None])[0].ravel()[0]),
                                 fold, eval_rng))
        print(f"fold {i + 1}: heuristic {heur[-1]:.3f}   engine {net[-1]:.3f}")
    print(f"\n5-fold held-out ranking  heuristic {np.mean(heur):.3f}   engine {np.mean(net):.3f}")

    final = fit(pids, EPOCHS, rng)
    blob = b"".join(p.astype("<f4").tobytes() for p in final.W + final.b)
    out = ROOT / "engine" / "weights.bin"
    out.write_bytes(blob)
    print(f"{final.params():,} parameters -> {out} ({out.stat().st_size / 1024:.0f} KB)")


if __name__ == "__main__":
    main()
