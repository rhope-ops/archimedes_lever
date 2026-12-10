#!/usr/bin/env python3
"""The logo optimization standard for SVG text (docs/standards/logo-optimization.md), for the kit's mark tools.

Usage:
    from svg_optimize import optimize_svg      # scripts/marks.py, docs/brand/marks/alpha/alpha_master.py
    python3 scripts/svg_optimize.py --test     # self-test; prints SVG OPTIMIZE TEST PASS

Inputs: SVG text. Outputs: the same SVG with straight-line vertices dropped and geometry cut to 1 decimal.
The app HTML builder (scripts/build_app_html.py) keeps its own copy of this routine, because it moves to Anax with the
app shell (docs/plans/2026-12-10-unify-shell-in-anax.md, Phase 2; the Administrator chose option 1A, 2026-12-10).
While both copies are in the kit, the self-test proves that they give the same result for every kit mark.
Standard library only.
Prevents: the kit marks check (scripts/marks.py --check) breaking when the app HTML builder leaves the kit.
Network: none.
Writes: nothing.
Credentials: none.
"""
from __future__ import annotations

import math
import pathlib
import re
import sys

# Coordinates only: transform holds scale() and matrix() factors, where 0.05 must not become 0.0.
RE_SVG_GEOM = re.compile(r'\b(d|points|cx|cy|r|rx|ry|x|y|x1|y1|x2|y2)="([^"]*)"')
RE_LONG_DECIMAL = re.compile(r"(\d\.\d)\d+")

RE_SVG_PATH_D = re.compile(r'(<path\b[^>]*?\sd=")([^"]*)(")')
RE_POLY_ONLY = re.compile(r"^[MLZz\s\d.,eE+-]+$")
RE_NUMBER = re.compile(r"-?\d+(?:\.\d+)?")
# Largest shape error the logo may take: 0.05 of a 512 view box is 0.0125 px at 128 px (the tiles are polylines with a vertex
# about every 0.9 units on a curve, so most vertices lie on a straight line within this error).
LOGO_PATH_TOLERANCE = 0.05


def _rdp(pts: list[tuple[float, float]], eps: float) -> list[tuple[float, float]]:
    """Reduce a polyline with the Ramer-Douglas-Peucker rule (iterative, keeps both end points).

    Args:
        pts: points of one open polyline.
        eps: largest allowed distance between the original points and the reduced line.

    Returns:
        The kept points, in order.
    """
    keep = [False] * len(pts)
    keep[0] = keep[-1] = True
    stack = [(0, len(pts) - 1)]
    while stack:
        lo, hi = stack.pop()
        ax, ay = pts[lo]
        bx, by = pts[hi]
        dx, dy = bx - ax, by - ay
        length = math.hypot(dx, dy)
        far, far_i = -1.0, lo
        for i in range(lo + 1, hi):
            px, py = pts[i]
            dist = abs(dx * (ay - py) - (ax - px) * dy) / length if length else math.hypot(px - ax, py - ay)
            if dist > far:
                far, far_i = dist, i
        if far > eps:
            keep[far_i] = True
            stack += [(lo, far_i), (far_i, hi)]
    return [p for p, k in zip(pts, keep, strict=True) if k]


def _simplify_path_d(d: str) -> str:
    """Drop vertices that lie on a straight line inside LOGO_PATH_TOLERANCE from one path "d" value.

    Args:
        d: path data.

    Returns:
        New path data, or d itself when it has curves, relative commands or anything but M, L and Z.
    """
    if not RE_POLY_ONLY.match(d) or re.search(r"[eE]", d):
        return d
    out = []
    for sub in re.findall(r"[Mm][^Mm]*", d):
        if sub[0] != "M" or re.search(r"[ml]", sub):
            return d
        nums = [float(n) for n in RE_NUMBER.findall(sub)]
        if len(nums) < 6 or len(nums) % 2:
            return d
        pts = list(zip(nums[0::2], nums[1::2], strict=True))
        closed = sub.rstrip().endswith(("Z", "z"))
        kept = _rdp(pts, LOGO_PATH_TOLERANCE)
        out.append("M" + " L".join(f"{x:.1f} {y:.1f}" for x, y in kept) + (" Z" if closed else ""))
    return " ".join(out)


