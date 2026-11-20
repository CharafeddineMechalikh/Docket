"""Check whether the compression pass changed figure includes, captions or image bytes."""
import hashlib
import re
from pathlib import Path

P = Path(__file__).resolve().parents[2] / "paper"
old = (P / "main_before_compression.tex").read_text(encoding="utf-8")
new = (P / "main.tex").read_text(encoding="utf-8")


def includes(t):
    return re.findall(r"\\includegraphics\[([^]]*)\]\{([^}]*)\}", t)


def braced(text, start):
    """Return contents of the {...} beginning at text[start], balancing nested braces."""
    depth = 0
    for i in range(start, len(text)):
        if text[i] == "{":
            depth += 1
        elif text[i] == "}":
            depth -= 1
            if depth == 0:
                return text[start + 1:i]
    raise ValueError("unbalanced braces")


def captions(t):
    out = {}
    for block in re.findall(r"\\begin\{figure\}.*?\\end\{figure\}", t, re.S):
        m = re.search(r"\\caption\{", block)
        label = re.search(r"\\label\{(fig:[^}]*)\}", block)
        if m and label:
            out[label.group(1)] = re.sub(r"\s+", " ", braced(block, m.end() - 1)).strip()
    return out


a, b = includes(old), includes(new)
print(f"includegraphics: old={len(a)} new={len(b)} identical={a == b}")
for x, y in zip(a, b):
    if x != y:
        print("  DIFF", x, "->", y)

ca, cb = captions(old), captions(new)
print(f"figure captions: old={len(ca)} new={len(cb)}")
changed = [k for k in sorted(set(ca) | set(cb)) if ca.get(k) != cb.get(k)]
print("captions changed:", changed or "none")
for k in changed:
    print(f"\n--- {k} ---\nOLD: {ca.get(k)}\nNEW: {cb.get(k)}")

print("\nEmbedded figure files (bytes):")
for _, name in b:
    f = P / "figures" / name
    if f.exists():
        h = hashlib.sha256(f.read_bytes()).hexdigest()[:12]
        print(f"  {name:32s} {f.stat().st_size:>8d} B  sha256:{h}")
    else:
        print(f"  {name:32s} MISSING")
