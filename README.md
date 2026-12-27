# 3K Deer Log

Public trail-camera log for the 3K property, October 1, 2026 on. The site before December 27 is in this repo's history (commit ee9ba77).

- `source/` holds the log, bucks, days each camera was off, and official hourly airport weather.
- `python3 tools/fetch_weather.py` refreshes the weather; `python3 tools/build.py` rebuilds `data.json` and retests the forecast.
- `tools/conditions.py` is the forecast. It predicts each day using only earlier days and reports how that did.
- `all/` holds every small photo, one file per camera and day.
- Buck names: one name per deer for the whole season. Match on rack features seen in more than one place (stubs, stickers, forked tips, brow tines), never on general shape. On December 27 every fall name was checked against December this way and any visit that could not be verified lost its name. Known markers: Spur has a stub for a right second tine; Buzzsaw has a jagged left second tine; Bramble has a cluster at the left brow; Snake Tongue has a forked left beam tip and a longer right brow; Lopside has a sticker on the left beam past the third tine; Gaff has a hook on the left tip and a long right brow leaning in; Baldy has no brow tines.
