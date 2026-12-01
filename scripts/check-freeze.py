"""Check the shape of the public admission receipt; the evaluator verifies its custody."""
import hashlib
import json
from pathlib import Path
import re
import sys
from datetime import datetime, timezone

freeze = json.loads(Path(sys.argv[1]).read_text())
manifest = Path(__file__).resolve().parents[1] / "manifest.json"
vertical = freeze["vertical"]
budget = freeze["budget"]
timestamp = datetime.fromisoformat(freeze["frozen_at_utc"]) if freeze["frozen_at_utc"] else None
required = ("evaluator", "owner", "private_receipt", "isolation_receipt", "runtime_receipt")
limits = ("command_wall_s", "total_wall_s", "cpu_cores", "ram_mib", "disk_mib",
          "operator_min", "reviewer_min")
valid = (
    freeze["status"] == "FROZEN_APPROVED"
    and timestamp is not None and timestamp.tzinfo is not None
    and timestamp <= datetime.now(timezone.utc)
    and all(isinstance(freeze[key], str) and freeze[key].strip() for key in required)
    and freeze["manifest_sha256"] == hashlib.sha256(manifest.read_bytes()).hexdigest()
    and bool(re.fullmatch(r"[a-f0-9]{64}", freeze["private_sha256"] or ""))
    and all(vertical[key] for key in ("scenario", "in_scope", "out_of_scope"))
    and all(type(budget[key]) is int and budget[key] > 0 for key in limits)
    and budget["total_wall_s"] >= budget["command_wall_s"]
    and budget["cost_max"] == 0
    and type(freeze["drift_enabled"]) is bool
)
if not valid:
    sys.exit("Public freeze incomplete or manifest digest mismatch")
print(budget["command_wall_s"], budget["total_wall_s"], str(freeze["drift_enabled"]).lower())
