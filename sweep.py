#!/usr/bin/env python3
"""Knob sweeps: how each candidate's find and verify cost move with its lever."""
import json, statistics, sys, time
import bench as B

N = int(sys.argv[1]) if len(sys.argv) > 1 else 10
bl = B.blocks(3000000, N)
out = {"blocks": N, "first_prime": bl[0][1], "C1_K": {}, "C2_bits": {}, "C3_bits": {}}


def row(ft, vt, sz):
    return {"find": B.summarize(ft), "verify": B.summarize(vt),
            "find_over_verify": round(statistics.median(ft) / statistics.median(vt), 2),
            "cert_bytes_median": int(statistics.median(sz))}


# C1: field degree K
for K in (4, 8, 12):
    ft, vt, sz = [], [], []
    for prev, p in bl:
        it, tf = B.timed(B.c1_find, p, K)
        ok, tv = B.timed(B.c1_verify, p, it)
        assert ok
        ft.append(tf); vt.append(tv); sz.append(B.c1_size(it))
    out["C1_K"][K] = row(ft, vt, sz)
    print("C1", K, out["C1_K"][K], flush=True)

# C2: curves over a prime of b bits chosen from the previous block hash
for bits in (64, 128, 192):
    ft, vt, sz = [], [], []
    for prev, p in bl:
        seed = B.h(prev)
        q = int(B.pari.nextprime((seed % (1 << bits)) | (1 << (bits - 1))))
        (it, _), tf = B.timed(B.c2_find, q, seed, 4)
        ok, tv = B.timed(B.c2_verify, q, seed, it)
        assert ok
        ft.append(tf); vt.append(tv); sz.append(B.c2_size(it))
    out["C2_bits"][bits] = row(ft, vt, sz)
    print("C2", bits, out["C2_bits"][bits], flush=True)

# C3: discriminant size
for bits in (60, 80, 100):
    ft, vt, sz = [], [], []
    for prev, p in bl:
        seed = B.h(prev)
        it, tf = B.timed(B.c3_find, seed, 1, bits)
        ok, tv = B.timed(B.c3_verify, seed, it, bits)
        assert ok
        ft.append(tf); vt.append(tv); sz.append(B.c3_size(it))
    out["C3_bits"][bits] = row(ft, vt, sz)
    print("C3", bits, out["C3_bits"][bits], flush=True)

json.dump(out, open("sweep.json", "w"), indent=1)
