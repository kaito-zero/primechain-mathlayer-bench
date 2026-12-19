#!/usr/bin/env python3
"""C5: elliptic curves over Q by conductor, in a window chosen by the previous block hash.

Find: search Weierstrass models y^2 + a1 xy + a3 y = x^3 + a2 x^2 + a4 x + a6
      (a1, a3 in {0, 1}, a2 in {-1, 0, 1}) in shells of growing |a4|, keep the
      curves whose conductor lands in [W, W + width), and collect distinct
      isogeny classes until n are found or the search budget runs out.
Check: for each class in the block: the model is minimal, the conductor by
       Tate's algorithm is in the window, and the full isogeny class (Velu) is
       the one carried.

The search is one reasonable method, not the only one. It finds curves with
small coefficients first; classes whose smallest model has large coefficients
are out of its reach.
"""
import argparse, hashlib, json, statistics, time
import numpy as np
import cypari2

pari = cypari2.Pari()
pari.allocatemem(1 << 30, silent=True)

FLOOR = 500_000          # Cremona's tables are complete below this
RANGE = 4_500_000        # windows start in [FLOOR, FLOOR + RANGE)
HEADS = [(a1, a2, a3) for a1 in (0, 1) for a2 in (-1, 0, 1) for a3 in (0, 1)]


def h(*parts):
    m = hashlib.sha256()
    for x in parts:
        m.update(str(x).encode()); m.update(b"|")
    return int.from_bytes(m.digest(), "big")


def window(seed):
    return FLOOR + seed % RANGE


def a4_order(A):
    yield 0
    for k in range(1, A + 1):
        yield k
        yield -k


def class_key(E):
    """canonical name of the isogeny class: smallest minimal model in it."""
    cl = pari.ellisomat(E, 0, 1)[0]
    models = []
    for c in cl:
        F = pari.ellminimalmodel(pari.ellinit(c))
        models.append(tuple(int(F[i]) for i in range(5)))
    return min(models, key=lambda m: (max(abs(x) for x in m), m)), len(models)


def find(W, width, n, T, A, budget):
    """returns list of (elapsed_s, key, size, conductor) in the order found."""
    t0 = time.perf_counter()
    hi_delta = T * (W + width)
    found, seen_keys, tested = [], set(), 0
    for a4 in a4_order(A):
        C = int(((4 * abs(a4) ** 3 + hi_delta / 16) / 27) ** 0.5) + 2
        a6 = np.arange(-C, C + 1, dtype=np.int64)
        for a1, a2, a3 in HEADS:
            b2 = a1 * a1 + 4 * a2
            b4 = 2 * a4 + a1 * a3
            b6 = a3 * a3 + 4 * a6
            b8 = a1 * a1 * a6 + 4 * a2 * a6 - a1 * a3 * a4 + a2 * a3 * a3 - a4 * a4
            D = -b2 * b2 * b8 - 8 * b4 ** 3 - 27 * b6 * b6 + 9 * b2 * b4 * b6
            aD = np.abs(D)
            idx = np.nonzero((aD >= W) & (aD <= hi_delta))[0]
            for j in idx:
                if time.perf_counter() - t0 > budget:
                    return found, tested, True
                tested += 1
                E = pari.ellinit([a1, a2, a3, a4, int(a6[j])])
                N = int(pari.ellglobalred(E)[0])
                if W <= N < W + width:
                    key, size = class_key(E)
                    if key not in seen_keys:
                        seen_keys.add(key)
                        found.append((time.perf_counter() - t0, key, size, N))
                        if len(found) >= n:
                            return found, tested, False
    return found, tested, True


def check(W, width, key, size):
    """verify one carried class given its smallest minimal model."""
    E = pari.ellinit(list(key))
    F = pari.ellminimalmodel(E)
    if tuple(int(F[i]) for i in range(5)) != tuple(key):
        return False
    N = int(pari.ellglobalred(E)[0])
    if not (W <= N < W + width):
        return False
    cl = pari.ellisomat(E, 0, 1)[0]
    if len(cl) != size:
        return False
    # every curve in the class has the same conductor and a minimal model no smaller than key
    for c in cl:
        G = pari.ellminimalmodel(pari.ellinit(c))
        if int(pari.ellglobalred(G)[0]) != N:
            return False
        g = tuple(int(G[i]) for i in range(5))
        if (max(abs(x) for x in g), g) < (max(abs(x) for x in key), tuple(key)):
            return False
    return True


def cert_bytes(key, size):
    # the block carries the smallest minimal model; the rest of the class is recomputed
    return sum(max(1, (abs(x).bit_length() + 8) // 8) for x in key) + 1


def one(job):
    """one block in a fresh process, so a long search never slows the next one."""
    width, b, a = job
    seed = h("block", b)
    W = window(seed)
    found, tested, stalled = find(W, width, a.n, a.T, a.A, a.budget)
    checks = []
    for _, key, size, N in found:
        t = time.perf_counter()
        ok = check(W, width, key, size)
        checks.append(time.perf_counter() - t)
        assert ok, (W, width, key)
    return {"width": width, "block": b, "W": W, "tested": tested, "stalled": stalled,
            "times": [round(x[0], 3) for x in found],
            "sizes": [x[2] for x in found], "conductors": [x[3] for x in found],
            "check_ms": [round(c * 1e3, 3) for c in checks],
            "cert_bytes": [cert_bytes(x[1], x[2]) for x in found]}


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--windows", type=int, default=12)
    ap.add_argument("--widths", default="2000,20000")
    ap.add_argument("--n", type=int, default=16)
    ap.add_argument("--T", type=int, default=64, help="search |disc| up to T * (W + width)")
    ap.add_argument("--A", type=int, default=3000, help="largest |a4| searched")
    ap.add_argument("--budget", type=float, default=60.0, help="seconds per block")
    ap.add_argument("--out", default="conductor.jsonl")
    a = ap.parse_args()
    import multiprocessing as mp
    jobs = [(width, b, a) for width in [int(x) for x in a.widths.split(",")] for b in range(a.windows)]
    with open(a.out, "w") as f, mp.get_context("spawn").Pool(1, maxtasksperchild=1) as pool:
        for rec in pool.imap(one, jobs):
            f.write(json.dumps(rec) + "\n"); f.flush()
            t = rec["times"]
            print(rec["width"], rec["block"], rec["W"], "found", len(t), "stalled", rec["stalled"],
                  "t16", t[15] if len(t) > 15 else None, "t64", t[63] if len(t) > 63 else None,
                  "t256", t[255] if len(t) > 255 else None, flush=True)
