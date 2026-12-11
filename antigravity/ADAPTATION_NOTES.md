# Adaptation notes (CC BY-NC 4.0 change log)

This package is an unofficial adaptation of **Academic Research Skills (ARS) v3.24.5**
by Cheng-I Wu (https://github.com/Imbad0202/academic-research-skills, upstream commit
82eb8c1), licensed CC BY-NC 4.0. The adaptation is released under the same licence,
for non-commercial use only. It is not endorsed by the original author or by Google.

## What was changed

### New files
- `plugin.json` — Antigravity plugin manifest.
- `install.py` — stdlib-only installer (plugin or loose layout, global or workspace scope, `--bundle` to build a self-contained plugin folder for `agy plugin install`,
  replaces each file's ARS_ROOT statement with one absolute path on install, can uninstall).
- `README.md` (Traditional Chinese), this file.
- `skills/deep-research`, `skills/academic-paper`, `skills/academic-paper-reviewer`,
  `skills/academic-pipeline`, `skills/sr-screener` — rewritten SKILL.md files under the
  Antigravity 24 KB preload limit. Each keeps the original routing core verbatim and all
  modes, gates and MUST/NEVER rules in condensed form, with a line-range index into the
  unmodified originals under `ars-runtime/`. The originals stay authoritative.
- `skills/ars-*` (16) — the original slash commands converted to skills
  (Antigravity deprecates workflows in favour of skills).
- `skills/taiwan-literature` — new skill: Taiwanese academic sources (Airiti, TPI,
  TCI-HSS, NDLTD, HyRead, NAER, GRB, GPI), TSSCI/THCI list CSV, helper script.
- `skills/taiwan-policy-news` — new skill: Taiwanese government RSS/open data,
  news media (incl. CommonWealth via the user's own signed-in browser), and a
  Taiwan–international alignment template.
- `agents/ars-research-architect.md`, `ars-synthesis.md`, `ars-report-compiler.md`,
  `ars-screening-reviewer.md` — the four plugin-exposed agents in Antigravity subagent
  format; original prompt bodies unchanged, with a short adaptation preamble.
- `agents/ars-role-runner.md` — new generic subagent that loads any ARS role file.
- `rules/ars-antigravity.md` — model_decision rule with the adaptation conventions.
- `ars-runtime/ANTIGRAVITY_ADAPTER.md` — tool mapping, subagent dispatch, provenance
  fields, what is not ported.
- `ars-runtime/LARGE_FILES.md` — chunked-read line ranges for 56 large files.

### Modified upstream files (both also in `runtime-overlay/`)
- `sr-screener/scripts/srlib.py` — `"ars-screening-reviewer"` added to `_REVIEWER_NAMES`
  so the read-only Antigravity subagent is recognised as a lean reviewer.
- `sr-screener/scripts/build_outputs.py` — generated methods text says the screener was
  "adapted for and running in Google Antigravity" instead of "running in Claude Code".

### GitHub repository layout only
- The repository root `README.md` gets a short note at the top pointing to `antigravity/`. The adaptation lives in `antigravity/`; `install.py` builds `ars-runtime` from the repository root and applies `runtime-overlay/`.
- `scripts/check_v3_10_134_write_scope.py` (upstream CI lint) skips the top-level `antigravity/` folder in its I5 agent-roster scan. Antigravity subagents are not governed by the Claude Code write-scope hook that this lint protects, so without the skip the inherited Spec Consistency workflow fails on this repository.

### Removed from the runtime copy
`.git`, `.github`, `.claude`, `.claude-plugin`, `hooks/`, `evals/`, `tests/`,
`plugin-evals*`, `audits/`, `pi/`, `examples/pi`, `scripts/test_*` (maintainer/test
material, not part of the user workflow). All other upstream content is unchanged.

### Not ported
- PreToolUse write-scope guard (Antigravity hook payloads carry no agent identity).
- SessionStart announcement and update reminder.
- Maintainer calibration harnesses that call the `claude` / `codex` CLIs.
