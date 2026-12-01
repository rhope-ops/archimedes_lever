#!/usr/bin/env python3
"""Git merge driver for a newest-first table file with one row per line (docs/DECISIONS.md): a line-level 3-way merge.

Usage:      python3 scripts/merge_rows.py BASE OURS THEIRS   (git passes %O %A %B; the result is written to OURS)
Run by:     git, through `.gitattributes` (`docs/DECISIONS.md merge=rows`) and the config key `merge.rows.driver`
            (`python3 scripts/merge_rows.py %O %A %B`; scripts/session_checkin.sh sets it). Without the config git uses its
            own merge, so nothing breaks.
Input:      three UTF-8 text files, each line one row.
Output:     the merged file in OURS. Exit 0: clean. Exit 1: conflict, with a message on stderr and git-style markers in the file.
Rules:      keep every line of ours; remove a base line that theirs removed or edited (unless ours already lacks it);
            add each line that is new in theirs (not in base, not in ours) after the nearest line before it in theirs that
            is in the result (a new line anchored on another new line follows it; a line before any anchor goes first).
Conflict:   both sides changed or removed the same base rows and the replacement lines differ. The file then holds
            `<<<<<<< ours`, ours' lines, `=======`, theirs' lines and `>>>>>>> theirs` in place of the rows.
Limit:      lines are compared by value, so a line that appears twice (a blank line) is one line; a table row is unique.
Self-test:  python3 scripts/merge_rows_test.py
Prevents:   a merge conflict in a shared table that every parallel session edits at the top, and the silent return of a row
            that a branch edited (what git's `union` merge does)
Network:    none.
Writes:     the OURS file given on the command line.
Credentials: none.
"""
import difflib
import sys

MARK_OURS = "<<<<<<< ours"
MARK_SPLIT = "======="
MARK_THEIRS = ">>>>>>> theirs"


def read_lines(path):
    """Return (lines, ends_with_newline) of a UTF-8 file; a missing file counts as empty."""
    try:
        with open(path, encoding="utf-8", newline="") as handle:
            text = handle.read()
    except FileNotFoundError:
        return [], True
    if not text:
        return [], True
    ends = text.endswith("\n")
    return (text[:-1] if ends else text).split("\n"), ends


def changed_hunks(base, side):
    """Return the hunks where `side` differs from `base`: tuples (base_start, base_end, new_lines)."""
    matcher = difflib.SequenceMatcher(None, base, side, autojunk=False)
    return [(i1, i2, side[j1:j2]) for tag, i1, i2, j1, j2 in matcher.get_opcodes() if tag != "equal"]


def find_conflicts(base, ours, theirs):
    """Return (ours_lines, theirs_lines, base_start) for each pair of hunks that change the same base rows differently."""
    found = []
    for o1, o2, o_new in changed_hunks(base, ours):
        for t1, t2, t_new in changed_hunks(base, theirs):
            overlap = o1 < t2 and t1 < o2  # a pure insert (start == end) never overlaps
            if overlap and o_new != t_new:
                found.append((o_new, t_new, min(o1, t1)))
    return found


def place_blocks(out, base, conflicts):
    """Replace each conflicting ours-hunk in `out` with a marker block; return the lines that sit in a block."""
    in_blocks = set()
    for o_new, t_new, start in conflicts:
        block = [MARK_OURS, *o_new, MARK_SPLIT, *t_new, MARK_THEIRS]
        if o_new and out[out.index(o_new[0]):][:len(o_new)] == o_new:
            idx = out.index(o_new[0])
            out[idx:idx + len(o_new)] = block
        else:  # ours removed the rows: the block goes after the nearest base row before the hunk that is still in the result
            before = [i for i, line in enumerate(out) if line in set(base[:start])]
            idx = before[-1] + 1 if before else 0
            out[idx:idx] = block
        in_blocks.update(t_new)
    return in_blocks


def anchors_for_new(theirs, wanted, kept):
    """Map each anchor line (None = the top) to the new theirs lines that follow it, in order."""
    pos = {}
    for i, line in enumerate(theirs):
        if line not in wanted:
            continue
        j = i - 1
        while j >= 0 and theirs[j] not in kept and theirs[j] not in wanted:
            j -= 1
        pos.setdefault(theirs[j] if j >= 0 else None, []).append(line)
    return pos


def merge_rows(base, ours, theirs):
    """Return (merged_lines, conflict_count) of the line-level 3-way merge of three lists of lines."""
    base_set, ours_set, theirs_set = set(base), set(ours), set(theirs)
    conflicts = find_conflicts(base, ours, theirs)
    removed = base_set - theirs_set  # theirs removed or edited these rows
    out = [line for line in ours if line not in removed or line in theirs_set]
    in_blocks = place_blocks(out, base, conflicts)
    wanted = {line for line in theirs if line not in base_set and line not in ours_set and line not in in_blocks}
    pos = anchors_for_new(theirs, wanted, set(out))
    result, seen = [], set()

    def emit(line):
        result.append(line)
        for new in pos.get(line, []):
            if new not in seen:
                seen.add(new)
                emit(new)

    for new in pos.get(None, []):
        seen.add(new)
        emit(new)
    for line in out:
        emit(line)
    return result, len(conflicts)


def main(argv):
    """Merge argv[1:4] (base, ours, theirs); write ours; return the exit code (0 clean, 1 conflict, 2 usage)."""
    if len(argv) != 4:
        print("usage: merge_rows.py BASE OURS THEIRS", file=sys.stderr)
        return 2
    base, _ = read_lines(argv[1])
    ours, ours_nl = read_lines(argv[2])
    theirs, theirs_nl = read_lines(argv[3])
    result, conflicts = merge_rows(base, ours, theirs)
    ends = ours_nl if ours else theirs_nl
    with open(argv[2], "w", encoding="utf-8", newline="") as handle:
        handle.write("\n".join(result) + ("\n" if ends and result else ""))
    if conflicts:
        print("merge_rows: %d conflict(s) in %s: both sides changed the same row; keep one version and delete the markers"
              % (conflicts, argv[2]), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
