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


class Mark(str):
    """A conflict marker line that this driver inserted; a file row with the same text is a plain str, never a Mark."""


MARK_OURS = Mark("<<<<<<< ours")
MARK_SPLIT = Mark("=======")   # also a Markdown heading underline: only Mark instances count as markers
MARK_THEIRS = Mark(">>>>>>> theirs")


def read_lines(path):
    """Read a UTF-8 file as a list of lines; a missing file counts as empty.

    Args:
        path: the file to read.

    Returns:
        (lines, ends_with_newline).
    """
    try:
        with open(path, encoding="utf-8", errors="surrogateescape", newline="") as handle:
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
            # A pure insert (start == end) changes no base row, so it never conflicts.
            overlap = o1 < o2 and t1 < t2 and o1 < t2 and t1 < o2
            if overlap and o_new != t_new:
                found.append((o_new, t_new, min(o1, t1)))
    return found


class UnplacedConflict(Exception):
    """A conflict block has no safe place in the result; main() then writes the whole file as one conflict."""


def find_run(lines, run):
    """Return the index where `run` starts as a contiguous run in `lines`, or None (also for an empty run)."""
    for i in range(len(lines) - len(run) + 1) if run else ():
        if lines[i:i + len(run)] == run:
            return i
    return None


def place_blocks(out, base, conflicts):
    """Replace each conflicting ours-hunk in `out` with a marker block.

    Args:
        out: the merged lines so far; changed in place.
        base: the lines of the base file.
        conflicts: the tuples from find_conflicts.

    Returns:
        The set of theirs' lines that sit in a block.
    """
    in_blocks = set()
    for o_new, t_new, start in conflicts:
        block = [MARK_OURS, *o_new, MARK_SPLIT, *t_new, MARK_THEIRS]
        idx = find_run(out, o_new)
        if o_new and idx is None:  # ours' hunk is no longer one run in the result: no safe place for a block
            raise UnplacedConflict(o_new[0])
        if o_new:
            out[idx:idx + len(o_new)] = block
        else:  # ours removed the rows: the block goes after the nearest base row before the hunk that is still in the result
            before = [i for i, line in enumerate(out) if line in set(base[:start])]
            idx = before[-1] + 1 if before else 0
            out[idx:idx] = block
        in_blocks.update(t_new)
    return in_blocks


def anchors_for_new(theirs, wanted, kept):
    """Map each anchor line (None = the top) to the new theirs lines that follow it, in order.

    Args:
        theirs: the lines of their file.
        wanted: the set of their new lines to place.
        kept: the set of lines already in the result.

    Returns:
        A dict from an anchor line (or None) to a list of new lines.
    """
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
    """Merge three lists of lines, line by line.

    Args:
        base: the common ancestor's lines.
        ours: our lines (all kept).
        theirs: their lines (their removals and new lines apply).

    Returns:
        (merged_lines, conflict_count).
    """
    base_set, ours_set, theirs_set = set(base), set(ours), set(theirs)
    conflicts = find_conflicts(base, ours, theirs)
    for k in (0, 1):   # a hunk of one side in 2+ conflicts: its blocks would repeat or nest
        if len({tuple(c[k]) for c in conflicts}) < len(conflicts):
            raise UnplacedConflict("a hunk in 2+ conflicts")
    removed = base_set - theirs_set  # theirs removed or edited these rows
    out = [line for line in ours if line not in removed or line in theirs_set]
    in_blocks = place_blocks(out, base, conflicts)
    marks = [line for line in out if isinstance(line, Mark)]
    if marks != [MARK_OURS, MARK_SPLIT, MARK_THEIRS] * len(conflicts):   # nested or broken blocks
        raise UnplacedConflict("marker blocks do not balance")
    wanted = {line for line in theirs if line not in base_set and line not in ours_set and line not in in_blocks}
    pos = anchors_for_new(theirs, wanted, set(out))
    result, seen = [], set()

    def emit(line):
        """Append a line, then the new theirs lines anchored on it."""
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
    """Merge the three files named on the command line and write the result over ours.

    Args:
        argv: the program name, then the base, ours and theirs paths.

    Returns:
        The exit code: 0 clean, 1 conflict, 2 usage.
    """
    if len(argv) != 4:
        print("usage: merge_rows.py BASE OURS THEIRS", file=sys.stderr)
        return 2
    base, _ = read_lines(argv[1])
    ours, ours_nl = read_lines(argv[2])
    theirs, theirs_nl = read_lines(argv[3])   # surrogateescape: any bytes read and write back unchanged
    try:
        result, conflicts = merge_rows(base, ours, theirs)
    except Exception as err:  # pylint: disable=broad-except  # any failure: one whole-file conflict, never a silent ours-only file
        print(f"merge_rows: no row-level merge ({type(err).__name__}: {err}); the whole file is one conflict", file=sys.stderr)
        result, conflicts = [MARK_OURS, *ours, MARK_SPLIT, *theirs, MARK_THEIRS], 1
    ends = ours_nl if ours else theirs_nl
    with open(argv[2], "w", encoding="utf-8", errors="surrogateescape", newline="") as handle:
        handle.write("\n".join(result) + ("\n" if (ends or conflicts) and result else ""))
    if conflicts:
        print("merge_rows: %d conflict(s) in %s: both sides changed the same row; keep one version and delete the markers"
              % (conflicts, argv[2]), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
