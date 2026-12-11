---
name: ars-disclosure
description: "Slash command /ars-disclosure: ARS academic-paper `disclosure` mode — venue applicability/status bundle or policy-anchor render. Run only when the user explicitly types /ars-disclosure; otherwise let the main ARS skill route the request."
---

> Adapted for Google Antigravity from the Academic Research Skills v3.24.5 command `commands/ars-disclosure.md` by Cheng-I Wu (CC BY-NC 4.0).
> ARS_ROOT = `<this skill's folder>/../../ars-runtime` (the installer may have written the absolute path here: ARS_ROOT=__ARS_ROOT__). Read `ARS_ROOT/ANTIGRAVITY_ADAPTER.md` for the tool mapping. Never write into ARS_ROOT.

First load the Antigravity skill `academic-paper`: read `../academic-paper/SKILL.md` (next to this skill's folder) and follow it, with the mode and the user's request (the text typed after the command) described below. Use the loaded skill and its supporting files before producing the result.

Trigger the `academic-paper` skill in standalone `disclosure` mode. Agent 9 must load `ARS_ROOT/academic-paper/references/disclosure_mode_protocol.md` before rendering; the generic formatter disclosure is not a fallback. The default venue path returns `REQUIRED`, `ACTION_ONLY`, `NOT_REQUIRED`, or `UNKNOWN` applicability plus an explicit typed halt status when needed (15 policy targets supported: ICLR / NeurIPS / Nature / Science / ACL / EMNLP plus medical-publishing targets — ICMJE / NEJM / The Lancet / JAMA / BMJ / PLOS / Frontiers / publisher-wide 中华护理杂志社 / journal-level 国际眼科杂志). The `--policy-anchor` path uses its separate anchor-specific renderer. Fidelity spectrum, low oversight.

Mode reference: `ARS_ROOT/MODE_REGISTRY.md` § academic-paper.
Original skill specification: `ARS_ROOT/academic-paper/SKILL.md`.

Resolve ARS resources from `ARS_ROOT`, not from the paper project's working directory. If the skill or a required file cannot be loaded, report the loading failure and stop; do not substitute this command summary for the mode instructions.
