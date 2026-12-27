#!/usr/bin/env python3
"""Refresh the official hourly airport weather (free, Iowa State archive) up to today."""
import pathlib, urllib.request
from datetime import date, timedelta
R = pathlib.Path(__file__).resolve().parent.parent / "source/weather"; e = date.today() + timedelta(days=1)
for s in ("JAN", "GWO", "HKS"):
    u = f"https://mesonet.agron.iastate.edu/cgi-bin/request/asos.py?station={s}&data=tmpf&data=drct&data=sknt&data=alti&data=mslp&data=p01i&data=skyc1&year1=2026&month1=9&day1=30&year2={e.year}&month2={e.month}&day2={e.day}&tz=America%2FChicago&format=onlycomma&latlon=no&missing=M&trace=0.0001&report_type=3"
    t = urllib.request.urlopen(u, timeout=90).read().decode(); assert t.count("\n") > 2000 and t.startswith("station,valid"), s
    (R / f"{s}.csv").write_text(t); print(s, t.count("\n"))
