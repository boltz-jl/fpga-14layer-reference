# A stage checkpoint, as written during the work

When a block of board work ended, the state was written down as a stage review organised by the ten stages, so the
next session (a person or an agent) could start from the record instead of from memory. This is the opening of the
review written on 2026-12-14 for board C ([board_changes.md](board_changes.md)), trimmed and made generic: file
paths, register and open-item IDs, and application details replaced. It shows the board at stage 6, one line short
of stage 7, a few hours before the owner's decision on the drill aspect ratio.

---

> Board `<board file>` (894 parts, 14 layers, SHA-256 `<sha16 C>`).
>
> The review follows the ten stages. Each gate is wired in `stages.toml` and run with
> `stage_gate.py status --all`, heavy gates included; the generated table is `stage_status.md`. For each stage: the
> gates, their result, and who must act on what is left. Only the owner accepts deviations; no gate here is passed by
> a new waiver.
>
> | # | Stage | Result | Left, and who acts |
> |---|---|---|---|
> | 0 | Requirements and interfaces | pass | none (interface check 0 errors, 6 warnings: rows the interface document gives this board that its own table does not carry yet) |
> | 1 | Part selection | pass | none |
> | 2 | Part intake | pass | none |
> | 3 | Schematic | pass | none |
> | 4 | Pre-layout analysis | pass | none |
> | 5 | Floorplan and placement | pass | none |
> | 6 | Routing | pass | none (route-audit residual accepted as D-41; a dead-end chassis branch and 24 acute notches as open items for the owner and the board house) |
> | 7 | Post-layout simulation | fail | owner and board house: DFM aspect 10.7:1 (D-01); the six reports and the current gate pass |
> | 8 | Release package | fail | owner: late analyses, release review, fab package |
> | 9 | Bring-up and test | fail | needs built boards |
>
> Board stage reported by the gates: **6 Routing** (stages 0 to 6 pass; stage 7 fails on the DFM aspect ratio only).
>
> **Stage 2. Part intake.** Datasheet register gate: pass, 0 of 252 part numbers need attention. The polymer
> capacitor now sits on the maker's recommended land (lands 1.35 x 2.70 mm at 2.75 mm centres); register land check
> "match". The gate reads a local datasheet store that is not in Git; in a fresh worktree it reports 95 part numbers
> because that store is missing: link or copy it first.

---

What the format forces:

- **Each stage names who acts**, so a failing gate is either someone's job or a recorded owner decision.
- **The hash is at the top**, so it is clear which board every result belongs to.
- **Known traps are written where they bite** (the missing local datasheet store makes a fresh checkout look worse
  than the board is).
- **"No gate passed by a new waiver"** is stated, so a reader can check that every waiver predates the review or was
  accepted in it.

Later in the same day the owner accepted D-01 pending the board house, and the board reached stage 7
([deviation_lifecycle.md](deviation_lifecycle.md) section 1). The framework has since turned this habit into a
command: its harness's `brief` command writes the stage state and open blockers from the design's checkpoint file at the
start of a session.