def optimize_svg(svg_text: str) -> str:
    """Apply the logo optimization standard to SVG text: drop straight-line vertices, then cut geometry decimals.

    The standard (docs/standards/logo-optimization.md): vertex tolerance LOGO_PATH_TOLERANCE (0.05 of a 512 view box), 1 decimal
    on coordinates, transform factors untouched. A kit mark that was optimized at its source comes back unchanged (no-op).

    Args:
        svg_text: SVG file contents.

    Returns:
        The optimized SVG text.
    """
    out = svg_text
    # One pass can leave a vertex that the cut decimals made collinear, so the pass repeats until the text holds still
    # (2 passes for every kit mark). The result is a fixed point: a second call returns it unchanged.
    for _ in range(8):
        # Straight-line vertices of the polyline paths go first (full precision), then the decimals are cut.
        step = RE_SVG_PATH_D.sub(lambda m: m.group(1) + _simplify_path_d(m.group(2)) + m.group(3), out)
        # Geometry cut to 1 decimal (0.1 of a 512 view box is 0.025 px at 128 px): the USAF tiles were about 84 KB each, and
        # a paste near the 3,000,000-byte content check limit (Ion) went over it with 2 of them.
        step = RE_SVG_GEOM.sub(lambda m: m.group(1) + '="' + RE_LONG_DECIMAL.sub(r"\1", m.group(2)) + '"', step)
        if step == out:
            break
        out = step
    return out


def self_test() -> int:
    """Run the self-test: fixed point, decimals, and the same result as the builder's copy for every kit mark.

    Returns:
        0 when every case passes, else 1.
    """
    sample = '<svg><path d="M0 0.04 L1 0 L2 0.04 L3 0 L4 0.06 L4 4 Z"/></svg>'
    cases = [
        ("a second run changes nothing", optimize_svg(optimize_svg(sample)) == optimize_svg(sample)),
        ("straight-line vertices go", optimize_svg(sample).count("L") < sample.count("L")),
        ("coordinates keep 1 decimal", 'cx="1.2"' in optimize_svg('<svg><circle cx="1.23456" cy="0" r="1"/></svg>')),
        ("transform factors stay", 'scale(0.05)' in optimize_svg('<svg><g transform="scale(0.05)"/></svg>')),
    ]
    here = pathlib.Path(__file__).resolve().parent
    if (here / "build_app_html.py").is_file():
        sys.path.insert(0, str(here))
        import build_app_html  # noqa: PLC0415 (only while the builder is still in the kit)
        svgs = sorted((here.parent / "docs/brand/marks").glob("*/*.svg"))
        # The kit marks are optimized already, so each mark also goes in with 2 more digits on each decimal (input
        # that both copies must change); a copy that cut less or kept more vertices then gives another result.
        texts = [(p.name, p.read_text(encoding="utf-8")) for p in svgs]
        texts += [(p + " (more digits)", re.sub(r"(\d\.\d)", r"\g<1>37", t)) for p, t in texts]
        texts += [("sample", sample), ("points", '<svg><polygon points="1.23456,2.34567 3.45678,4.56789"/></svg>')]
        changed = sum(optimize_svg(t) != t for _, t in texts)
        diff = [name for name, t in texts if optimize_svg(t) != build_app_html.optimize_svg(t)]
        cases.append((f"same result as build_app_html for {len(texts)} inputs, {changed} of them changed (differ: {diff[:3]})",
                      bool(svgs) and changed > len(svgs) and not diff))
    failed = [name for name, ok in cases if not ok]
    for name, ok in cases:
        print(("PASS  " if ok else "FAIL  ") + name)
    print("SVG OPTIMIZE TEST " + ("FAIL" if failed else "PASS"))
    return 1 if failed else 0


if __name__ == "__main__":
    if sys.argv[1:] != ["--test"]:
        print("usage: python3 scripts/svg_optimize.py --test", file=sys.stderr)
        sys.exit(2)
    sys.exit(self_test())
