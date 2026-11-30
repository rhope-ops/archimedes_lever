#!/usr/bin/env python3
"""Review record: a pull request text must name its review (AGENTS.md "Delivery", the Administrator, 2026-11-30).

The pull-request Action runs it with the text in the environment variable PR_BODY. A line that starts with
"Review:" and says something after the colon passes, for example "Review: reviewer subagent, opus, 0 MAJOR" or,
for lane A, "Review: none (lane A)". Defect it closes: 4 kit pull requests merged with no review on record
(239, 240, 242, 248; docs/reviews/2026-11-30-overhaul-plan.md).

Prevents: a pull request merges with no review on record, so a self-review or no review passes as a fresh one

Usage:
    PR_BODY="..." python3 scripts/check_review_record.py   # exit 0 and REVIEW RECORD PASS, else exit 1
    python3 scripts/check_review_record.py --test          # self-test; prints REVIEW TEST PASS
"""
import os
import re
import sys

LINE = re.compile(r"(?im)^[ \t>*_-]*review:[*_]*[ \t]*\S")


def has_record(body):
    """Say whether a pull request text holds a filled-in "Review:" line.

    Args:
        body: the pull request text (None counts as empty).

    Returns:
        True when one line starts with "Review:" (any case, after list, quote or bold marks) and has text after it.
    """
    return bool(LINE.search(body or ""))


def self_test():
    """Run the cases and print REVIEW TEST PASS.

    Raises:
        AssertionError: when a case gives the wrong answer.
    """
    cases = [("Review: reviewer subagent, opus, 0 MAJOR", True), ("## Lane\nC\n\n- Review: none (lane A)", True),
             ("**Review:** fresh, 1 MAJOR fixed", True), ("review: self-review (lane C)", True),
             ("Review:", False), ("Review:   \n", False), ("No review yet", False), ("", False), (None, False),
             ("The review: was skipped", False)]
    for body, want in cases:
        assert has_record(body) is want, f"case {body!r}: want {want}"
    print("REVIEW TEST PASS")


def main(argv):
    """Check the pull request text in PR_BODY, or run the self-test.

    Args:
        argv: the command line (sys.argv); ["prog", "--test"] runs the self-test.

    Returns:
        0 when the text has a review record or the self-test passed, else 1.
    """
    if argv[1:] == ["--test"]:
        self_test()
        return 0
    if has_record(os.environ.get("PR_BODY")):
        print("REVIEW RECORD PASS")
        return 0
    print("REVIEW RECORD FAIL: the pull request text has no 'Review:' line. Add one that names the reviewer, its model "
          "and the result, or 'Review: none (lane A)' (AGENTS.md \"Delivery\").")
    return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
