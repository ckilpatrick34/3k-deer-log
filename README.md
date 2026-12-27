# 3K Deer Log

Public trail-camera log for the 3K property, October 1, 2026 on. The site before December 27 is in this repo's history (commit ee9ba77).

- `source/` holds the log, bucks, days each camera was off, and official hourly airport weather.
- `python3 tools/fetch_weather.py` refreshes the weather; `python3 tools/build.py` rebuilds `data.json` and retests the forecast.
- `tools/conditions.py` is the forecast. It predicts each day using only earlier days and reports how that did.
- `all/` holds every small photo, one file per camera and day.
