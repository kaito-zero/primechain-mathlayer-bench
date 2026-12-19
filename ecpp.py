#!/usr/bin/env python3
"""C4: an ECPP primality certificate for a large prime picked from the previous block hash."""
import json, statistics, sys
import bench as B

N = int(sys.argv[1]) if len(sys.argv) > 1 else 8
bl = B.blocks(3000000, N)
out = {}
for bits in (256, 384, 512):
    ft, vt, sz = [], [], []
    for prev, p in bl:
        seed = B.h(prev, "ecpp")
        x = B.h(seed, 1) << 256 | B.h(seed, 2)
        q = B.pari.nextprime((x % (1 << bits)) | (1 << (bits - 1)))
        cert, tf = B.timed(B.pari.primecert, q)
        ok, tv = B.timed(B.pari.primecertisvalid, cert)
        assert int(ok) == 1
        ft.append(tf); vt.append(tv); sz.append(len(str(cert)) * 0.415)  # decimal digits to bytes
    out[bits] = {"find": B.summarize(ft), "verify": B.summarize(vt),
                 "find_over_verify": round(statistics.median(ft) / statistics.median(vt), 2),
                 "cert_bytes_median": int(statistics.median(sz))}
    print(bits, out[bits], flush=True)
json.dump(out, open("ecpp.json", "w"), indent=1)
