---
trigger: glob
globs:
  - "**/*.html"
  - "**/*.css"
  - "**/*.js"
  - "**/*.mjs"
---

# UI, HTML, and Web Artifact Rules (Antigravity)

- **Design system:** Follow `docs/brand/fulcrum.json`, `docs/brand/fulcrum.css`, and `docs/brand/workspace-shell.md` where present in the repo.
- **User-facing text:** AGENTS.md "Instructions people follow" and the `instructions` skill.
- **Accessibility & layout verification:** Before reporting a UI change verified, load the `verify` skill and check WCAG AA contrast (4.5:1 text, 3:1 large text/UI parts), ≥ 24×24 px interactive targets, 0 px horizontal overflow at 375 px and 1440 px, keyboard focus order, and `prefers-reduced-motion` using invented sample data only.
- **Previews:** Use Antigravity's `generative_ui` / `web-app-development` skills and standalone `.html` artifacts for previews; never tell the Administrator to open a remote VM `localhost` URL directly.
- **Approval gate:** AGENTS.md "Delivery" (unapproved UI is Lane C: show a preview and wait).
