---
name: ars-full
description: "Slash command /ars-full: ARS full pipeline — research → write → review → revise → finalize. Run only when the user explicitly types /ars-full; otherwise let the main ARS skill route the request."
---

> Adapted for Google Antigravity from the Academic Research Skills v3.24.5 command `commands/ars-full.md` by Cheng-I Wu (CC BY-NC 4.0).
> ARS_ROOT = `<this skill's folder>/../../ars-runtime` (the installer may have written the absolute path here: ARS_ROOT=__ARS_ROOT__). Read `ARS_ROOT/ANTIGRAVITY_ADAPTER.md` for the tool mapping. Never write into ARS_ROOT.

First load the Antigravity skill `academic-pipeline`: read `../academic-pipeline/SKILL.md` (next to this skill's folder) and follow it, with the mode and the user's request (the text typed after the command) described below. Use the loaded skill and its supporting files before producing the result.

Trigger the `academic-pipeline` orchestrator (`(pipeline)` in `ARS_ROOT/MODE_REGISTRY.md` — the orchestrator has no named mode of its own). Loads the skill and executes the complete academic research workflow (10-stage orchestration: deep-research → academic-paper → integrity → academic-paper-reviewer → revision → re-review → final integrity → finalize).

Mode reference: `ARS_ROOT/MODE_REGISTRY.md` § academic-pipeline.
Original skill specification: `ARS_ROOT/academic-pipeline/SKILL.md`.

Resolve ARS resources from `ARS_ROOT`, not from the paper project's working directory. If the skill or a required file cannot be loaded, report the loading failure and stop; do not substitute this command summary for the mode instructions.
