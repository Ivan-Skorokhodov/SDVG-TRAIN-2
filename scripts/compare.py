"""Compare structural records produced by two real graph-load commands."""
from collections import Counter
import json
from pathlib import Path
import sys


def compare(left, right, key):
    counts = [Counter(record[key] for record in records) for records in (left, right)]
    a, b = [{record[key]: record for record in records} for records in (left, right)]
    union = a.keys() | b.keys()
    shared = a.keys() & b.keys()
    unchanged = {i for i in shared if a[i] == b[i]}
    return {
        "added": sorted(b.keys() - a.keys()),
        "removed": sorted(a.keys() - b.keys()),
        "changed": sorted(i for i in shared if a[i] != b[i]),
        "content_agreement": len(unchanged) / len(union) if union else None,
        "duplicates": [{i: n for i, n in sorted(rows.items()) if n > 1} for rows in counts],
        "intersection": len(shared),
        "union": len(union),
        "jaccard": len(shared) / len(union) if union else None,
    }


a, b = (json.loads(Path(file).read_text())["data"] for file in sys.argv[1:])
left = a["version"]["repository"]
right = b["version"]["repository"]
for key in ("commit_oid", "tree_oid"):
    if left[key] != right[key]:
        sys.exit(f"Graph {key} mismatch")
print(json.dumps({
    "commit": left["commit_oid"],
    "tree": left["tree_oid"],
    "state_digests": [graph["version"]["state_digest"] for graph in (a, b)],
    "nodes": compare(a["state"]["nodes"], b["state"]["nodes"], "node_id"),
    "edges": compare(a["state"]["edges"], b["state"]["edges"], "edge_id"),
}, indent=2))
