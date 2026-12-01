"""Summarize runner command records without overwriting raw output."""
import json
from pathlib import Path
import sys

folder = Path(sys.argv[1])
rows = []
for command in sorted(folder.glob("*.command")):
    step = command.stem
    row = {"step": step, "role": "operator", "command": command.read_text().strip()}
    for key, suffix in (("started_utc", "started"), ("finished_utc", "finished")):
        path = folder / f"{step}.{suffix}"
        row[key] = path.read_text().strip() if path.exists() else None
    status = folder / f"{step}.exit"
    row["exit"] = int(status.read_text()) if status.exists() else None
    timing = folder / f"{step}.time"
    row["time"] = {}
    if timing.exists():
        for line in timing.read_text().splitlines():
            key, separator, value = line.partition("=")
            if separator:
                row["time"][key] = float(value)
    row["artifacts"] = [f"{step}.stdout", f"{step}.stderr"]
    rows.append(row)
for row in sorted(rows, key=lambda row: row["started_utc"] or ""):
    print(json.dumps(row, ensure_ascii=False))
