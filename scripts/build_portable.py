#!/usr/bin/env python3
"""Emit agent-specific instruction files from this repo's rule sets and skills.

The rule files (<plugin>/CLAUDE.md) and skills (<plugin>/<skill>/SKILL.md) are the
single source of truth. This script renders them for tools that do not use the
Claude Code plugin format. Stdlib only. Output goes to --out (default: dist/).

  python3 scripts/build_portable.py --target all
  python3 scripts/build_portable.py --target copilot --out ~/my-abap-project

Targets:
  agents   AGENTS.md            (Codex CLI, Aider, Zed, Windsurf, and any AGENTS.md reader)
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
        rules[p] = (ROOT / p / "CLAUDE.md").read_text()
        for f in sorted((ROOT / p).glob("*/SKILL.md")):
            meta, body = split_frontmatter(f.read_text())
            skills.append({"plugin": p, "name": f.parent.name, "meta": meta, "body": body})
    return rules, skills


def retarget(text, rule_path):
    """Point skill references at the rule file as it exists in the target layout."""
    return re.sub(r"(?:\.\./)?CLAUDE\.md", rule_path, text)


def base_template(section):
    t = TEMPLATE.read_text()
    return re.sub(r"## Code-quality rule sets.*?\n---\n", lambda _: section + "\n\n---\n", t, flags=re.S)


def write(out, rel, content):
    path = out / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content.rstrip() + "\n")
    print("wrote", path)


def build_agents(out, rules, skills):
    parts = [base_template(
        "## Code-quality rule sets\n\nThe full rule sets and task procedures are included below. "
        "Apply the rules as defaults for any ABAP you generate or edit; follow a procedure when the user asks for that task."
    )]
    for p in PLUGINS:
        parts.append(f"\n# Rule set: {p}\n\n" + rules[p])
    for s in skills:
        body = retarget(s["body"], f"the \"Rule set: {s['plugin']}\" section above")
        parts.append(f"\n# Procedure: {s['plugin']} / {s['name']}\n\n_{retarget(s['meta'].get('description', ''), 'the rule set above')}_\n\n" + body)
    write(out, "AGENTS.md", "\n".join(parts))


def build_copilot(out, rules, skills):
    write(out, ".github/copilot-instructions.md", base_template(
        "## Code-quality rule sets\n\nPath-scoped rule sets live in `.github/instructions/`; task procedures are prompt files in `.github/prompts/`."))
    for p in PLUGINS:
        write(out, f".github/instructions/{p}.instructions.md", f'---\napplyTo: "{GLOBS}"\n---\n\n' + rules[p])
    for s in skills:
        rp = f".github/instructions/{s['plugin']}.instructions.md"
        desc = retarget(s["meta"].get("description", ""), rp).replace('"', "'")
        write(out, f".github/prompts/{s['name']}.prompt.md",
              f'---\ndescription: "{desc}"\n---\n\n' + retarget(s["body"], rp))


def build_cursor(out, rules, skills):
    for p in PLUGINS:
        write(out, f".cursor/rules/{p}.mdc",
              f'---\ndescription: {p} rule set for modern ABAP\nglobs: "{GLOBS}"\nalwaysApply: true\n---\n\n' + rules[p])
    for s in skills:
        rp = f".cursor/rules/{s['plugin']}.mdc"
        desc = retarget(s["meta"].get("description", ""), rp)
        write(out, f".cursor/rules/{s['name']}.mdc",
              f"---\ndescription: {desc}\nalwaysApply: false\n---\n\n" + retarget(s["body"], rp))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--target", choices=["agents", "copilot", "cursor", "all"], default="all")
    ap.add_argument("--out", default=str(ROOT / "dist"))
    a = ap.parse_args()
    out = Path(a.out).expanduser()
    rules, skills = load()
    for name, fn in [("agents", build_agents), ("copilot", build_copilot), ("cursor", build_cursor)]:
        if a.target in (name, "all"):
            fn(out, rules, skills)


if __name__ == "__main__":
    main()
