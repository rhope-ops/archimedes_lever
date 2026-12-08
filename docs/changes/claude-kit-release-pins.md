PATCH
kit.config.json kit_tag and the 7 caller workflow templates (docs/templates/workflows/*.yml) still pinned @v1.4.1, so v1.5.0 and v1.6.0 shipped callers that point at the v1.4.1 reusable workflows. They now pin @v1.6.1, the next release (release.yml checks kit_tag equals v<KIT_VERSION>).
Projects: run the sync; caller workflows must pin @v1.6.1 (re-pin any that pin @v1.4.1, @v1.5.0 or @v1.6.0).
