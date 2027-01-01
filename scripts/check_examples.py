#!/usr/bin/env python3
"""Check the code examples and ARC-1 tool calls written in the library's Markdown files.

  python3 scripts/check_examples.py            # both checks
  python3 scripts/check_examples.py --tools    # only the ARC-1 tool-name check (stdlib only)
  python3 scripts/check_examples.py --abap     # only the ABAP parser check (needs node + npx)

1. ARC-1 tool names. Every `SAPxxx` tool, and every `action=...` / `type=...` written next to one,
   must exist in scripts/arc1-tools.json (a snapshot of the published `arc-1` npm package; regenerate
   with scripts/dump_arc1_tools.mjs when ARC-1 changes).
2. ABAP examples. Every ```abap block is parsed with abaplint (the parser behind open-abap).
   Fragments are wrapped in a dummy class method first. This finds syntax errors only: it does not
   know released APIs, and it does not run anything. Blocks holding CDS or BDEF source must be tagged
   ```cds / ```bdef, not ```abap. Put `<!-- abaplint:skip -->` on the line before a fence for a block
   that is a template with placeholders (`<name>`) and cannot parse.

Only the source files are checked (RULES.md, SKILL.md, docs, README); generated copies under
references/ are skipped because they repeat RULES.md.
"""
import argparse
import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKIP = "<!-- abaplint:skip -->"
FENCE = re.compile(r"^([ \t]*)```(\w*)[^\n]*\n(.*?)^\1```[ \t]*$", re.S | re.M)
CDS_START = re.compile(r"^\s*(@|define\s+(view|role|abstract|custom|table|type|behavior|service)|extend\s+view|annotate\s+|projection\s|managed\b|unmanaged\b|abstract\s+;|strict\b|implementation\s+in\s+class)", re.I)


def sources():
    for f in sorted(ROOT.rglob("*.md")):
        rel = f.relative_to(ROOT)
        if "references" in rel.parts or "node_modules" in rel.parts or ".git" in rel.parts:
            continue
        yield f, f.read_text(encoding="utf-8")


def line_of(text, pos):
    return text.count("\n", 0, pos) + 1


def check_tools():
    snap = json.loads((ROOT / "scripts" / "arc1-tools.json").read_text(encoding="utf-8"))
    tools = snap["tools"]
    problems, seen = [], 0
    for f, text in sources():
        # prose and code alike; ignore fenced ABAP/CDS bodies, they never call MCP tools
        for m in re.finditer(r"\bSAP[A-Z][A-Za-z]+\b", text):
            name = m.group(0)
            if name not in tools:
                # only names that look like ARC-1 tools: followed by an action/type argument or in backticks
                ctx = text[m.end():m.end() + 40]
                if re.match(r"\s*(action|type)\s*=", ctx) or text[m.start() - 1:m.start()] == "`" and text[m.end():m.end() + 1] == "`":
                    problems.append(f"{f.relative_to(ROOT)}:{line_of(text, m.start())}: unknown ARC-1 tool `{name}`")
                continue
            seen += 1
            # arguments written directly after the tool name, within the same line
            rest = text[m.end():text.find("\n", m.end())]
            rest = re.split(r"\bSAP[A-Z][A-Za-z]+\b|[;)]|—| then ", rest)[0]
            for kind, plural in (("action", "actions"), ("type", "types")):
                for am in re.finditer(rf"\b{kind}\s*=\s*\"?([A-Za-z0-9_/]+)\"?", rest):
                    val = am.group(1)
                    if val in ("|",):
                        continue
                    allowed = tools[name][plural]
                    if allowed and val not in allowed:
                        problems.append(f"{f.relative_to(ROOT)}:{line_of(text, m.start())}: `{name}` has no {kind} `{val}` in ARC-1 {snap['arc1_version']}")
    print(f"tool names: {seen} references checked against ARC-1 {snap['arc1_version']}")
    return problems


def first_word(body):
    first = re.sub(r"^(\s*(\"[^\n]*|\*[^\n]*)\n)*", "", body.lstrip()).lstrip()
    return first.split()[0].lower() if first.split() else ""


