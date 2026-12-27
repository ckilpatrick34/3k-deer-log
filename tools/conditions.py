#!/usr/bin/env python3
"""Does the weather predict deer here? Builds one row per camera, day and sit, fits a small model, and tests it on days it had not seen."""
import csv, json, math, pathlib, sys
from datetime import date, datetime as D, timedelta as T
import numpy as np
R = pathlib.Path(__file__).resolve().parent.parent; S = R / "source"; LAT, LON = 32.855, -90.406
def hours():
    """Average of three airports around Yazoo City (Jackson, Greenwood, Vicksburg-Tallulah side), hourly."""
    H = {}
    for f in (S / "weather").glob("*.csv"):
        for r in csv.DictReader(open(f)):
            t = (D.fromisoformat(r["valid"]) + T(minutes=30)).replace(minute=0); h = H.setdefault(t, {k: [] for k in ("t", "u", "v", "s", "p", "r")})
            g = lambda k: None if r[k] in ("M", "") else float(r[k])
            if g("tmpf") is not None: h["t"].append(g("tmpf"))
            if g("alti") is not None: h["p"].append(g("alti"))
            if g("p01i") is not None: h["r"].append(g("p01i"))
            if g("sknt") is not None:
                h["s"].append(g("sknt") * 1.15078)
                if g("drct") is not None and g("sknt") > 0: a = math.radians(g("drct")); h["u"].append(g("sknt") * math.sin(a)); h["v"].append(g("sknt") * math.cos(a))
    m = lambda x: sum(x) / len(x) if x else None
    return {t: {"t": m(h["t"]), "p": m(h["p"]), "r": m(h["r"]) or 0, "s": m(h["s"]), "d": (math.degrees(math.atan2(m(h["u"]), m(h["v"]))) % 360) if h["u"] else None} for t, h in H.items()}
def utc_off(d): return -5 if d < date(2026, 11, 1) else -6
def sun(d):
    r = math.pi / 180; jd = D(d.year, d.month, d.day, 12).timestamp(); n = (date(d.year, d.month, d.day) - date(2000, 1, 1)).days
    J = n - LON / 360; M = (357.5291 + .98560028 * J) % 360; C = 1.9148 * math.sin(M * r) + .02 * math.sin(2 * M * r); L = (M + C + 282.9372) % 360
    tr = .0053 * math.sin(M * r) - .0069 * math.sin(2 * L * r); de = math.asin(math.sin(L * r) * math.sin(23.44 * r))
    w = math.degrees(math.acos((math.sin(-.833 * r) - math.sin(LAT * r) * math.sin(de)) / (math.cos(LAT * r) * math.cos(de))))
    noon = D(d.year, d.month, d.day, 12) + T(days=J - n + tr, hours=utc_off(d)); return noon - T(days=w / 360), noon + T(days=w / 360)
def moon(d):  # share of the moon lit
    age = ((D(d.year, d.month, d.day, 18) - D(2000, 1, 6, 18, 14)).total_seconds() / 86400) % 29.530588853
    return (1 - math.cos(2 * math.pi * age / 29.530588853)) / 2
