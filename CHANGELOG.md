# Changelog

What each tagged snapshot of this case study contains. The board's own design history is in
[evidence/board_changes.md](evidence/board_changes.md); this file tracks the repository.

## case-study-2026-12: designed to stage 7, awaiting fabrication

The first tagged snapshot. B-100 has passed stages 0 to 7 (requirements to post-layout simulation) and its fabrication
package is out for quotes. Stage 8 (release) waits on two answers from the board houses: written confirmation of the
10.7:1 drill aspect ratio, and the symmetric stack-up. Stage 9 (bring-up) waits on built boards.

- README: the board, the stage gates, what the gates caught and missed, who decided what.
- `stages.toml` and `checks/`: the project gates, generalised.
- `evidence/`: gate results, a repair at a glance, raw rule findings with fix hints, deviation lifecycles, stage
  re-entries, routing progress, violation counts, findings mapped to framework changes.
- `images/`: renders of the final board, with the makers' connector models.
- `results/`: the predictions the hardware will test, with a folder for each step after fabrication.

## Next

A snapshot after stage 8 (board house answers, stack-up, order), and one after bring-up, with `results/` filled in
against the predictions.
