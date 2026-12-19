#!/usr/bin/env python3
"""Math layer benchmark for PrimeChain Next.

Compares three candidate kinds of per-block "evidence work":
  C1  field generators: a primitive element of GF(q) for q = p^k, k = 1..K,
      with the factorization of q - 1 as the certificate
  C2  elliptic curve isogeny classes over F_p: curves picked from the previous
      block hash until M distinct traces (isogeny classes) are found;
      certificate = curve index, trace, a point and its order
  C3  class groups of imaginary quadratic fields: M discriminants of a given
      size picked from the previous block hash, class group computed

For each candidate it measures, per block: time to find, time to verify,
certificate size, and how much the find time varies from block to block.

Blocks are consecutive primes, as on the chain. The previous block hash is a
stand-in: SHA-256 of the previous prime.
"""
import argparse, hashlib, json, statistics, time
import cypari2

pari = cypari2.Pari()
pari.allocatemem(1 << 30, silent=True)


def h(*parts):
    m = hashlib.sha256()
    for x in parts:
        m.update(str(x).encode())
        m.update(b"|")
    return int.from_bytes(m.digest(), "big")


def nbytes(n):
    n = abs(int(n))
    return max(1, (n.bit_length() + 7) // 8)


def blocks(start, count):
    """count consecutive (prev_prime, prime) pairs starting near start."""
    p = int(pari.nextprime(start))
    out = []
    for _ in range(count):
        q = int(pari.nextprime(p + 1))
        out.append((p, q))
        p = q
    return out


# ---------- C1: field generators ----------
def c1_find(p, K):
    items = []
    for k in range(1, K + 1):
        q = pari(p) ** k
        fac = pari.factor(q - 1)
        if k == 1:
            g = pari.znprimroot(p).lift()
            items.append((k, [int(g)], fac))
        else:
            # canonical field: the polynomial pari.ffinit gives for (p, k)
            pol = pari.ffinit(p, k)
            a = pari.ffgen(pol)
            g = pari.ffprimroot(a)
            items.append((k, [int(c) for c in pari.Vec(pari("(g)->g.pol")(g))], fac, pol))
    return items


def c1_verify(p, items):
    for it in items:
        k, coeffs, fac = it[0], it[1], it[2]
        q = pari(p) ** k
        primes = [int(x) for x in fac[0]]
        exps = [int(x) for x in fac[1]]
        prod = 1
        for r, e in zip(primes, exps):
            if not pari.ispseudoprime(r):  # chain would need a prime certificate here
                return False
            prod *= r ** e
        if prod != q - 1:
            return False
        if k == 1:
            g = pari.Mod(coeffs[0], p)
            one = pari.Mod(1, p)
        else:
            pol = it[3]
            a = pari.ffgen(pol)
            g = pari.subst(pari.Pol(coeffs), "x", a)
            one = a ** 0
        for r in primes:
            if g ** ((q - 1) // r) == one:
                return False
    return True


def c1_size(items):
    s = 0
    for it in items:
        k, coeffs, fac = it[0], it[1], it[2]
        s += 1 + sum(nbytes(c) for c in coeffs)
        s += sum(nbytes(r) + 1 for r in fac[0])
    return s


# ---------- C2: isogeny classes over F_p ----------
def c2_find(p, seed, M, max_tries=100000):
    seen = {}
    i = 0
    while len(seen) < M and i < max_tries:
        a = h(seed, i, "a") % p
        b = h(seed, i, "b") % p
        i += 1
        if (4 * a ** 3 + 27 * b ** 2) % p == 0:
            continue
        E = pari.ellinit([a, b], p)
        N = int(pari.ellcard(E))
        t = p + 1 - N
        if t in seen:
            continue
        P = pari.random(E) if False else _point(E, p, seed, i)
        fac = pari.factor(N)  # carried in the certificate so a verifier never factors
        seen[t] = (i - 1, N, P, fac)
    return seen, i


def _point(E, p, seed, i):
    # deterministic point: smallest x from the hash that lands on the curve
    j = 0
    while True:
        x = h(seed, i, "x", j) % p
        y2 = (x ** 3 + int(E[3]) * x + int(E[4])) % p
        if y2 == 0 or pari.kronecker(y2, p) == 1:
            y = int(pari.sqrt(pari.Mod(y2, p)).lift()) if y2 else 0
            return [x, y]
        j += 1


def c2_verify(p, seed, found):
    lo = p + 1 - 2 * int(pari.sqrtint(p)) - 2
    hi = p + 1 + 2 * int(pari.sqrtint(p)) + 2
    for t, (i, N, P, fac) in found.items():
        a = h(seed, i, "a") % p
        b = h(seed, i, "b") % p
        E = pari.ellinit([a, b], p)
        if not pari.ellisoncurve(E, P):
            return False
        if pari.ellmul(E, P, N) != [0]:
            return False
        rs = [int(r) for r in fac[0]]
        if any(not pari.ispseudoprime(r) for r in rs):
            return False
        o = int(pari.ellorder(E, P, [N, fac]))
        # Mestre-style check: the order of P has one multiple in the Hasse interval
        m = (lo + o - 1) // o * o
        mult = [x for x in range(m, hi + 1, o)]
        if mult != [N]:
            # ambiguous: the chain would ask for a second point or the twist;
            # count it as needing a full recount
            if int(pari.ellcard(E)) != N:
                return False
    return True


def c2_size(found):
    return sum(4 + nbytes(t) + 2 * nbytes(P[0]) + sum(nbytes(r) + 1 for r in fac[0])
               for t, (i, N, P, fac) in found.items())


# ---------- C3: class groups ----------
def fundamental_neg(x, bits):
    """deterministic fundamental discriminant D < 0 with |D| about 2^bits."""
    n = (x % (1 << bits)) | (1 << (bits - 1))
    while True:
        D = -n
        if pari.isfundamental(D):
            return int(D)
        n += 1


def c3_find(seed, M, bits):
    out = []
    for i in range(M):
        D = fundamental_neg(h(seed, i, "D"), bits)
        cg = pari.quadclassunit(D)  # class number, cyclic structure, generators (GRH)
        out.append((D, int(cg[0]), [int(c) for c in cg[1]]))
    return out


def c3_verify(seed, items, bits):
    # No short certificate for a class number is known in general: an honest
    # verifier recomputes it (here with the same subexponential, GRH based
    # algorithm; an unconditional proof costs far more).
    for i, (D, hD, cyc) in enumerate(items):
        if D != fundamental_neg(h(seed, i, "D"), bits):
            return False
        if int(pari.quadclassunit(D)[0]) != hD:
            return False
    return True


def c3_size(items):
    return sum(nbytes(D) + nbytes(hD) + sum(nbytes(c) for c in cyc) for D, hD, cyc in items)


# ---------- runner ----------
def timed(f, *a):
    t = time.perf_counter()
    r = f(*a)
    return r, time.perf_counter() - t


def summarize(xs):
    xs = sorted(xs)
    med = statistics.median(xs)
    return {
        "median_ms": round(med * 1e3, 3),
        "p10_ms": round(xs[len(xs) // 10] * 1e3, 3),
        "p90_ms": round(xs[(len(xs) * 9) // 10] * 1e3, 3),
        "max_ms": round(xs[-1] * 1e3, 3),
        "max_over_median": round(xs[-1] / med, 2) if med > 0 else None,
    }


def run(scale, nblocks, K, M2, M3, bits):
    res = {"scale": scale, "blocks": nblocks}
    bl = blocks(scale, nblocks)
    res["first_prime"] = bl[0][1]
    for name in ("C1", "C2", "C3"):
        ft, vt, sz, ok, extra = [], [], [], True, []
        for prev, p in bl:
            seed = h(prev)
            if name == "C1":
                it, tf = timed(c1_find, p, K)
                v, tv = timed(c1_verify, p, it)
                s = c1_size(it)
            elif name == "C2":
                (it, tries), tf = timed(c2_find, p, seed, M2)
                v, tv = timed(c2_verify, p, seed, it)
                s = c2_size(it)
                extra.append(tries)
            else:
                it, tf = timed(c3_find, seed, M3, bits)
                v, tv = timed(c3_verify, seed, it, bits)
                s = c3_size(it)
            ft.append(tf); vt.append(tv); sz.append(s); ok = ok and bool(v)
        r = {"find": summarize(ft), "verify": summarize(vt),
             "find_over_verify": round(statistics.median(ft) / statistics.median(vt), 2),
             "cert_bytes_median": int(statistics.median(sz)), "all_verified": ok}
        if extra:
            r["curves_tried_median"] = int(statistics.median(extra))
        res[name] = r
    return res


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--scales", default="3000000,1000000000,1000000000000")
    ap.add_argument("--blocks", type=int, default=30)
    ap.add_argument("--K", type=int, default=6, help="C1: field degrees 1..K")
    ap.add_argument("--M2", type=int, default=16, help="C2: isogeny classes per block")
    ap.add_argument("--M3", type=int, default=4, help="C3: class groups per block")
    ap.add_argument("--bits", type=int, default=100, help="C3: discriminant size")
    ap.add_argument("--out", default="results.json")
    a = ap.parse_args()
    all_res = []
    for s in a.scales.split(","):
        r = run(int(s), a.blocks, a.K, a.M2, a.M3, a.bits)
        print(json.dumps(r), flush=True)
        all_res.append(r)
    params = {"K": a.K, "M2": a.M2, "M3": a.M3, "bits": a.bits, "blocks": a.blocks}
    json.dump({"params": params, "results": all_res}, open(a.out, "w"), indent=1)