SITS = [("Morning", 5, 10), ("Midday", 10, 15), ("Evening", 15, 20)]
W8 = ["N", "NE", "E", "SE", "S", "SW", "W", "NW"]
def table(rows, off, first, last):
    H = hours(); cams = sorted({r["camera"] for r in rows}); seen = {}
    for r in rows:
        a, z = D.fromisoformat(r["when"]), D.fromisoformat(r.get("end") or r["when"])
        up, dn = sun(a.date())
        for i, (_, h0, h1) in enumerate(SITS):
            lo, hi = max(a.replace(hour=h0, minute=0), up - T(minutes=30)), min(a.replace(hour=h1, minute=0), dn + T(minutes=30))
            if a < hi and z >= lo: s = seen.setdefault((r["camera"], a.date(), i), [0, 0]); s[0] = 1; s[1] |= r["kind"] == "Buck"
    X = []; d = first
    def avg(ts, k): v = [H[t][k] for t in ts if t in H and H[t][k] is not None]; return sum(v) / len(v) if v else None
    while d <= last:
        for i, (_, h0, h1) in enumerate(SITS):
            b = D(d.year, d.month, d.day); ts = [b + T(hours=h) for h in range({0: 6, 1: 10, 2: 15}[i], {0: 10, 1: 15, 2: 18}[i])]
            t, s, p = avg(ts, "t"), avg(ts, "s"), avg(ts, "p"); p0 = avg([x - T(hours=24) for x in ts], "p")  # a full day back, so the normal afternoon dip does not count as falling
            u = [(H[x]["s"] * math.sin(math.radians(H[x]["d"])), H[x]["s"] * math.cos(math.radians(H[x]["d"]))) for x in ts if x in H and H[x]["d"] is not None and H[x]["s"]]
            wd = math.degrees(math.atan2(sum(a for a, _ in u), sum(b for _, b in u))) % 360 if u else None
            n = avg([b + T(hours=h) - T(days=k) for h in range({0: 6, 1: 10, 2: 15}[i], {0: 10, 1: 15, 2: 18}[i]) for k in range(1, 11)], "t")
            if None in (t, s, p, p0, wd): continue
            rain = sum(H[x]["r"] for x in ts if x in H)
            for c in cams:
                if d.isoformat() in off.get(c, []): continue
                y = seen.get((c, d, i), [0, 0])
                X.append(dict(cam=c, day=d, sit=i, deer=y[0], buck=int(y[1]), t=t, dt=t - n if n is not None else 0, s=s, wd=wd, p=p, dp=p - p0, moon=moon(d), rain=rain))
        d += T(days=1)
    return X
def rates(X, k, hl):  # recent rate at this camera and sit, using earlier days only, leaning on the property average for that sit
    out = []; by = {}
    for x in X: by.setdefault(x["sit"], []).append(x)
    for x in X:
        ow = oy = pw = py = 0
        for z in by[x["sit"]]:
            if z["day"] >= x["day"]: break
            g = .5 ** ((x["day"] - z["day"]).days / hl); pw += g; py += g * z[k]
            if z["cam"] == x["cam"]: ow += g; oy += g * z[k]
        base = (py + .5) / (pw + 1); out.append((oy + 3 * base) / (ow + 3))
    return np.array(out)
logit = lambda p: np.log(p / (1 - p)); sig = lambda z: 1 / (1 + np.exp(-z))
GROUPS = {"Wind direction": lambda x: [math.sin(math.radians(x["wd"])), math.cos(math.radians(x["wd"]))], "Wind speed": lambda x: [(x["s"] - 6) / 4], "Pressure": lambda x: [(x["p"] - 30.1) / .15],
          "Pressure change": lambda x: [x["dp"] / .12], "Moon": lambda x: [(x["moon"] - .5) / .35], "Temperature": lambda x: [x["dt"] / 9], "Rain": lambda x: [float(x["rain"] > .02)]}
def design(X, gs): return np.array([[v for g in gs for v in GROUPS[g](x)] for x in X]).reshape(len(X), -1)
def fit(A, off, y, lam):  # ridge logistic: recent rate goes in as is, weather can only nudge it
    B = np.hstack([np.ones((len(A), 1)), A]); w = np.zeros(B.shape[1]); P = np.diag([.01] + [lam] * A.shape[1])
    for _ in range(30):
        p = sig(off + B @ w); g = B.T @ (p - y) + P @ w; H = (B * (p * (1 - p))[:, None]).T @ B + P; s = np.linalg.solve(H, g); w -= s
        if abs(s).max() < 1e-7: break
    return w
def backtest(X, k, gs, lam, hl, start):
    r = logit(rates(X, k, hl)); A = design(X, gs); y = np.array([x[k] for x in X], float); days = np.array([x["day"].toordinal() for x in X]); pr = np.full(len(X), np.nan)
    for d in sorted({v for v in days if v >= start.toordinal()}):
        tr = (days < d) & (days >= days.min() + 7); te = days == d
        w = fit(A[tr], r[tr], y[tr], lam) if gs else np.zeros(A.shape[1] + 1); pr[te] = sig(r[te] + w[0] + (A[te] @ w[1:] if gs else 0))
    m = ~np.isnan(pr); return pr[m], y[m], days[m], m
ll = lambda p, y: -(y * np.log(p) + (1 - y) * np.log(1 - p))
def boot(diff, days, n=2000):
    u = np.unique(days); s = np.array([diff[days == d].sum() for d in u]); c = np.array([(days == d).sum() for d in u]); g = np.random.default_rng(7); i = g.integers(0, len(u), (n, len(u)))
    return np.percentile(s[i].sum(1) / c[i].sum(1), [2.5, 97.5])
