"""Shared helpers for the project checks in this folder.

These scripts extend board-design-generator's own tools (board-design-generator/tools/*.py) with checks that were specific to the B-100 board. They are
published as examples: the board files are not in this repository, so they will not run here as they stand. Point them
at your own board, waiver lists and deviation register to reuse them.

Configuration (environment variables, all optional):
  DESIGN_ROOT   root of the design repo (default: the current directory)
  KICAD_BIN     folder with kicad-cli and KiCad's python (default: kicad-cli / python on PATH)
  CAP_CMD       a command prefix that caps memory for heavy KiCad runs, e.g. "python -I tools/memcap.py run --proc-gb 8 --"
  REGISTER      the deviation register, a Markdown table (default: docs/deviations.md)

The deviation register is a Markdown table whose rows start with an ID (for example `| D-07 |`) and whose last column is
the status. A waiver counts only while its register entry's status contains "accepted" or "decided": a proposed
deviation does not hide anything.
"""
import csv
import hashlib
import json
import os
import re
import shlex
import shutil
import subprocess
import sys
import tempfile

ROOT = os.path.abspath(os.environ.get("DESIGN_ROOT", os.getcwd()))
KICAD_BIN = os.environ.get("KICAD_BIN", "")
EXE = ".exe" if os.name == "nt" else ""


def kicad_cli():
    return os.path.join(KICAD_BIN, "kicad-cli" + EXE) if KICAD_BIN else "kicad-cli"


def kicad_python():
    return os.path.join(KICAD_BIN, "python" + EXE) if KICAD_BIN else sys.executable


def capped(cmd):
    """Prefix a command with CAP_CMD (memory cap) when one is set."""
    pre = os.environ.get("CAP_CMD", "")
    return (shlex.split(pre) if pre else []) + list(cmd)


def sha16(path):
    return hashlib.sha256(open(path, "rb").read()).hexdigest()[:16]


def load_register(path=None):
    """{entry ID: status text in lower case} from the deviation register."""
    path = path or os.path.join(ROOT, os.environ.get("REGISTER", "docs/deviations.md"))
    reg = {}
    if not os.path.exists(path):
        return reg
    for line in open(path, encoding="utf-8"):
        m = re.match(r"\| ([A-Z]+-\d+) \|", line)
        if m:
            reg[m.group(1)] = line.rstrip().rstrip("|").split("|")[-1].strip().lower()
    return reg


def accepted(reg, entry):
    s = reg.get(entry or "", "")
    return "accepted" in s or "decided" in s


def read_csv(path):
    """Rows of a CSV file; lines starting with # are comments."""
    if not path or not os.path.exists(path):
        return []
    with open(path, encoding="utf-8") as f:
        return list(csv.DictReader(l for l in f if not l.startswith("#")))


def drc_json(board):
    """Path of KiCad's DRC report (JSON, errors and warnings, zones refilled) for BOARD, made once per board content.

    The board is copied with its .kicad_pro and .kicad_dru into a temporary folder first: KiCad's DRC needs the
    project rules beside the board, and the run must not touch the original."""
    h = sha16(board)
    out = os.path.join(tempfile.gettempdir(), "drc_%s.json" % h)
    if os.path.exists(out):
        return out
    w = tempfile.mkdtemp(prefix="drc_")
    stem = os.path.splitext(board)[0]
    for e in (".kicad_pro", ".kicad_dru"):
        if os.path.exists(stem + e):
            shutil.copy(stem + e, os.path.join(w, "b" + e))
    shutil.copy(board, os.path.join(w, "b.kicad_pcb"))
    subprocess.run(capped([kicad_cli(), "pcb", "drc", "--refill-zones", "--format", "json", "--severity-error",
                           "--severity-warning", "-o", out, "b.kicad_pcb"]),
                   cwd=w, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=False)
    return out


class DrcWaivers:
    """Match KiCad DRC findings to a waiver list, one finding per waiver row.

    Waiver CSV columns: type, net, x, y, entry, reason. Pass 1 matches a finding to a row at the listed position (any
    item of the finding, within 0.02 mm). Pass 2 matches a finding whose position moved (KiCad may report another item
    of the same finding after a re-save) to an unused row of the same type and net. Each row is used once, so a new
    finding beyond the listed count still fails. This is what replaced waiving a whole DRC type: a type-level ignore
    also hides every new finding of that type."""

    def __init__(self, rows, reg):
        self.rows, self.reg, self.used = rows, reg, set()

    @staticmethod
    def netof(item):
        m = re.search(r"\[([^\]]*)\]", item.get("description", ""))
        return m.group(1).rsplit("/", 1)[-1] if m else None

    def _hit(self, w, v):
        return w["type"] == v["type"] and any(self.netof(it) == w["net"] for it in v["items"])

    def _by_pos(self, v):
        for i, w in enumerate(self.rows):
            if i in self.used or not self._hit(w, v):
                continue
            for it in v["items"]:
                p = it["pos"]
                if abs(float(w["x"]) - p["x"]) < 0.02 and abs(float(w["y"]) - p["y"]) < 0.02:
                    self.used.add(i)
                    return w["entry"]

    def _by_net(self, v):
        for i, w in enumerate(self.rows):
            if i not in self.used and self._hit(w, v):
                self.used.add(i)
                return w["entry"]

    def assign(self, findings):
        """{id(finding): register entry or None}; position matches first for all findings, then net matches."""
        e = {id(v): self._by_pos(v) for v in findings}
        for v in findings:
            if not e[id(v)]:
                e[id(v)] = self._by_net(v)
        return e
