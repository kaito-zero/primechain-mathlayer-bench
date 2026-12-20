import json, statistics as st
rows = [json.loads(l) for l in open("prime_conductor.jsonl")]
out = {}
for f in sorted(set(r["floor"] for r in rows)):
    for w in sorted(set(r["width"] for r in rows), reverse=True):
        R = [r for r in rows if r["floor"] == f and r["width"] == w]
        cnt = [len(r["times"]) for r in R]
        last = [r["times"][-1] for r in R if r["times"]]
        d = {"windows": len(R), "classes_min": min(cnt), "classes_median": st.median(cnt), "classes_max": max(cnt),
             "time_to_last_median_s": round(st.median(last), 3) if last else None,
             "time_to_last_max_s": round(max(last), 3) if last else None}
        for n in (1, 4, 8, 16, 32, 64):
            ts = [r["times"][n - 1] for r in R if len(r["times"]) >= n]
            d[f"n{n}"] = {"windows_ok": len(ts), "median_s": round(st.median(ts), 4) if ts else None,
                          "max_s": round(max(ts), 4) if ts else None}
        ch = [c for r in R for c in r["check_ms"]]
        d["check_ms_median"] = round(st.median(ch), 4) if ch else None
        out[f"{f}|{w}"] = d
json.dump(out, open("prime_conductor_summary.json", "w"), indent=1)
for k, d in out.items():
    print(k, "classes", d["classes_min"], d["classes_median"], d["classes_max"], "last med/max", d["time_to_last_median_s"], d["time_to_last_max_s"],
          "| n4", d["n4"], "| n8", d["n8"], "| n16", d["n16"], "| check", d["check_ms_median"])
