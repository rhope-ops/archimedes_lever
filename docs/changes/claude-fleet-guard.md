MINOR
`scripts/nipr_guard.py` has new rules NIPR-ELEV (RunAs elevation, `#Requires -RunAsAdministrator`, administrator-role checks), NIPR-TAMPER (AMSI and Defender tampering or posture reads) and a NIPR-5 download-cradle rule. There is no per-line exemption for any NIPR rule: a "guard-allow" text in a comment or a string drops nothing (self-test cases for both, the review repros of 2026-12-07). The fleet guard (`scripts/fleet_guard.py`) follows in the next pull requests of this stack.
A project must: sync the kit and fix each new NIPR-ELEV, NIPR-TAMPER and download-cradle finding in its code.
