#!/usr/bin/env python3
"""Install Academic Research Skills for Antigravity (adaptation of ARS v3.24.5, CC BY-NC 4.0).

Layouts
  plugin  (default) copy this whole folder as an Antigravity plugin:
            global    -> ~/.gemini/config/plugins/academic-research-skills-agy/
            workspace -> <workspace>/.agents/plugins/academic-research-skills-agy/
  loose   copy skills, agents, rules and the runtime as plain customizations:
            global    -> ~/.gemini/config/{skills,agents,rules}/ + ~/.gemini/config/ars-runtime/
            workspace -> <workspace>/.agents/{skills,agents,rules}/ + <workspace>/.agents/ars-runtime/
          Use loose if your Antigravity surface does not load plugins from those folders.
  --bundle DIR  only build a self-contained plugin folder (with ars-runtime) in DIR, for
          Antigravity's own `agy plugin install DIR/academic-research-skills-agy`.

The installer writes the absolute ARS_ROOT path into every SKILL.md, agent and rule
(replacing the __ARS_ROOT__ placeholder) and records what it installed in
<target>/.ars-agy-install.json so that --uninstall removes exactly those files.
Standard library only. Works on macOS, Linux and Windows.
"""
import argparse
import json
import re
import shutil
import sys
from pathlib import Path

NAME = "academic-research-skills-agy"
HERE = Path(__file__).resolve().parent
PLACEHOLDER = "__ARS_ROOT__"
MANIFEST = ".ars-agy-install.json"


def base_dir(scope, workspace):
    if scope == "global":
        return Path.home() / ".gemini" / "config"
    if not workspace:
        sys.exit("--workspace is required with --scope workspace")
    return Path(workspace).expanduser().resolve() / ".agents"


# Each source file states ARS_ROOT twice: a relative rule (used when the folder is installed
# as-is, e.g. by `agy plugin install`) and a __ARS_ROOT__ placeholder. On install we replace the
# whole statement with exactly one absolute path, so no file carries two contradictory paths.
_ROOT_PATTERNS = [
    # main and command skills
    re.compile(r"ARS_ROOT = `<this skill's folder>/\.\./\.\./ars-runtime` \(the installer may have "
               r"written the absolute path here: ARS_ROOT=__ARS_ROOT__\)"),
    # taiwan-literature / taiwan-policy-news (wrapped over several lines)
    re.compile(r"`ARS_ROOT` = `<this skill's folder>/\.\./\.\./ars-runtime`\.\s+The installer may write "
               r"the absolute\s+path here: `ARS_ROOT=__ARS_ROOT__` \(if (?:it still reads|the placeholder is "
               r"still) `__ARS_ROOT__`, use the\s+relative\s+rule\)\."),
    # subagents
    re.compile(r"ARS_ROOT = __ARS_ROOT__ \(if that still reads as a placeholder, use the ARS_ROOT path "
               r"(?:the caller gave|given) in your prompt\)"),
]


def fill_placeholder(paths, ars_root):
    root = ars_root.as_posix()
    stated = f"ARS_ROOT = `{root}` (absolute path written by the installer)"
    for p in paths:
        if p.suffix != ".md" or not p.is_file():
            continue
        text = p.read_text(encoding="utf-8")
        if PLACEHOLDER not in text:
            continue
        for pat in _ROOT_PATTERNS:
            text = pat.sub(lambda m: stated + ("." if m.group(0).endswith(".") else ""), text)
        if PLACEHOLDER in text:
            print(f"  note: plain placeholder replaced in {p}")
            text = text.replace(PLACEHOLDER, root)
        p.write_text(text, encoding="utf-8")


EXCLUDE_TOP = {".git", ".github", ".claude", ".claude-plugin", "hooks", "evals", "tests", "audits",
               "pi", "antigravity", "node_modules", "plugin-evals", "plugin-evals-citation-check",
               "plugin-evals-citation-locale"}


def _runtime_ignore(repo):
    def ignore(dirpath, names):
        d = Path(dirpath)
        out = {n for n in names if n in ("__pycache__",) or n.endswith(".pyc")}
        if d == repo:
            out |= {n for n in names if n in EXCLUDE_TOP}
        if d == repo / "scripts":
            out |= {n for n in names if n.startswith("test_")}
        if d == repo / "examples":
            out |= {"pi"} & set(names)
        return out
    return ignore


