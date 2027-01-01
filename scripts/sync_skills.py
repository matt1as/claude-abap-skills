#!/usr/bin/env python3
"""Keep per-skill rule copies in sync and validate skills/plugins against the open specs.

Each plugin has ONE source of truth for its rules: <plugin>/RULES.md.
The Agent Skills spec wants a skill's files under the skill folder (referenced
relatively, one level deep), so every skill gets a generated copy at
<plugin>/skills/<skill>/references/RULES.md.

  python3 scripts/sync_skills.py          # regenerate the copies
  python3 scripts/sync_skills.py --check  # verify copies + validate; exit 1 on problems (use in CI)

Validation follows https://agentskills.io/specification (skills) and
https://agent-plugins.org/specification (plugin.json). Stdlib only.
"""
import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PLUGINS = ["clean-abap", "abap-cloud-rap"]
BANNER = "<!-- GENERATED from {src} by scripts/sync_skills.py. Do not edit; edit the source and re-run the script. -->\n\n"
NAME = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
SCHEMAS = {f"https://agent-plugins.org/schemas/{v}/plugin.schema.json" for v in ("1.0.0", "1.1.0")}
PLUGIN_NAME = re.compile(r"^[a-z0-9]([a-z0-9.-]*[a-z0-9])?$")


def frontmatter(text):
    m = re.match(r"\A---\n(.*?)\n---\n", text, re.S)
    if not m:
        return None
    meta = {}
    for line in m.group(1).splitlines():
        if ":" in line and not line.startswith(" "):
            k, v = line.split(":", 1)
            v = v.strip()
            if len(v) >= 2 and v[0] == v[-1] and v[0] in "\"'":
                v = v[1:-1]  # quoted scalar: validate the decoded value
            meta[k.strip()] = v
    return meta


def expected_copy(plugin):
    return BANNER.format(src=f"{plugin}/RULES.md") + (ROOT / plugin / "RULES.md").read_text(encoding="utf-8")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--check", action="store_true")
    check = ap.parse_args().check
    problems = []

    for p in PLUGINS:
        pdir = ROOT / p
        # plugin manifests
        for rel in ("plugin.json", ".claude-plugin/plugin.json"):
            f = pdir / rel
            if not f.exists():
                problems.append(f"{p}/{rel} missing")
                continue
            d = json.loads(f.read_text(encoding="utf-8"))
            if d.get("name") != p or not PLUGIN_NAME.match(d.get("name", "")) or len(d["name"]) > 64:
                problems.append(f"{p}/{rel}: bad or mismatched name")
            if rel == "plugin.json" and d.get("$schema") not in SCHEMAS:
                problems.append(f"{p}/{rel}: $schema must be one of {sorted(SCHEMAS)}")
        # skills
        for sdir in sorted((pdir / "skills").iterdir()):
            skill = sdir / "SKILL.md"
            if not skill.is_file():
                continue
            text = skill.read_text(encoding="utf-8")
            meta = frontmatter(text)
            rel = skill.relative_to(ROOT)
            if meta is None:
                problems.append(f"{rel}: missing frontmatter")
                continue
            if meta.get("name") != sdir.name or not NAME.match(sdir.name) or len(sdir.name) > 64:
                problems.append(f"{rel}: name must equal directory name, lowercase-hyphen, <=64 chars")
            d = meta.get("description", "")
            if d[:1] in (">", "|"):
                problems.append(f"{rel}: block/folded YAML scalars are not supported by this validator; use a single-line description")
            if not 1 <= len(d) <= 1024:
                problems.append(f"{rel}: description must be 1-1024 chars (is {len(d)})")
            if len(text.splitlines()) > 500:
                problems.append(f"{rel}: over 500 lines; move detail into references/")
            for ref in re.findall(r"`(references/[\w./-]+)`", text):
                if not (sdir / ref).exists() and ref != "references/RULES.md":
                    problems.append(f"{rel}: references missing file {ref}")
            # generated rule copy
            dest = sdir / "references" / "RULES.md"
            want = expected_copy(p)
            if check:
                if not dest.exists() or dest.read_text(encoding="utf-8") != want:
                    problems.append(f"{dest.relative_to(ROOT)}: out of date, run scripts/sync_skills.py")
            else:
                dest.parent.mkdir(parents=True, exist_ok=True)
                dest.write_text(want, encoding="utf-8")
                print("wrote", dest.relative_to(ROOT))

    if problems:
        print("\n".join(problems), file=sys.stderr)
        sys.exit(1)
    if check:
        print("ok")


if __name__ == "__main__":
    main()
