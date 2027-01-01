#!/usr/bin/env python3
"""Emit agent-specific instruction files from this repo's rule sets and skills.

The rule files (<plugin>/RULES.md) and skills (<plugin>/skills/<skill>/SKILL.md) are the
single source of truth. This script renders them for tools that do not use the
Claude Code plugin format. Stdlib only. Output goes to --out (default: dist/). Existing files are never overwritten unless --force.

  python3 scripts/build_portable.py --target all
  python3 scripts/build_portable.py --target copilot --out ~/my-abap-project

Targets:
  agents   AGENTS.md + .abap-rules/   (Codex CLI, Aider, Zed, ...; AGENTS.md stays small, Codex reads ~32 KiB)
  copilot  .github/copilot-instructions.md, .github/instructions/*, .github/prompts/*
  cursor   .cursor/rules/*.mdc  (rules always on; skills as agent-requestable rules)
"""
import argparse
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PLUGINS = ["clean-abap", "abap-cloud-rap"]
GLOBS = "**/*.abap,**/*.acds,**/*.bdef,**/*.cds"
TEMPLATE = ROOT / "templates" / "AGENTS.md"
FM = re.compile(r"\A---\n(.*?)\n---\n", re.S)


def split_frontmatter(text):
    m = FM.match(text)
    if not m:
        return {}, text
    meta = {}
    for line in m.group(1).splitlines():
        if ":" in line:
            k, v = line.split(":", 1)
            meta[k.strip()] = v.strip()
    return meta, text[m.end():]


def load():
    rules, skills = {}, []
    for p in PLUGINS:
        rules[p] = (ROOT / p / "RULES.md").read_text(encoding="utf-8")
        for f in sorted((ROOT / p / "skills").glob("*/SKILL.md")):
            meta, body = split_frontmatter(f.read_text(encoding="utf-8"))
            skills.append({"plugin": p, "name": f.parent.name, "meta": meta, "body": body})
    return rules, skills


def pname(skill):
    """Flat, collision-free name used for prompt files / rule files / commands."""
    return {"review": "abap-review", "refactor": "abap-refactor"}.get(skill, skill)


def retarget(text, rule_path, target):
    """Point a skill's text at the generated layout: rule-file path and command names."""
    text = text.replace(" (relative to this skill's directory)", "")
    if target != "claude":
        # Claude-Code-specific timeout advice -> client-neutral, keeping MCP_TIMEOUT as an example
        text = text.replace("Claude Code's default MCP tool timeout (~30 s)", "Many MCP clients' default tool timeout (~30 s)")
        text = text.replace("ask the user to launch Claude Code with `MCP_TIMEOUT=600000` (10 min)",
                            "ask the user to raise their MCP client's tool timeout to ~10 min (Claude Code: launch with `MCP_TIMEOUT=600000`)")
        text = text.replace("**Set `MCP_TIMEOUT=600000` (10 min) before launching Claude Code**",
                            "**Raise the MCP client's tool timeout to ~10 min** (Claude Code: `MCP_TIMEOUT=600000`)")
    text = re.sub(r"references/RULES\.md", rule_path, text)

    def cmd(m):
        name = pname(m.group(2))
        return f"/{name}" if target == "copilot" else f"the `{name}` procedure"
    return re.sub(r"`?/(clean-abap|abap-cloud-rap):([a-z-]+)`?", lambda m: "`" + cmd(m) + "`" if target == "copilot" else cmd(m), text)


def base_template(section):
    t = TEMPLATE.read_text(encoding="utf-8")
    return re.sub(r"## Code-quality rule sets.*?\n---\n", lambda _: section + "\n\n---\n", t, flags=re.S)


class Writer:
    """Collects files first so we can refuse to overwrite before touching disk."""

    def __init__(self, out):
        self.out, self.files = out, {}

    def add(self, rel, content):
        self.files[rel] = content.rstrip() + "\n"

    def flush(self, force):
        clash = [r for r in self.files if (self.out / r).exists()]
        if clash and not force:
            raise SystemExit("Refusing to overwrite existing files (use --force to replace them):\n  " + "\n  ".join(clash))
        for rel, content in self.files.items():
            path = self.out / rel
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(content, encoding="utf-8")
            print("wrote", path)


RULES_DIR = ".abap-rules"


def build_agents(w, rules, skills):
    """Small AGENTS.md (Codex reads only ~32 KiB) plus separate rule/procedure files it points to."""
    lines = ["## Code-quality rule sets", "",
             "Read the matching rule file **before** writing or reviewing ABAP, and apply it as the default. "
             "Follow a procedure when the user asks for that task.", "", "Rule sets:"]
    for p in PLUGINS:
        lines.append(f"- `{RULES_DIR}/{p}.md`")
        w.add(f"{RULES_DIR}/{p}.md", rules[p])
    lines += ["", "Procedures:"]
    for s in skills:
        desc = retarget(s["meta"].get("description", ""), f"{RULES_DIR}/{s['plugin']}.md", "agents")
        lines.append(f"- `{RULES_DIR}/procedures/{pname(s['name'])}.md` \u2014 {desc}")
        w.add(f"{RULES_DIR}/procedures/{pname(s['name'])}.md",
              retarget(s["body"], f"{RULES_DIR}/{s['plugin']}.md", "agents"))
    w.add("AGENTS.md", base_template("\n".join(lines)))


def build_copilot(w, rules, skills):
    w.add(".github/copilot-instructions.md", base_template(
        "## Code-quality rule sets\n\nPath-scoped rule sets live in `.github/instructions/`; task procedures are prompt files in `.github/prompts/`."))
    for p in PLUGINS:
        w.add(f".github/instructions/{p}.instructions.md", f'---\napplyTo: "{GLOBS}"\n---\n\n' + rules[p])
    for s in skills:
        rp = f".github/instructions/{s['plugin']}.instructions.md"
        desc = retarget(s["meta"].get("description", ""), rp, "copilot").replace('"', "'")
        w.add(f".github/prompts/{pname(s['name'])}.prompt.md",
              f'---\ndescription: "{desc}"\n---\n\n' + retarget(s["body"], rp, "copilot"))


def build_cursor(w, rules, skills):
    for p in PLUGINS:
        w.add(f".cursor/rules/{p}.mdc",
              f'---\ndescription: {p} rule set for modern ABAP\nglobs: "{GLOBS}"\nalwaysApply: true\n---\n\n' + rules[p])
    for s in skills:
        rp = f".cursor/rules/{s['plugin']}.mdc"
        desc = retarget(s["meta"].get("description", ""), rp, "cursor")
        w.add(f".cursor/rules/{pname(s['name'])}.mdc",
              f"---\ndescription: {desc}\nalwaysApply: false\n---\n\n" + retarget(s["body"], rp, "cursor"))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--target", choices=["agents", "copilot", "cursor", "all"], default="all")
    ap.add_argument("--out", default=str(ROOT / "dist"))
    ap.add_argument("--force", action="store_true", help="overwrite files that already exist in --out")
    a = ap.parse_args()
    out = Path(a.out).expanduser()
    rules, skills = load()
    w = Writer(out)
    for name, fn in [("agents", build_agents), ("copilot", build_copilot), ("cursor", build_cursor)]:
        if a.target in (name, "all"):
            fn(w, rules, skills)
    w.flush(a.force)


if __name__ == "__main__":
    main()
