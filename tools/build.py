#!/usr/bin/env python3
"""Turn december-log.json + bucks.json + photos.json (in source/) into data.json for the page."""
import json, pathlib, re, sys
from datetime import date
sys.path.insert(0, str(pathlib.Path(__file__).parent)); import conditions
from datetime import datetime as D, timedelta as T
R = pathlib.Path(__file__).resolve().parent.parent; S = R / "source"
load = lambda n: json.loads((S / n).read_text())
log, bucks, pics, off = load("log.json"), load("bucks.json"), load("photos.json"), load("off-days.json")
START = "2026-12-01"
def when(s):  # "Dec 24, 4:12 PM" -> 2026-12-24T16:12
    return D.strptime("2026 " + s, "%Y %b %d, %I:%M %p")
owner = {}
for b in bucks:
    for v in b["visits"]:
        if v.get("file"): owner.setdefault(v["file"], []).append(b["name"])
photos = [{"file": p["file"], "camera": p["camera"], "when": when(p["when"]).isoformat(timespec="minutes"), "names": owner.get(p["file"], [])} for p in pics]
listed = {p["file"] for p in photos}
for b in bucks:  # matched pictures that are not in photos.json
    for v in b["visits"]:
        if v.get("file") and v["file"] not in listed:
            listed.add(v["file"]); photos.append({"file": v["file"], "camera": v["camera"], "when": when(v["when"]).isoformat(timespec="minutes"), "names": owner[v["file"]]})
rows = []
for r in log["sightings"]:
    if r["camera"].lower() == "starkville" or r["when"] < START: continue
    a, z = D.fromisoformat(r["when"][:16]) - T(minutes=1), D.fromisoformat((r.get("end") or r["when"])[:16]) + T(minutes=1)
    name, photo = r.get("name") or "", None
    if r["kind"] == "Buck":
        photo = next((p["file"] for p in photos if p["camera"] == r["camera"] and a <= D.fromisoformat(p["when"]) <= z and ((name in p["names"]) if name else not p["names"])), None)
    n = r.get("photos")
    rows.append({"when": r["when"][:16], "end": (r.get("end") or r["when"])[:16], "camera": r["camera"], "kind": "Deer (unclear)" if r["kind"] == "Deer unclear" else r["kind"], "name": name, "wind": r.get("wind") or "", "temp": r.get("temp"),
                 "notes": ", ".join(x for x in [f"{n} photo{'s' if n != 1 else ''}" if n else "", "" if r.get("sure", True) else "not certain"] if x), **({"photo": photo} if photo else {})})
fall = load("fall.json"); W = conditions.hours()
def wx(s):  # official airport weather for the hour, for days whose photos carry none
    h = W.get((D.fromisoformat(s) + T(minutes=30)).replace(minute=0)) or {}
    return (conditions.W8[int(((h["d"] + 22.5) % 360) // 45)] if h.get("d") is not None else ""), (round(h["t"]) if h.get("t") is not None else None)
for r in fall["sightings"]:
    n = r["photos"]; w, t = wx(r["when"]); k = "Deer (unclear)" if r["kind"] == "Deer unclear" else r["kind"]
    rows.append({"when": r["when"], "end": r["end"], "camera": r["camera"], "kind": k, "name": r["name"] or "", "wind": w, "temp": t, "notes": f"{n} photo{'s' if n != 1 else ''}", **({"photo": r["photo"]} if r.get("photo") else {})})
    if r.get("photo") and not any(p["file"] == r["photo"] and p["names"].append(r["name"]) is None for p in photos if r["name"]) and r["photo"] not in listed:
        listed.add(r["photo"]); photos.append({"file": r["photo"], "camera": r["camera"], "when": r["photo_when"], "names": [r["name"]] if r["name"] else []})
FALL = {r["name"] for r in fall["sightings"]}; names = {b["name"] for b in bucks} | {b["name"] for b in fall["bucks"]}
OFF = {c: sorted({*fall["off_days"].get(c, []), *off.get(c, [])}) for c in {*off, *fall["off_days"]}}
last = max(r["when"] for r in rows)[:10]
model = conditions.export([r | {"kind": r["kind"].replace("Deer (unclear)", "Deer unclear")} for r in rows if r["kind"] in ("Buck", "Doe", "Deer (unclear)")], OFF, date(2026, 10, 1), date.fromisoformat(last))
assert {r["name"] for r in rows} - {""} <= names, "log has a buck that is not in bucks.json"
out = {"sightings": sorted(rows, key=lambda r: r["when"]), "photos": sorted(photos, key=lambda p: p["when"], reverse=True), "off_days": OFF, "model": model, "eras": {"fall": ["2026-10-01", "2026-11-24"], "dec": [START, last]}, "harvests": load("harvests.json"),
       "bucks": [{"name": b["name"], "photo": b["cover"], "score_low": b["score_low"], "score_high": b["score_high"], "score_conf": "rough" if b["score_view"] == "limited" else "", "score_basis": b["score_note"], "description": f'{b["look"]} Points: {b["points"]}.', "confidence": b["confidence"], "era": "all" if b["name"] in FALL else "dec"} for b in bucks] + [{"name": b["name"], "photo": b["cover"], "score_low": b.get("score_low"), "score_high": b.get("score_high"), "score_conf": "rough" if b.get("score_low") else "", "score_basis": "Rough estimate carried over from the old site, from one small photo." if b.get("score_low") else "", "description": b.get("look", ""), "confidence": b["confidence"], "era": "fall"} for b in fall["bucks"]]}
AKA = load("old-names.json")
for b in out["bucks"]: b["aka"] = AKA.get(b["name"], [])
files = [f for f in ("fall-index.json", "dec-index.json") if (R / "all" / f).is_file()]
sizes = [len(json.loads((R / "all" / f).read_text())["rows"]) for f in files]
out["all"] = {"files": files, "count": sum(sizes) if len(files) == 2 else sum(sizes) + sum(not p["file"].startswith("photos/fall") for p in photos), "note": "No photos were saved for November 19 to 23 or November 25 to 30." + ("" if len(files) == 2 else " December is still being added here.")}
missing = [f for f in {p["file"] for p in photos} | {b["cover"] for b in bucks} if not (R / f).is_file()]
assert not missing, f"missing pictures: {missing[:5]}"
(R / "data.json").write_text(json.dumps(out, separators=(",", ":")) + "\n")
print(len(rows), "sightings,", len(photos), "photos,", len(bucks), "bucks,", sum(bool(r["name"]) for r in rows), "named visits,", sum(r["kind"] == "Buck" and not r.get("photo") for r in rows), "buck visits without a picture")
