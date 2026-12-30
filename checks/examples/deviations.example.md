# Deviation register (example)

One row per deviation from a requirement, a design rule or a board-house limit. The gates read the ID and the last
column: a waiver counts only while its row's status contains "accepted" or "decided".

No fabrication decision open.

| ID | Subject | Condition | Status |
|---|---|---|---|
| D-01 | Build standard: 0.15 mm drills through 1.6 mm (10.7:1) | board house confirms in writing before production | accepted pending board house confirmation |
| D-05 | Differential-pair gap and uncoupled length at BGA and connector breakouts | listed findings only (drc_waivers.csv) | accepted |
| D-35 | Small vias (0.35/0.15 mm) where no 0.45/0.20 mm site exists | listed findings only | accepted |
| D-37 | Via in pad board-wide, filled and capped (IPC-4761 Type VII) | drill 0.15-0.50 mm; >= 0.45 mm from through holes | accepted |
| D-38 | Copper and via current above the IPC-2152 10 K rating at listed spots | temperature rise computed at each spot | accepted |
| D-41 | Route-audit residual (tuning steps, pad-angle entries, BGA escapes) | counts may shrink, never grow | accepted |
