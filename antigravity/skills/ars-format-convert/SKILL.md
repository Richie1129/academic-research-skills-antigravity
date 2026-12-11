---
name: ars-format-convert
description: "Slash command /ars-format-convert: ARS academic-paper `format-convert` mode — convert to LaTeX / DOCX / PDF / Markdown. Run only when the user explicitly types /ars-format-convert; otherwise let the main ARS skill route the request."
---

> Adapted for Google Antigravity from the Academic Research Skills v3.24.5 command `commands/ars-format-convert.md` by Cheng-I Wu (CC BY-NC 4.0).
> ARS_ROOT = `<this skill's folder>/../../ars-runtime` (the installer may have written the absolute path here: ARS_ROOT=__ARS_ROOT__). Read `ARS_ROOT/ANTIGRAVITY_ADAPTER.md` for the tool mapping. Never write into ARS_ROOT.

First load the Antigravity skill `academic-paper`: read `../academic-paper/SKILL.md` (next to this skill's folder) and follow it, with the mode and the user's request (the text typed after the command) described below. Use the loaded skill and its supporting files before producing the result.

Trigger the `academic-paper` skill in `format-convert` mode. Converts a paper between LaTeX, DOCX (via Pandoc), PDF, or Markdown, and converts citation styles between major formats. Fidelity spectrum, low oversight.

Mode reference: `ARS_ROOT/MODE_REGISTRY.md` § academic-paper.
Original skill specification: `ARS_ROOT/academic-paper/SKILL.md`.

Resolve ARS resources from `ARS_ROOT`, not from the paper project's working directory. If the skill or a required file cannot be loaded, report the loading failure and stop; do not substitute this command summary for the mode instructions.
