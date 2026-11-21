"""Replace a section bounded by marker lines with new text, preserving labelled tables."""
import sys
from pathlib import Path

path = Path(sys.argv[1])
start_marker = sys.argv[2]
end_marker = sys.argv[3]
new_file = Path(sys.argv[4])

lines = path.read_text(encoding="utf-8").splitlines()
start = next(i for i, l in enumerate(lines) if l.strip() == start_marker)
end = next(i for i, l in enumerate(lines) if i > start and l.strip() == end_marker)
new = new_file.read_text(encoding="utf-8").rstrip("\n").splitlines()
lines[start:end] = new
path.write_text("\n".join(lines) + "\n", encoding="utf-8")
print(f"replaced lines {start+1}..{end} in {path.name} ({len(new)} new lines)")
