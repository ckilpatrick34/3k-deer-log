#!/usr/bin/env python3
"""One-time import of Oct 1 to Nov 24 from the old site (commit ee9ba77, unpacked in the folder given)."""
import base64, collections as C, io, json, os, pathlib, re, shutil, sys
from datetime import datetime as D, timedelta as T
from PIL import Image
OLD = pathlib.Path(sys.argv[1]); R = pathlib.Path(__file__).resolve().parent.parent; S = R / "source"
a = json.loads((OLD / "photo-audit.json").read_text())
F = sorted((f for f in a["frames"] if f["property"].lower() != "starkville" and f["camera"].lower() != "starkville"), key=lambda f: f["when"])
ANT = {"visible_antlers", "buck", "bucks", "antlered deer visible"}
DOE = {"no_visible_antlers"}; UNC = {"uncertain", "deer visible, antler status unclear"}; HOG = {"hog", "hogs", "hogs visible"}
def kind(f):
    c = f["classification"]
    return "Buck" if c in ANT or f["bucks"] else "Doe" if c in DOE else "Deer unclear" if c in UNC else "Hog" if c in HOG else None
CONF = {"high": 3, "reference": 3, "probable": 2}
prof = {p["name"]: p for p in a["profiles"] if p["property"].lower() != "starkville"}
NAME = {k: {"TenSpot": "Ten Spot"}.get(k) or a["profile_names"].get(k, k) for k in prof}
# visits: photos of one kind (or one named buck) at one camera with gaps of 30 minutes or less
last, rows = {}, []
enc_last, enc_id = {}, 0
for f in F:
    k = kind(f)
    if not k: continue
    t = D.fromisoformat(f["when"]); cam = f["camera"]
    if cam not in enc_last or t - enc_last[cam][0] > T(minutes=30): enc_id += 1; enc_last[cam] = [t, enc_id]
    enc_last[cam][0] = t; e = enc_last[cam][1]
    ids = {b["identity"]: CONF.get(b["confidence"], 1) for b in f["bucks"] if b.get("identity") in prof}
    for who in ids or {None: 0}:
        key = (e, k, who); r = last.get(key)
        if not r: r = last[key] = {"when": f["when"][:16], "camera": cam, "kind": k, "name": NAME.get(who), "photos": 0, "best": (-1,), "enc": e}; rows.append(r)
        r["end"] = f["when"][:16]; r["photos"] += 1
        dev = sum(b.get("size_class") == "developed" for b in f["bucks"])
        r["best"] = max(r["best"], (ids.get(who, 0), dev, len(f["bucks"]), f["when"], f["package"], f["archive_path"]))
named = {(r["enc"]) for r in rows if r["name"]}
other = {r["enc"] for r in rows if r["kind"] == "Buck" and not r["name"]}
# an unnamed buck row beside a named one is usually the same deer from a bad angle: keep it only if it has a second buck in one frame
two = set()
for f in F:
    if len(f["bucks"]) > 1:
        t = f["when"][:16]
        two |= {r["enc"] for r in rows if r["camera"] == f["camera"] and r["enc"] in named & other and r["when"] <= t <= r["end"]}
rows = [r for r in rows if not (r["kind"] == "Buck" and not r["name"] and r["enc"] in named and r["enc"] not in two)]
packs = {}
def picture(p, k):
    if p not in packs: packs.clear(); packs[p] = json.loads((OLD / p).read_text())
    v = packs[p].get(k); return base64.b64decode(v.split(",")[1]) if v else None
out = R / "photos/fall"; shutil.rmtree(out, ignore_errors=True); out.mkdir(parents=True); n = 0; used = {}
for r in sorted((r for r in rows if r["kind"] == "Buck"), key=lambda r: r["best"][4]):
    _, _, _, w, p, k = r["best"]
    if k not in used:
        b = picture(p, k)
        if b: n += 1; used[k] = f"photos/fall/{n:04}.jpg"; (R / used[k]).write_bytes(b)
    r["photo"], r["photo_when"] = used.get(k), w[:16]
for r in rows: del r["best"], r["enc"]
bucks = []
for pid, p in prof.items():
    nm = NAME[pid]; v = [r for r in rows if r["name"] == nm]
    if not v: continue
    slug = re.sub(r"\W+", "-", nm.lower()); c = p["cover"]
    im = Image.open(io.BytesIO(base64.b64decode(c.split(",")[1])) if c.startswith("data:") else OLD / c).convert("RGB"); im.save(R / f"covers/fall-{slug}.jpg", quality=88)
    conf = C.Counter(b["confidence"] for f in F for b in f["bucks"] if b.get("identity") == pid)
    bucks.append({"name": nm, "cover": f"covers/fall-{slug}.jpg", "confidence": "strong" if conf["high"] + conf["reference"] >= conf["probable"] and sum(conf.values()) > 1 else "fair"})
cams = sorted({f["camera"] for f in F}); seen = {(f["camera"], f["when"][:10]) for f in F}; d, off = D(2026, 10, 1), {c: [] for c in cams}
while d < D(2026, 12, 1):
    for c in cams:
        if (c, d.date().isoformat()) not in seen: off[c].append(d.date().isoformat())
    d += T(days=1)
(S / "fall.json").write_text(json.dumps({"sightings": rows, "bucks": bucks, "off_days": off}, indent=0))
allp = R / "all"; allp.mkdir(exist_ok=True); used_packs = sorted({f["package"] for f in F}); K = {"Buck": "b", "Doe": "d", "Deer unclear": "u", "Hog": "h", None: "o"}
for p in used_packs: shutil.copy2(OLD / p, allp / p)
bad = {(p, k) for p in used_packs for k, v in json.loads((OLD / p).read_text()).items() if not v}
ix = {p: i for i, p in enumerate(used_packs)}
(allp / "fall-index.json").write_text(json.dumps({"packs": used_packs, "cams": cams, "rows": [[ix[f["package"]], f["archive_path"], f["when"], cams.index(f["camera"]), K[kind(f)]] for f in F if (f["package"], f["archive_path"]) not in bad]}, separators=(",", ":")))
print(C.Counter(r["kind"] for r in rows), "named", sum(bool(r["name"]) for r in rows), "pictures", n, "bucks", len(bucks), {c: len(v) for c, v in off.items()})
