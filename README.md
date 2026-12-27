# 3K Deer Log

Public trail-camera log for the 3K property, October 1, 2026 on. The site before December 27 is in this repo's history (commit ee9ba77).

- `source/` holds the log, bucks, days each camera was off, and official hourly airport weather.
- `python3 tools/fetch_weather.py` refreshes the weather; `python3 tools/build.py` rebuilds `data.json` and retests the forecast.
- `tools/conditions.py` is the forecast. It predicts each day using only earlier days and reports how that did.
- `all/` holds every small photo, one file per camera and day.
- Buck names: one name per deer for the whole season. Match on rack features seen in more than one place (stubs, stickers, forked tips, brow tines), never on general shape. On December 27 every fall name was checked against December this way and any visit that could not be verified lost its name. Known markers: Spur has a stub for a right second tine; Buzzsaw has a jagged left second tine; Bramble has a cluster at the left brow; Snake Tongue has a forked left beam tip and a longer right brow; Lopside has a sticker on the left beam past the third tine; Gaff has a hook on the left tip and a long right brow leaning in; Baldy has no brow tines.
- Spur is NOT Broken G2 Ghost (Carson, December 27, 2026), even though his right second tine is a stub. Broken G2 Ghost has one confirmed visit (Hog stand, November 9, 8:29 to 8:50 PM, Carson's photo). Carson compared the photos side by side and confirmed twice that he and Spur are two different bucks. This is settled: never merge them, never move a visit between them, and do not ask again. Give a new visit to Broken G2 Ghost only when Carson says it is him.
- Log a sighting under a buck's name only when that visit's own picture proves it is him, and use the time of that picture. Old names from the earlier site are in `source/old-names.json` and still open the right buck. Starkville bucks stay off the site.