def wrap(body):
    """Make a fragment parseable: declarations go into a class, statements into a method body."""
    word = first_word(body)
    if word in ("class", "interface"):
        return body
    if re.search(r"^FORM\s", body, re.M | re.I):
        return body  # classic program-level code (Avoid examples); wrapped in REPORT by the caller
    decl, stmts = "", body
    if word in ("methods", "class-methods"):
        # declarations first, then (after a blank line) statements that use them
        head, _, tail = body.partition("\n\n")
        if first_word(tail) not in ("methods", "class-methods", ""):
            decl, stmts = head, tail
        else:
            decl, stmts = body, ""
    if word == "method":
        return f"CLASS lcl DEFINITION.\n  PUBLIC SECTION.\n    METHODS run.\nENDCLASS.\nCLASS lcl IMPLEMENTATION.\n{body}\nENDCLASS.\n"
    method = f"  METHOD run.\n{stmts}\n  ENDMETHOD.\n" if stmts.strip() else "  METHOD run.\n  ENDMETHOD.\n"
    return (f"CLASS lcl DEFINITION.\n  PUBLIC SECTION.\n    METHODS run.\n{decl}\nENDCLASS.\n"
            f"CLASS lcl IMPLEMENTATION.\n{method}ENDCLASS.\n") if decl or stmts.strip() else ""


def check_abap():
    if not shutil.which("npx"):
        return ["npx not found: install Node.js to run the ABAP parser check"]
    problems, index = [], {}
    tmp = Path(tempfile.mkdtemp(prefix="abap-examples-"))
    (tmp / "src").mkdir()
    n = 0
    for f, text in sources():
        for m in FENCE.finditer(text):
            lang, body = m.group(2).lower(), m.group(3)
            line = line_of(text, m.start())
            if lang != "abap":
                continue
            if text[:m.start()].rstrip().endswith(SKIP):
                continue
            if CDS_START.match(re.sub(r"^(\s*(--[^\n]*|//[^\n]*|\"[^\n]*|\*[^\n]*)\n)*", "", body)):
                problems.append(f"{f.relative_to(ROOT)}:{line}: block is CDS/BDEF source but tagged ```abap; tag it ```cds or ```bdef")
                continue
            n += 1
            name = f"zblock{n:03d}"
            index[name] = (f.relative_to(ROOT), line)
            code = wrap(body)
            if not re.match(r"\s*(\"[^\n]*\n\s*)*(class|interface)\s", body, re.I):
                code = f"REPORT {name}.\n" + code
            (tmp / "src" / f"{name}.prog.abap").write_text(code, encoding="utf-8")
    (tmp / "abaplint.json").write_text(json.dumps({
        "global": {"files": "/src/**/*.abap"},
        "syntax": {"version": "v758"},  # "Avoid" examples show classic statements that Cloud would reject
        "rules": {"parser_error": True},
    }), encoding="utf-8")
    print(f"abap blocks: {n} parsed with abaplint")
    r = subprocess.run(["npx", "--yes", "@abaplint/cli@2", "-f", "json"], cwd=tmp, capture_output=True, text=True)
    try:
        issues = json.loads(r.stdout)
    except json.JSONDecodeError:
        return problems + [f"abaplint did not return JSON:\n{r.stdout[-400:]}\n{r.stderr[-400:]}"]
    for i in issues:
        name = Path(i["file"]).name.split(".")[0]
        src, line = index.get(name, (name, 0))
        problems.append(f"{src}:{line}: ABAP example does not parse (abaplint {i['key']}, wrapped line {i['start']['row']}): {i['description']}")
    return problems


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--tools", action="store_true")
    ap.add_argument("--abap", action="store_true")
    a = ap.parse_args()
    both = not (a.tools or a.abap)
    problems = []
    if a.tools or both:
        problems += check_tools()
    if a.abap or both:
        problems += check_abap()
    # check_* return problem lists; print() lines above are progress
    problems = [p for p in problems if isinstance(p, str)]
    for p in problems:
        print("ERROR", p)
    print("OK" if not problems else f"{len(problems)} problem(s)")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
