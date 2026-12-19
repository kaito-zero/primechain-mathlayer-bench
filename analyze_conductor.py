import json, statistics as st, math
import cypari2
pari = cypari2.Pari()
rows = [json.loads(l) for l in open("conductor.jsonl")]
out = {}
for w in sorted(set(r["width"] for r in rows)):
    R = [r for r in rows if r["width"] == w]
    d = {"windows": len(R)}
    for n in (16, 64, 256):
        ts = [r["times"][n - 1] for r in R if len(r["times"]) >= n]
        d[f"reached_{n}"] = len(ts)
        if ts:
            d[f"t{n}"] = {"median_s": round(st.median(ts), 2), "min_s": round(min(ts), 2),
                          "max_s": round(max(ts), 2), "max_over_min": round(max(ts) / min(ts), 1)}
    d["found_in_budget"] = sorted(len(r["times"]) for r in R)
    ch = [c for r in R for c in r["check_ms"]]
    d["check_ms"] = {"median": round(st.median(ch), 3), "p90": round(sorted(ch)[int(len(ch) * .9)], 3),
                     "max": round(max(ch), 1), "count": len(ch)}
    d["cert_bytes_median"] = st.median([b for r in R for b in r["cert_bytes"]])
    conds = [N for r in R for N in r["conductors"]]
    d["prime_conductor_share"] = round(sum(1 for N in conds if pari.isprime(N)) / len(conds), 3)
    d["class_size_dist"] = {s: sum(1 for r in R for x in r["sizes"] if x == s) for s in sorted(set(x for r in R for x in r["sizes"]))}
    # cost per class vs window position (log-log slope of t_n against W)
    n = 256 if d.get("reached_256") == len(R) else 64
    xs = [math.log(r["W"]) for r in R if len(r["times"]) >= n]
    ys = [math.log(r["times"][n - 1]) for r in R if len(r["times"]) >= n]
    mx, my = st.mean(xs), st.mean(ys)
    d[f"slope_log_t{n}_vs_log_W"] = round(sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / sum((x - mx) ** 2 for x in xs), 2)
    out[w] = d
json.dump(out, open("conductor_summary.json", "w"), indent=1)
print(json.dumps(out, indent=1))
