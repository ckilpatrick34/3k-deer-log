#!/usr/bin/env python3
"""Turn december-log.json + bucks.json + photos.json (in source/) into data.json for the page."""
import json, pathlib, re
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
    rows.append({"when": r["when"][:16], "camera": r["camera"], "kind": "Deer (unclear)" if r["kind"] == "Deer unclear" else r["kind"], "name": name, "wind": r.get("wind") or "", "temp": r.get("temp"),
                 "notes": ", ".join(x for x in [f"{n} photo{'s' if n != 1 else ''}" if n else "", "" if r.get("sure", True) else "not certain"] if x), **({"photo": photo} if photo else {})})
names = {b["name"] for b in bucks}
assert {r["name"] for r in rows} - {""} <= names, "log has a buck that is not in bucks.json"
out = {"sightings": sorted(rows, key=lambda r: r["when"]), "photos": sorted(photos, key=lambda p: p["when"], reverse=True), "off_days": off, "harvests": load("harvests.json"),
       "bucks": [{"name": b["name"], "photo": b["cover"], "score_low": b["score_low"], "score_high": b["score_high"], "score_conf": "rough" if b["score_view"] == "limited" else "", "score_basis": b["score_note"], "description": f'{b["look"]} Points: {b["points"]}.', "confidence": b["confidence"]} for b in bucks]}
missing = [f for f in {p["file"] for p in photos} | {b["cover"] for b in bucks} if not (R / f).is_file()]
assert not missing, f"missing pictures: {missing[:5]}"
(R / "data.json").write_text(json.dumps(out, indent=1) + "\n")
print(len(rows), "sightings,", len(photos), "photos,", len(bucks), "bucks,", sum(bool(r["name"]) for r in rows), "named visits,", sum(r["kind"] == "Buck" and not r.get("photo") for r in rows), "buck visits without a picture")
