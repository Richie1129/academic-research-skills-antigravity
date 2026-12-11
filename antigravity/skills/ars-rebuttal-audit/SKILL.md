---
name: ars-rebuttal-audit
description: "Slash command /ars-rebuttal-audit: ARS academic-paper `rebuttal-audit` mode — QA an existing rebuttal draft against reviewer comments. Run only when the user explicitly types /ars-rebuttal-audit; otherwise let the main ARS skill route the request."
---

> Adapted for Google Antigravity from the Academic Research Skills v3.24.5 command `commands/ars-rebuttal-audit.md` by Cheng-I Wu (CC BY-NC 4.0).
> ARS_ROOT = `<this skill's folder>/../../ars-runtime` (the installer may have written the absolute path here: ARS_ROOT=__ARS_ROOT__). Read `ARS_ROOT/ANTIGRAVITY_ADAPTER.md` for the tool mapping. Never write into ARS_ROOT.

First load the Antigravity skill `academic-paper`: read `../academic-paper/SKILL.md` (next to this skill's folder) and follow it, with the mode and the user's request (the text typed after the command) described below. Use the loaded skill and its supporting files before producing the result.

Trigger the `academic-paper` skill in `rebuttal-audit` mode. Requires BOTH the reviewer comments AND an existing rebuttal/response draft to evaluate. Produces an advisory QA report (per-comment coverage + gaps + risk flags). Does NOT generate a new response, and does NOT emit Schema 11 / Material Passport / verified status (standalone invocation runs outside the pipeline). Fidelity spectrum, low oversight.

If only reviewer comments are present (no draft yet), use `revision-coach` instead.

Mode reference: `ARS_ROOT/MODE_REGISTRY.md` § academic-paper.
Original skill specification: `ARS_ROOT/academic-paper/SKILL.md`.

Resolve ARS resources from `ARS_ROOT`, not from the paper project's working directory. If the skill or a required file cannot be loaded, report the loading failure and stop; do not substitute this command summary for the mode instructions.