def stage_runtime(dst, dry):
    """Put ars-runtime at dst: the bundled copy if present, else build it from the repository
    this folder sits in (the GitHub fork layout) plus runtime-overlay/."""
    bundled = HERE / "ars-runtime"
    if bundled.is_dir():
        print(f"  copy ars-runtime -> {dst}")
        if not dry:
            shutil.copytree(bundled, dst, ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
        return
    repo = HERE.parent
    if not (repo / "MODE_REGISTRY.md").is_file():
        sys.exit("No ars-runtime/ folder here and no ARS repository above this folder.")
    print(f"  build ars-runtime from {repo} -> {dst}")
    if not dry:
        shutil.copytree(repo, dst, ignore=_runtime_ignore(repo))
        overlay = HERE / "runtime-overlay"
        if overlay.is_dir():
            shutil.copytree(overlay, dst, dirs_exist_ok=True)


def copy_tree(src, dst, force, dry, ignore=None):
    if dst.exists():
        if not force:
            sys.exit(f"{dst} already exists. Re-run with --force to replace it.")
        if not dry:
            shutil.rmtree(dst) if dst.is_dir() else dst.unlink()
    print(f"  copy {src.name} -> {dst}")
    if not dry:
        dst.parent.mkdir(parents=True, exist_ok=True)
        if src.is_dir():
            shutil.copytree(src, dst, ignore=ignore or shutil.ignore_patterns("__pycache__", "*.pyc"))
        else:
            shutil.copy2(src, dst)


def install(args):
    base = base_dir(args.scope, args.workspace)
    installed = []
    if args.layout == "plugin":
        target = base / "plugins" / NAME
        copy_tree(HERE, target, args.force, args.dry_run,
                  ignore=shutil.ignore_patterns("ars-runtime", "runtime-overlay", "__pycache__", "*.pyc"))
        installed.append(target)
        ars_root = target / "ars-runtime"
        stage_runtime(ars_root, args.dry_run)
        md_files = [] if args.dry_run else [p for d in ("skills", "agents", "rules") for p in (target / d).rglob("*.md")]
        manifest_dir = target
    else:
        ars_root = base / "ars-runtime"
        if ars_root.exists():
            if not args.force:
                sys.exit(f"{ars_root} already exists. Re-run with --force to replace it.")
            if not args.dry_run:
                shutil.rmtree(ars_root)
        stage_runtime(ars_root, args.dry_run)
        installed.append(ars_root)
        md_files = []
        for kind in ("skills", "agents", "rules"):
            for item in sorted((HERE / kind).iterdir()):
                dst = base / kind / item.name
                copy_tree(item, dst, args.force, args.dry_run)
                installed.append(dst)
                if not args.dry_run:
                    md_files += list(dst.rglob("*.md")) if dst.is_dir() else [dst]
        manifest_dir = ars_root
    if args.dry_run:
        print("Dry run: nothing written.")
        return
    fill_placeholder(md_files, ars_root)
    (manifest_dir / MANIFEST).write_text(json.dumps(
        {"layout": args.layout, "ars_root": ars_root.as_posix(),
         "installed": [p.as_posix() for p in installed]}, indent=2), encoding="utf-8")
    print(f"\nInstalled. ARS_ROOT = {ars_root}")
    print("Restart Antigravity or start a new conversation (CLI: /skills reload) to load the skills.")
    print("Optional: python3 -m pip install -r", (ars_root / "requirements-dev.txt").as_posix(),
          "(only if you want ARS's Python gates; see README).")


def bundle(args):
    """Build a self-contained plugin folder (with ars-runtime) for `agy plugin install <folder>`
    or for copying into a plugins folder by hand. Placeholders stay; skills then use the
    relative ARS_ROOT rule (<skill folder>/../../ars-runtime)."""
    out = Path(args.bundle).expanduser().resolve() / NAME
    copy_tree(HERE, out, args.force, args.dry_run,
              ignore=shutil.ignore_patterns("ars-runtime", "runtime-overlay", "__pycache__", "*.pyc", MANIFEST))
    stage_runtime(out / "ars-runtime", args.dry_run)
    if not args.dry_run:
        print(f"\nBundle ready: {out}")
        print(f"Install it natively:  agy plugin install \"{out}\"")
        print("or copy that folder into ~/.gemini/config/plugins/ (or <project>/.agents/plugins/).")


def uninstall(args):
    base = base_dir(args.scope, args.workspace)
    for m in (base / "plugins" / NAME / MANIFEST, base / "ars-runtime" / MANIFEST):
        if m.is_file():
            data = json.loads(m.read_text(encoding="utf-8"))
            for p in map(Path, data["installed"]):
                if p.exists():
                    print(f"  remove {p}")
                    if not args.dry_run:
                        shutil.rmtree(p) if p.is_dir() else p.unlink()
            return
    sys.exit("No installation manifest found for that scope.")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--scope", choices=["global", "workspace"], default="global")
    ap.add_argument("--workspace", help="project folder, required with --scope workspace")
    ap.add_argument("--layout", choices=["plugin", "loose"], default="plugin")
    ap.add_argument("--force", action="store_true", help="replace an existing installation")
    ap.add_argument("--dry-run", action="store_true", help="show what would happen")
    ap.add_argument("--uninstall", action="store_true", help="remove a previous installation")
    ap.add_argument("--bundle", metavar="DIR",
                    help="only build a self-contained plugin folder in DIR (for `agy plugin install`); installs nothing")
    args = ap.parse_args()
    if args.bundle:
        bundle(args)
    else:
        (uninstall if args.uninstall else install)(args)


if __name__ == "__main__":
    main()
