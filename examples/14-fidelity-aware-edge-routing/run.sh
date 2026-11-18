#!/usr/bin/env bash
# Replays the six placement-by-fidelity arms at the base overhead level. The only thing that
# changes between them is the placement rule and whether the fidelity ladder is enabled, so the
# difference in attainment is the interaction the example measures.
#
# Usage: examples/14-fidelity-aware-edge-routing/run.sh [output root]
#
# The default output root is examples/14-fidelity-aware-edge-routing/results. For the full
# 24-cell, 20-seed factorial behind FINDINGS.md use scripts/run_ex14.ps1 followed by
# python results/fidelity_ablation/aggregate.py.
set -eu
. "$(dirname "$0")/../common.sh"
OUT=${1:-examples/14-fidelity-aware-edge-routing/results}
SCEN=examples/14-fidelity-aware-edge-routing/scenarios
NAMES="ex14-naive ex14-fidelity ex14-edge-nofid ex14-static-edge ex14-joint-nofid ex14-joint"

for name in $NAMES; do
	dest="$OUT/$name"
	mkdir -p "$dest"
	echo "== $name"
	docket -o "$OUT" "$SCEN/$name.properties" > "$dest/console.txt" 2>&1 || {
		echo "FAILED $name, see $dest/console.txt" >&2
		exit 1
	}
	grep -E "^mean over" "$dest/console.txt" | sed "s/^/   /"
done

# Three repetitions run, so keep the aggregate artifacts and drop every per-request table.
for name in $NAMES; do
	rm -rf "$OUT/$name"/rep*
done
