"""Run a clean-checkout reproduction at the consolidated immutable release and archive logs/checksums.

Usage: python scripts/revision_tools/clean_checkout_audit.py <worktree_dir> <out_dir>
"""
import hashlib
import subprocess
import sys
from pathlib import Path

wt = Path(sys.argv[1])
out = Path(sys.argv[2])
out.mkdir(parents=True, exist_ok=True)

log = out / "clean_checkout_build.log"
with log.open("w", encoding="utf-8") as fh:
    mvn = r"C:\Program Files (x86)\apache-maven-3.8.1\bin\mvn.cmd"
    r = subprocess.run([mvn, "-q", "clean", "package"], cwd=wt, stdout=fh,
                       stderr=subprocess.STDOUT, timeout=900, shell=True)
print(f"mvn clean package exit={r.returncode} (log: {log.name})")

# Verify the tag identity and record what was checked out.
tag = subprocess.run(["git", "rev-parse", "HEAD"], cwd=wt, capture_output=True,
                     text=True).stdout.strip()
(out / "clean_checkout_commit.txt").write_text(tag + "\n", encoding="utf-8")
print(f"checked out commit: {tag}")

# Checksum the committed artifacts that carry the principal reported numbers.
targets = [
    "examples/calibration/measurements/t4-cross-model-grid-2026-11-19.csv",
    "examples/calibration/measurements/t4-multi-model-summary-2026-11-19.csv",
    "examples/calibration/measurements/hf-transformers-t4-2026-11-18.json",
    "results/review_experiments/E18_profile_comparison.csv",
    "examples/real-traces/data/manifest.json",
]
lines = []
for rel in targets:
    p = wt / rel
    if p.exists():
        h = hashlib.sha256(p.read_bytes()).hexdigest()
        lines.append(f"{h}  {rel}")
    else:
        lines.append(f"MISSING  {rel}")
(out / "artifact_checksums.sha256").write_text("\n".join(lines) + "\n", encoding="utf-8")
print(f"checksummed {sum(1 for x in lines if not x.startswith('MISSING'))} of {len(targets)} artifacts")
