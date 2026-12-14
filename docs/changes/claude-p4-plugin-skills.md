PATCH
sync_baseline: a project whose .check.lock says "skills_mode": "plugin" no longer loses every kit skill. The sync leaves out only the 6 skills the archimedes-skills plugin ships (audit, cleanroom, data-change, delegate, handoff, instructions) and still copies deliver, app-ui, round, verify and the rest.
Projects: nothing to do; a plugin-mode project gets the missing skills back at its next sync.
