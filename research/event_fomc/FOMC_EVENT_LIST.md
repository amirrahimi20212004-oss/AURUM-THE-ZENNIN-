# H-FOMC-IND: Complete Event List v1.1 (structural audit; no prices)

Generated from `fomc_events.json` v1.1. The v1.0 list is preserved as `FOMC_EVENT_LIST_v1.0.md`.

**Columns.**
* Official release time and evidence class:
  * **OFFICIAL_PAGE**: the time printed on the meeting's Fed press-conference page (cached in `fed_release_time_sources/`).
  * **OFFICIAL_RULE_2011**: 14:15 ET, from the Fed's 2011-03-24 release (press-conference statements "one hour and forty-five minutes earlier than for other FOMC meetings").
  * **OFFICIAL_SCHEDULE_PRE_2013_CHANGE**: 14:15 ET, the standing schedule before the Fed's 2013-03-13 change.
  * **OFFICIAL_RULE_2013**: 14:00 ET, from the 2013-03-13 release.
* Volume-detected: the v1.0 volume-surge cross-check, kept as descriptive information.
* Every window ends exactly 15 min before the official release and lasts exactly 24 h.

| # | Statement | Press conf. | Official time | Evidence | Volume-detected | Entry (ET) | Exit (ET) | Contract (expiry) | Volume share | Roll week | Status |
|---|---|---|---|---|---|---|---|---|---|---|---|
| — | 2010-01-27 | no | — | — | — | — | — | — | — | — | OUT_OF_DATA_WINDOW: before 2010-06-07 data start |
| — | 2010-03-16 | no | — | — | — | — | — | — | — | — | OUT_OF_DATA_WINDOW: before 2010-06-07 data start |
| — | 2010-04-28 | no | — | — | — | — | — | — | — | — | OUT_OF_DATA_WINDOW: before 2010-06-07 data start |
| 1 | 2010-06-23 | no | 14:15 | OFFICIAL_SCHEDULE_PRE_2013_CHANGE | 14:15 | 2010-06-22 14:00 | 2010-06-23 14:00 | NQU0 (2010-09-17) | 1.00 | no | INCLUDED |
| 2 | 2010-08-10 | no | 14:15 | OFFICIAL_SCHEDULE_PRE_2013_CHANGE | 14:15 | 2010-08-09 14:00 | 2010-08-10 14:00 | NQU0 (2010-09-17) | 1.00 | no | INCLUDED |
| 3 | 2010-09-21 | no | 14:15 | OFFICIAL_SCHEDULE_PRE_2013_CHANGE | 14:15 | 2010-09-20 14:00 | 2010-09-21 14:00 | NQZ0 (2010-12-17) | 0.99 | no | INCLUDED |
| 4 | 2010-11-03 | no | 14:15 | OFFICIAL_SCHEDULE_PRE_2013_CHANGE | 14:15 | 2010-11-02 14:00 | 2010-11-03 14:00 | NQZ0 (2010-12-17) | 1.00 | no | INCLUDED |
| 5 | 2010-12-14 | no | 14:15 | OFFICIAL_SCHEDULE_PRE_2013_CHANGE | 14:15 | 2010-12-13 14:00 | 2010-12-14 14:00 | NQH1 (2011-03-18) | 0.76 | yes (3 d) | INCLUDED |
| 6 | 2011-01-26 | no | 14:15 | OFFICIAL_RULE_2011 | 14:15 | 2011-01-25 14:00 | 2011-01-26 14:00 | NQH1 (2011-03-18) | 1.00 | no | INCLUDED |
| 7 | 2011-03-15 | no | 14:15 | OFFICIAL_RULE_2011 | 14:15 | 2011-03-14 14:00 | 2011-03-15 14:00 | NQM1 (2011-06-17) | 0.74 | yes (3 d) | INCLUDED |
| 8 | 2011-04-27 | yes | 12:30 | OFFICIAL_PAGE | 14:15 | 2011-04-26 12:15 | 2011-04-27 12:15 | NQM1 (2011-06-17) | 1.00 | no | INCLUDED |
| 9 | 2011-06-22 | yes | 12:30 | OFFICIAL_PAGE | 14:00 | 2011-06-21 12:15 | 2011-06-22 12:15 | NQU1 (2011-09-16) | 1.00 | no | INCLUDED |
| 10 | 2011-08-09 | no | 14:15 | OFFICIAL_RULE_2011 | 14:00 | 2011-08-08 14:00 | 2011-08-09 14:00 | NQU1 (2011-09-16) | 1.00 | no | INCLUDED |
| 11 | 2011-09-21 | no | 14:15 | OFFICIAL_RULE_2011 | 12:30 | 2011-09-20 14:00 | 2011-09-21 14:00 | NQZ1 (2011-12-16) | 1.00 | no | INCLUDED |
| 12 | 2011-11-02 | yes | 12:30 | OFFICIAL_PAGE | 14:00 | 2011-11-01 12:15 | 2011-11-02 12:15 | NQZ1 (2011-12-16) | 1.00 | no | INCLUDED |
| 13 | 2011-12-13 | no | 14:15 | OFFICIAL_RULE_2011 | 14:00 | 2011-12-12 14:00 | 2011-12-13 14:00 | NQH2 (2012-03-16) | 0.71 | yes (3 d) | INCLUDED |
| 14 | 2012-01-25 | yes | 12:20 | OFFICIAL_PAGE | 12:30 | 2012-01-24 12:05 | 2012-01-25 12:05 | NQH2 (2012-03-16) | 1.00 | no | INCLUDED |
| 15 | 2012-03-13 | no | 14:15 | OFFICIAL_SCHEDULE_PRE_2013_CHANGE | 14:15 | 2012-03-12 14:00 | 2012-03-13 14:00 | NQM2 (2012-06-15) | 0.67 | yes (3 d) | INCLUDED |
| 16 | 2012-04-25 | yes | 12:35 | OFFICIAL_PAGE | 14:00 | 2012-04-24 12:20 | 2012-04-25 12:20 | NQM2 (2012-06-15) | 1.00 | no | INCLUDED |
| 17 | 2012-06-20 | yes | 12:35 | OFFICIAL_PAGE | 12:30 | 2012-06-19 12:20 | 2012-06-20 12:20 | NQU2 (2012-09-21) | 1.00 | no | INCLUDED |
| 18 | 2012-08-01 | no | 14:15 | OFFICIAL_SCHEDULE_PRE_2013_CHANGE | 14:15 | 2012-07-31 14:00 | 2012-08-01 14:00 | NQU2 (2012-09-21) | 1.00 | no | INCLUDED |
| 19 | 2012-09-13 | yes | 12:35 | OFFICIAL_PAGE | 12:30 | 2012-09-12 12:20 | 2012-09-13 12:20 | NQU2 (2012-09-21) | 0.98 | yes (8 d) | INCLUDED |
| 20 | 2012-10-24 | no | 14:15 | OFFICIAL_SCHEDULE_PRE_2013_CHANGE | 14:15 | 2012-10-23 14:00 | 2012-10-24 14:00 | NQZ2 (2012-12-21) | 1.00 | no | INCLUDED |
| 21 | 2012-12-12 | yes | 12:30 | OFFICIAL_PAGE | 12:30 | 2012-12-11 12:15 | 2012-12-12 12:15 | NQZ2 (2012-12-21) | 1.00 | yes (9 d) | INCLUDED |
| 22 | 2013-01-30 | no | 14:15 | OFFICIAL_SCHEDULE_PRE_2013_CHANGE | 14:15 | 2013-01-29 14:00 | 2013-01-30 14:00 | NQH3 (2013-03-15) | 1.00 | no | INCLUDED |
| 23 | 2013-03-20 | yes | 14:00 | OFFICIAL_PAGE | 14:00 | 2013-03-19 13:45 | 2013-03-20 13:45 | NQM3 (2013-06-21) | 1.00 | no | INCLUDED |
| 24 | 2013-05-01 | no | 14:00 | OFFICIAL_RULE_2013 | 14:00 | 2013-04-30 13:45 | 2013-05-01 13:45 | NQM3 (2013-06-21) | 1.00 | no | INCLUDED |
| 25 | 2013-06-19 | yes | 14:00 | OFFICIAL_PAGE | 14:00 | 2013-06-18 13:45 | 2013-06-19 13:45 | NQU3 (2013-09-20) | 0.87 | yes (2 d) | INCLUDED |
| 26 | 2013-07-31 | no | 14:00 | OFFICIAL_RULE_2013 | 14:00 | 2013-07-30 13:45 | 2013-07-31 13:45 | NQU3 (2013-09-20) | 1.00 | no | INCLUDED |
| 27 | 2013-09-18 | yes | 14:00 | OFFICIAL_PAGE | 14:00 | 2013-09-17 13:45 | 2013-09-18 13:45 | NQZ3 (2013-12-20) | 0.83 | yes (2 d) | INCLUDED |
| 28 | 2013-10-30 | no | 14:00 | OFFICIAL_RULE_2013 | 14:00 | 2013-10-29 13:45 | 2013-10-30 13:45 | NQZ3 (2013-12-20) | 1.00 | no | INCLUDED |
| 29 | 2013-12-18 | yes | 14:00 | OFFICIAL_PAGE | 14:00 | 2013-12-17 13:45 | 2013-12-18 13:45 | NQH4 (2014-03-21) | 0.88 | yes (2 d) | INCLUDED |
| 30 | 2014-01-29 | no | 14:00 | OFFICIAL_RULE_2013 | 14:00 | 2014-01-28 13:45 | 2014-01-29 13:45 | NQH4 (2014-03-21) | 1.00 | no | INCLUDED |
| 31 | 2014-03-19 | yes | 14:00 | OFFICIAL_PAGE | 14:00 | 2014-03-18 13:45 | 2014-03-19 13:45 | NQM4 (2014-06-20) | 0.87 | yes (2 d) | INCLUDED |
| 32 | 2014-04-30 | no | 14:00 | OFFICIAL_RULE_2013 | 14:00 | 2014-04-29 13:45 | 2014-04-30 13:45 | NQM4 (2014-06-20) | 1.00 | no | INCLUDED |
| 33 | 2014-06-18 | yes | 14:00 | OFFICIAL_PAGE | 14:00 | 2014-06-17 13:45 | 2014-06-18 13:45 | NQU4 (2014-09-19) | 0.80 | yes (2 d) | INCLUDED |
| 34 | 2014-07-30 | no | 14:00 | OFFICIAL_RULE_2013 | 14:00 | 2014-07-29 13:45 | 2014-07-30 13:45 | NQU4 (2014-09-19) | 1.00 | no | INCLUDED |
| 35 | 2014-09-17 | yes | 14:00 | OFFICIAL_PAGE | 14:00 | 2014-09-16 13:45 | 2014-09-17 13:45 | NQZ4 (2014-12-19) | 0.83 | yes (2 d) | INCLUDED |
| 36 | 2014-10-29 | no | 14:00 | OFFICIAL_RULE_2013 | 14:00 | 2014-10-28 13:45 | 2014-10-29 13:45 | NQZ4 (2014-12-19) | 1.00 | no | INCLUDED |
| 37 | 2014-12-17 | yes | 14:00 | OFFICIAL_PAGE | 14:00 | 2014-12-16 13:45 | 2014-12-17 13:45 | NQH5 (2015-03-20) | 0.80 | yes (2 d) | INCLUDED |
| 38 | 2015-01-28 | no | 14:00 | OFFICIAL_RULE_2013 | 14:00 | 2015-01-27 13:45 | 2015-01-28 13:45 | NQH5 (2015-03-20) | 1.00 | no | INCLUDED |
| 39 | 2015-03-18 | yes | 14:00 | OFFICIAL_PAGE | 14:00 | 2015-03-17 13:45 | 2015-03-18 13:45 | NQM5 (2015-06-19) | 0.78 | yes (2 d) | INCLUDED |
| 40 | 2015-04-29 | no | 14:00 | OFFICIAL_RULE_2013 | 14:00 | 2015-04-28 13:45 | 2015-04-29 13:45 | NQM5 (2015-06-19) | 1.00 | no | INCLUDED |
| 41 | 2015-06-17 | yes | 14:00 | OFFICIAL_PAGE | 14:00 | 2015-06-16 13:45 | 2015-06-17 13:45 | NQU5 (2015-09-18) | 0.74 | yes (2 d) | INCLUDED |
| 42 | 2015-07-29 | no | 14:00 | OFFICIAL_RULE_2013 | 14:00 | 2015-07-28 13:45 | 2015-07-29 13:45 | NQU5 (2015-09-18) | 1.00 | no | INCLUDED |
| 43 | 2015-09-17 | yes | 14:00 | OFFICIAL_PAGE | 14:00 | 2015-09-16 13:45 | 2015-09-17 13:45 | NQZ5 (2015-12-18) | 0.85 | yes (1 d) | INCLUDED |
| 44 | 2015-10-28 | no | 14:00 | OFFICIAL_RULE_2013 | 14:00 | 2015-10-27 13:45 | 2015-10-28 13:45 | NQZ5 (2015-12-18) | 1.00 | no | INCLUDED |
| 45 | 2015-12-16 | yes | 14:00 | OFFICIAL_PAGE | 14:00 | 2015-12-15 13:45 | 2015-12-16 13:45 | NQH6 (2016-03-18) | 0.80 | yes (2 d) | INCLUDED |
| 46 | 2016-01-27 | no | 14:00 | OFFICIAL_RULE_2013 | 14:00 | 2016-01-26 13:45 | 2016-01-27 13:45 | NQH6 (2016-03-18) | 1.00 | no | INCLUDED |
| 47 | 2016-03-16 | yes | 14:00 | OFFICIAL_PAGE | 14:00 | 2016-03-15 13:45 | 2016-03-16 13:45 | NQM6 (2016-06-17) | 0.78 | yes (2 d) | INCLUDED |
| 48 | 2016-04-27 | no | 14:00 | OFFICIAL_RULE_2013 | 14:00 | 2016-04-26 13:45 | 2016-04-27 13:45 | NQM6 (2016-06-17) | 1.00 | no | INCLUDED |
| 49 | 2016-06-15 | yes | 14:00 | OFFICIAL_PAGE | 14:00 | 2016-06-14 13:45 | 2016-06-15 13:45 | NQU6 (2016-09-16) | 0.83 | yes (2 d) | INCLUDED |
| 50 | 2016-07-27 | no | 14:00 | OFFICIAL_RULE_2013 | 14:00 | 2016-07-26 13:45 | 2016-07-27 13:45 | NQU6 (2016-09-16) | 1.00 | no | INCLUDED |
| 51 | 2016-09-21 | yes | 14:00 | OFFICIAL_PAGE | 14:00 | 2016-09-20 13:45 | 2016-09-21 13:45 | NQZ6 (2016-12-16) | 1.00 | no | INCLUDED |
| 52 | 2016-11-02 | no | 14:00 | OFFICIAL_RULE_2013 | 14:00 | 2016-11-01 13:45 | 2016-11-02 13:45 | NQZ6 (2016-12-16) | 1.00 | no | INCLUDED |
| 53 | 2016-12-14 | yes | 14:00 | OFFICIAL_PAGE | 14:00 | 2016-12-13 13:45 | 2016-12-14 13:45 | NQH7 (2017-03-17) | 0.75 | yes (2 d) | INCLUDED |

**Totals.** 56 meetings; 3 out of the data window; **53 INCLUDED, 0 EXCLUDED**.
* Evidence classes: {'OFFICIAL_PAGE': 24, 'OFFICIAL_RULE_2013': 15, 'OFFICIAL_SCHEDULE_PRE_2013_CHANGE': 9, 'OFFICIAL_RULE_2011': 5}.
* Entry and exit bars are present with staleness 0 for all 53.
* Roll-week meetings: 20, all on the next contract.
