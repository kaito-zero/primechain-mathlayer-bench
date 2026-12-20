#!/usr/bin/env python3
"""C6: isogeny classes of prime conductor in a window chosen by the previous block hash.

Find: c/primegen lists models whose discriminant is +-p, p prime in [W, W + width)
      (such a model is minimal and has conductor p), in shells of growing |a4|;
      each new model is named by its isogeny class (smallest minimal model) until
      n distinct classes are found or the budget runs out.
Check: as for C5 (minimal model, conductor in the window, full isogeny class),
       plus primality of the conductor.

Curves of prime conductor p whose minimal discriminant is a higher power of p are
not searched for; they are rare.
"""
import argparse, json, os, select, subprocess, time
import conductor as C

HERE = os.path.dirname(os.path.abspath(__file__))
GEN = os.path.join(HERE, "c", "primegen")


def find(W, width, n, A, budget):
    t0 = time.perf_counter()
    p = subprocess.Popen([GEN, str(W), str(width), str(A)], stdout=subprocess.PIPE, text=True, bufsize=1)
    seen_models, keys, found, models = set(), set(), [], 0
    stalled = True
    try:
        while True:
            left = budget - (time.perf_counter() - t0)
            if left <= 0:
                break
            r, _, _ = select.select([p.stdout], [], [], left)
            if not r:
                break
            line = p.stdout.readline()
            if not line:
                break  # search space exhausted
            a = tuple(int(x) for x in line.split()[:5])
            if a in seen_models:
                continue
            seen_models.add(a)
            models += 1
            E = C.pari.ellinit(list(a))
            key, size = C.class_key(E)
            if key in keys:
                continue
            keys.add(key)
            N = abs(int(line.split()[5]))
            found.append((time.perf_counter() - t0, key, size, N))
            if len(found) >= n:
                stalled = False
                break
    finally:
        p.kill(); p.wait()
    return found, models, stalled


def check(W, width, key, size, N):
    if not C.pari.isprime(N):
        return False
    return C.check(W, width, key, size)


def one(job):
    floor, width, b, n, A, budget = job
    seed = C.h("block", b, floor)
    W = floor + seed % floor
    found, models, stalled = find(W, width, n, A, budget)
    checks = []
    for _, key, size, N in found:
        t = time.perf_counter()
        ok = check(W, width, key, size, N)
        checks.append(time.perf_counter() - t)
        assert ok, (W, width, key)
    return {"floor": floor, "width": width, "block": b, "W": W, "models": models, "stalled": stalled,
            "times": [round(x[0], 4) for x in found], "sizes": [x[2] for x in found],
            "check_ms": [round(c * 1e3, 4) for c in checks]}


if __name__ == "__main__":
    import multiprocessing as mp
    ap = argparse.ArgumentParser()
    ap.add_argument("--floors", default="300000000,10000000000,1000000000000")
    ap.add_argument("--widths", default="1000000,10000,100")
    ap.add_argument("--windows", type=int, default=8)
    ap.add_argument("--n", type=int, default=64)
    ap.add_argument("--A", type=int, default=3000000)
    ap.add_argument("--budget", type=float, default=30.0)
    ap.add_argument("--out", default="prime_conductor.jsonl")
    a = ap.parse_args()
    jobs = [(int(f), int(w), b, a.n, a.A, a.budget)
            for f in a.floors.split(",") for w in a.widths.split(",") for b in range(a.windows)]
    with open(a.out, "w") as f, mp.get_context("spawn").Pool(1, maxtasksperchild=1) as pool:
        for rec in pool.imap(one, jobs):
            f.write(json.dumps(rec) + "\n"); f.flush()
            t = rec["times"]
            print(rec["floor"], rec["width"], rec["block"], "found", len(t), "stalled", rec["stalled"],
                  "t1", t[0] if t else None, "t8", t[7] if len(t) > 7 else None,
                  "t64", t[63] if len(t) > 63 else None, flush=True)
