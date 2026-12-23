# Episode Watch Victoria: forecast record

This repository holds short-range PM2.5 episode forecasts for Victoria, Australia, saved as they are issued. It holds forecasts only: no model code, no model files and no accuracy scores.

The purpose is evidence of timing. A forecast is worth testing only if it was written down before the outcome was known. Each run is added to this record a few minutes after it is made, and nothing already here is ever edited.

**This is a research record. It is not a warning service and not health advice.** For those, use [EPA Victoria](https://www.epa.vic.gov.au/) and [VicEmergency](https://www.emergency.vic.gov.au/).

## The 2027 test

- Forecasts issued from 1 January to 31 December 2027 (AEST, UTC+10) will be scored once, on or after 15 January 2028.
- The models and the scoring rules were fixed in November 2026, with one change on 23 December 2026 (below). No score is computed before the scoring date.
- Each run recalculates the forecast for the same day, so one day can have several `daily` values. Only the **first recorded** value for each station and day is scored; differing later copies are counted and reported.
- Eight stations count for the test: Alphington, Box Hill, Brighton, Footscray, Geelong South, Melbourne CBD, Melton and Traralgon.
- Four Latrobe Valley stations carry `"assumption": "k1_unverified"`, because it is not proven that their instruments still read on the same scale as before 2022. They are reported separately. Bendigo is observation only.
- Rows issued before 1 January 2027 belong to a trial period and are not scored.

**Change on 23 December 2026.** The original plan stopped the scoring if copies of the same daily forecast differed, on the assumption that this meant the log had been overwritten. In the trial period 221 of 333 station-days with several copies differed, although the log had only ever been appended to. The first-copy rule was added before the test window opened and before any 2027 outcome existed. No scores were computed to make this choice.

The rules, code and models are in a private repository. Their SHA-256 values are listed here now, so that anyone can check later that the published files are the ones that were fixed.

| File | SHA-256 |
|---|---|
| `PREREG_SEALED_LEDGER.md` (test plan) | `53d8f4a8debc2688f4ab8fa0129b20e3edff2d2e6d8563241bf684c6145b8481` |
| `score_sealed_ledger.py` (scoring code) | `841b366d6b65badd0ee2a581d8993b3bbc31f16f6989a5116b3f206586a65919` |
| `AMEND2_DAILY_COPY.md` (first-copy rule) | `94b555c1cfcf4fb1c787ef2a6f62ded92b1e8e919352b89663d485bf9d4ac85c` |
| `score_amend2.py` (runs the scoring code with that rule) | `19644fa0d424ac04e3bc92404e06ddeff46266a2c6960f6a1166aab20d14231f` |
| `F_gio_6.joblib` (6-hour model) | `7275afa1a736808a62777477aafec98106407a11a1acd9862b86aaa78142f6b9` |
| `F_gio_24.joblib` (24-hour model) | `da5d113947eb5ecd403d45de6b366ab71e991e33cc51f42a9ed7ca5303f3d7d3` |
| `F_ngay.joblib` (next-day model) | `2b87286ac58ce12f12899ddb17003f0bd648cb71b1917dff7a3e8b1b571dd487` |
| `A_regime.joblib` (regime at onset) | `2ea1364ea4428dca7cbe44fca7f69ddbefe6cafecbc07363402e26f58f4dcbb3` |
| `climatology_h6.joblib` (baseline) | `a7be65e96ae91b868695a1afc26083af6689b4c54c90b17d8ad501f55c39f2ae` |
| `climatology_h24.joblib` (baseline) | `8616bb21e017dc434ac0328a9549a61383a3c3dd766c566d743fa104f5757594` |
| `daily_tables.joblib` (baselines) | `b7df25de0e867c7978a577349b797f882ec16fec97fb987f0d224b18b5cf3e78` |

## What is in a row

Files are `forecasts/YYYY/MM/forecast_log_v2_YYYY-MM-DD.jsonl`, by UTC date. Each line is one run, normally two a day. Times ending in `_aest` are UTC+10 all year, and an hour is named by its start.

| Field | Meaning |
|---|---|
| `issued_utc` | when the run made its forecasts |
| `hourly.t_aest` | the last hour of data the forecast used |
| `hourly.F_gio_6`, `hourly.F_gio_24` | probability that a new episode starts in the 6 or 24 hours after `t_aest` |
| `daily.F_ngay`, `daily.for_day_aest` | probability that at least one episode starts on that day, from data up to 17:00 the day before |
| `history_ok` | false while the station's record is too short to match training conditions |
| `met_tier` | `provisional`: forecast weather; `confirmed`: ERA5 reanalysis |
| `latest_obs` | latest PM2.5 reading from EPA Victoria (µg/m³) |
| `episodes_recent` | episodes found in the last 48 hours, with regime probabilities at onset (`A_probs`, for R0, R1, R2) and the regime given after the end |

An episode is a run of hours when PM2.5 is unusually high for that station, season, hour and weather, with a peak of at least 25 µg/m³. It is a statistical definition made for research, not an air quality standard.

## Check it yourself

```bash
git clone https://github.com/cezecta-create/episode-watch-vic-forecasts
cd episode-watch-vic-forecasts
python3 verify.py
```

`verify.py` fails if any published line was ever changed or removed. It also reports how long after issue each run was recorded, and how many daily forecasts were recorded before their day began.

Dates inside Git commits are set by the computer that makes them. GitHub keeps its own list of pushes and their times on the [activity page](https://github.com/cezecta-create/episode-watch-vic-forecasts/activity), and `verify.py --activity` uses that list.

## Limits

- Measurements reach the system about two hours late, so the first hours of a 6-hour window have already passed when the forecast is issued.
- GitHub sometimes starts scheduled runs hours late. A daily forecast can then be recorded after its day has begun. It still uses only data up to 17:00 the day before, but the record alone cannot prove that. `verify.py` counts these cases.
- Runs use real-time measurements that EPA Victoria has not yet validated, and forecast weather in place of the reanalysis used in training.

## Data source

Air quality readings: EPA Victoria, licensed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Weather input: ECMWF IFS through [Open-Meteo](https://open-meteo.com/).