BINS = {"Wind direction": (W8, lambda x: int(((x["wd"] + 22.5) % 360) // 45)), "Wind speed": (["Under 5 mph", "5 to 10 mph", "Over 10 mph"], lambda x: 0 if x["s"] < 5 else 1 if x["s"] <= 10 else 2),
        "Barometric pressure": (["Low (under 30.0)", "Middle (30.0 to 30.2)", "High (over 30.2)"], lambda x: 0 if x["p"] < 30.0 else 1 if x["p"] <= 30.2 else 2),
        "Pressure change": (["Dropped hard", "Falling", "Steady", "Rising", "Jumped"], lambda x: 0 if x["dp"] < -.15 else 1 if x["dp"] < -.05 else 2 if x["dp"] <= .05 else 3 if x["dp"] <= .15 else 4),
        "Moon": (["Dark (under 1/3 lit)", "Half", "Bright (over 2/3 lit)"], lambda x: 0 if x["moon"] < 1 / 3 else 1 if x["moon"] <= 2 / 3 else 2),
        "Temperature": (["Colder than usual", "About usual", "Warmer than usual"], lambda x: 0 if x["dt"] < -6 else 1 if x["dt"] <= 6 else 2), "Rain": (["Dry", "Rain"], lambda x: int(x["rain"] > .02))}
LAM, HL = 400, 7  # in testing weather never beat recent activity, so it may only nudge the number
def export(rows, off, first, last):
    X = table(rows, off, first, last); days = np.array([x["day"].toordinal() for x in X]); start = first + T(days=24)
    out = {"cams": sorted({x["cam"] for x in X}), "through": last.isoformat(), "names": {k: v[0] for k, v in BINS.items()}, "fit": {}, "test": {}, "now": {}}
    R_ = {}
    for k in ("deer", "buck"):
        r = rates(X, k, HL); R_[k] = r; A = design(X, list(GROUPS)); y = np.array([x[k] for x in X], float); m = days >= days.min() + 7
        w = fit(A[m], logit(r[m]), y[m], LAM); cut = max(np.abs((A[m] @ w[1:])).max(), .01)
        out["fit"][k] = {"b": round(float(w[0]), 4), "w": [round(float(v), 4) for v in w[1:]], "cap": round(float(cut), 3)}
        p, yy, dd, mm = backtest(X, k, list(GROUPS), LAM, HL, start); XX = [x for x, q in zip(X, mm) if q]; res = []
        for i in range(3):
            t, f = [], []
            for d in sorted({x["day"] for x in XX}):
                g = [(a, b) for a, b, x in zip(p, yy, XX) if x["day"] == d and x["sit"] == i]
                if len(g) > 1: t.append(max(g)[1]); f.append(np.mean([b for _, b in g]))
            t, f = np.array(t), np.array(f); lo, hi = boot(t - f, np.arange(len(t))); res.append({"hit": int(t.sum()), "n": len(t), "random": round(float(f.mean()), 3), "proven": bool(lo > 0)})
        base, _, _, _ = backtest(X, k, [], 1, HL, start); lo, hi = boot(ll(p, yy) - ll(base, yy), dd)
        out["test"][k] = {"from": start.isoformat(), "sits": res, "weather_helps": bool(hi < 0)}
        fake = [dict(x, day=last + T(days=1)) for c in out["cams"] for i in range(3) for x in [next(z for z in X if z["cam"] == c and z["sit"] == i)]]
        nr = rates(X + fake, k, HL)[len(X):]; out["now"][k] = {c: [round(float(nr[j * 3 + i]), 4) for i in range(3)] for j, c in enumerate(out["cams"])}
    recent = [x["t"] for x in X if (last - x["day"]).days < 10]; out["usual_temp"] = [round(float(np.mean([x["t"] for x in X if x["sit"] == i and (last - x["day"]).days < 10])), 1) for i in range(3)]
    out["sits"] = [[x["day"].isoformat(), out["cams"].index(x["cam"]), x["sit"], x["deer"], x["buck"], *[b(x) for _, b in BINS.values()], round(float(R_["deer"][j]), 3), round(float(R_["buck"][j]), 3)] for j, x in enumerate(X)]
    return out
