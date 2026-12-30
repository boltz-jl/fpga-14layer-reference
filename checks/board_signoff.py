"""board_signoff.py REPORT BOARD

A post-layout signoff counts only for the board it was run on (stage 7).

Passes when REPORT has a line containing "Result: pass" that also names the first 16 hex digits of BOARD's SHA-256.
Every simulation script on B-100 wrote its pass line as "Result: pass, <what> on board <sha16>", so a DDR4 SI, PDN,
crosstalk or thermal report made on an earlier layout stops counting the moment the board file changes, even by one
via. On B-100 the reports were re-run whenever copper changed, and twice re-signed by hand after a board diff showed
that only text had changed (fabrication-note text, part-number fields): no track, via, zone, pad or net line.

Example:
    python -I checks/board_signoff.py sim/ddr_si/report.md hw/board.kicad_pcb
"""
import sys
import hashlib

if len(sys.argv) != 3:
    sys.exit(__doc__)
rep, brd = sys.argv[1:3]
h = hashlib.sha256(open(brd, "rb").read()).hexdigest()[:16]
try:
    lines = open(rep, encoding="utf-8").read().splitlines()
except FileNotFoundError:
    print("fail: %s missing" % rep)
    sys.exit(1)
ok = [l for l in lines if "Result: pass" in l and h in l]
print(("pass: " + ok[0]) if ok else
      "fail: no 'Result: pass' line for board %s in %s (the report was run on another board)" % (h, rep))
sys.exit(0 if ok else 1)
