# abap-agent-skills

**MCP servers such as ARC-1 give your AI coding agent hands and eyes. This library gives it a brain.**

Two rule-set packages for modern ABAP development — SAP BTP ABAP Environment and S/4HANA on-prem in the ABAP Cloud development model. They work with **any AI coding agent**: install them as Claude Code plugins, or render them for GitHub Copilot, Cursor, and any tool that reads `AGENTS.md` with one script (see [Install](#install)). The two packages are independent — use either or both.

---

## What this is

A collection of **always-on rules, prompt templates, and slash commands** that turn raw AI-agent output into production-quality modern ABAP, RAP, and ABAP CDS.

This is **not** an MCP server. There is no system connector code here. All system access — reading objects, writing source, running ATC, executing ABAP Unit — flows through MCP servers you connect yourself.

| Component                                  | Role                                                                         |
|--------------------------------------------|------------------------------------------------------------------------------|
| [ARC-1](https://github.com/arc-mcp/arc-1) (community MCP) | **Hands and eyes** — read source, search, dependency/where-used, API release state, ATC, ABAP Unit; create/write/activate, RAP generation and transports when its write scope is enabled |
| `SAPSE.adt-vscode` (official SAP MCP, optional supplement) | **Second pair of hands** — the write path when ARC-1 is read-only, its own RAP generators, multi-system via `destination` |
| `abap-agent-skills` (this repo)            | **Brain** — what to write, what to avoid, how to structure RAP, how to review |

The skills route **per capability**: ARC-1 first for everything it offers (read, search, diagnostics, ATC, and writes when its write scope is on), the official ADT server as an optional supplement, pasted source when neither is connected. See "Tool routing" below.

---

## The two plugins

### `clean-abap`
Universal Clean ABAP rules plus two skills (the rules in `RULES.md` are read by each skill on invocation, not loaded at session start):

- **`/clean-abap:review`** — review existing ABAP against the rule set, structured report grouped by severity
- **`/clean-abap:refactor`** — refactor to Clean ABAP style in deterministic passes, behavior-preserving, asks before writing back

### `abap-cloud-rap`
ABAP Cloud / RAP rules plus seven skills (rules read on invocation, as above):

- **`/abap-cloud-rap:rap-bo-design`** — design a complete RAP business object end-to-end; drives the SAP ADT MCP `x-ui-service` / `ui-service` / `webapi-service` generators
- **`/abap-cloud-rap:rap-bo-tests`** — generate a paste-ready ABAP Unit test class (with CDS test doubles) from a BDEF, one positive and one negative test per validation
- **`/abap-cloud-rap:cds-view-design`** — design or review CDS view entities: layering, associations and cardinality, access control (DCL), currency and unit references
- **`/abap-cloud-rap:atc-remediation`** — walk ATC violations methodically, grouped by category, refuses pseudo-comment suppressions by default
- **`/abap-cloud-rap:clean-core-check`** — audit objects for clean core compliance (released APIs, no SAP table reads, no classic constructs, no SAP-standard modifications)
- **`/abap-cloud-rap:ticket-check`** — score a ticket before coding (target system, named objects and released APIs, data model, rules, authorizations, package, testable acceptance criteria), ask about the gaps one question at a time, and hand over to the right skill; works without an SAP system
- **`/abap-cloud-rap:bugfix`** — from a short dump, error message or wrong result to a user-confirmed cause, a failing ABAP Unit test and the smallest fix; reads dumps through ARC-1 and keeps business data out of the AI context

Each plugin is **independent** — install either or both. They do not load each other's rules at runtime; the layering is conceptual, not enforced by Claude Code. If you want Clean ABAP rules applied to a Cloud/RAP skill invocation, install both plugins and reference the Clean ABAP plugin's behaviour explicitly.

---

## Supported systems

- **SAP BTP ABAP Environment** (Steampunk)
- **SAP S/4HANA on-prem**, when developed in the **ABAP Cloud development model**

Where the two diverge — released-API surface, allowed `@AbapCatalog` annotations, ATC variants — the skills call it out explicitly and ask which system you are targeting if unclear.

### Not supported

- SAP ECC
- Classic non-Cloud development model on S/4HANA (any release)
- Classic dynpro, logical databases, SAP Query, classic batch input
- BAPI-style transactional code where RAP is the modern alternative

PRs adding content for unsupported scopes will be closed — see `CONTRIBUTING.md`.

---

## Prerequisites

1. An **AI coding agent** with MCP support — [Claude Code](https://docs.claude.com/en/docs/claude-code), GitHub Copilot in VS Code, Cursor, Codex CLI, …
2. [**ARC-1**](https://github.com/arc-mcp/arc-1), connected to your ABAP system. It is the primary server: read, search, diagnostics and — when its write scope is enabled — create/write/activate. Without any MCP server, the skills still work on source you paste in.
3. A target system: BTP ABAP Environment or S/4HANA on-prem in Cloud development model
4. *Optional* — the **official SAP ABAP MCP Server** from the [`SAPSE.adt-vscode`](https://marketplace.visualstudio.com/items?itemName=SAPSE.adt-vscode) extension (enable with `adt.mcpServer.enabled: true`). Use it as the write path when ARC-1 is read-only, for its RAP generators, or to work against several systems. It cannot read existing objects or search the repository.

Install ARC-1 from its own README; see `docs/mcp-setup.md` for how the skills use it and for the official server's setup walkthrough.

---

## Install

Pick the route that matches your agent. The rule content is identical in all of them.

### Clients that support Agent Plugins / Agent Skills (VS Code + Copilot, Cursor, Codex, …)

Both plugins follow the open [Agent Plugins](https://agent-plugins.org/specification) layout (`plugin.json` + `skills/<name>/SKILL.md`, each skill in the [Agent Skills](https://agentskills.io/specification) format). In a client that installs plugins from a git repository, point it at this repo and pick `clean-abap`, `abap-cloud-rap`, or both; clients that only read skills can use the `skills/*` folders directly (each is self-contained). Check your client's documentation for the exact install command. Skills are picked up by their `description`; they are not always-on, so pair them with the rules files below if you want the rules applied to every ABAP edit.

### Any agent — generate files for your workspace

```bash
git clone https://github.com/matt1as/abap-agent-skills
python3 abap-agent-skills/scripts/build_portable.py --target all --out /path/to/your-abap-project
```

`--target` is `agents` (a small `AGENTS.md` plus `.abap-rules/` rule and procedure files), `copilot` (`.github/copilot-instructions.md`, path-scoped instructions, one prompt file per skill), `cursor` (`.cursor/rules/*.mdc`), or `all`. Stdlib Python only. It refuses to overwrite existing files unless you pass `--force`. Details: [docs/using-with-other-agents.md](docs/using-with-other-agents.md).

### Claude Code — plugin marketplace

Two commands. Both plugins, available in every Claude Code session.

```bash
# 1. Register this repo as a plugin source for Claude Code
claude plugin marketplace add https://github.com/matt1as/abap-agent-skills

# 2. Install both plugins (or just one — they work independently, but pair best together)
claude plugin install clean-abap
claude plugin install abap-cloud-rap
```

Verify:

```bash
claude plugin list
```

You should see both plugins listed. The eight skills auto-register and become invokable as `/clean-abap:review`, `/clean-abap:refactor`, `/abap-cloud-rap:rap-bo-design`, `/abap-cloud-rap:rap-bo-tests`, `/abap-cloud-rap:cds-view-design`, `/abap-cloud-rap:atc-remediation`, `/abap-cloud-rap:clean-core-check`, `/abap-cloud-rap:bugfix`, `/abap-cloud-rap:ticket-check`.

### Important — MCP tool timeout

The `rap-bo-design` skill drives the SAP ADT MCP's RAP generators, which routinely take 60–180 s for a multi-entity BO. Many MCP clients default to a ~30 s tool timeout, which is shorter; raise it to ~10 minutes in your client when generation is on the plan. In Claude Code:

```bash
MCP_TIMEOUT=600000 claude   # 10 minutes — plenty of headroom
```

---

## Workspace bootstrap for any AI coding agent — `AGENTS.md` template

The rule sets describe ABAP, not any specific agent; `build_portable.py` already fills in this template for you. If you prefer to wire things by hand, AI coding agents that read an `AGENTS.md` workspace bootstrap — GitHub Copilot in VS Code, Cursor, and others — can pick up the same guardrails.

[`templates/AGENTS.md`](templates/AGENTS.md) is a drop-in template for an ABAP project workspace. Copy it to the root of your ABAP project, fill in the placeholders (target system, package prefix, GitHub owner), and trim sections that don't apply.

It covers:

- The same modern-ABAP, released-API, Cloud-development-model guardrails as the plugins
- VS Code virtual-workspace quirks, scoped so they don't fire in Eclipse or out-of-process MCP clients
- Pointers back into the installed plugins' rule files and slash commands
- The `MCP_TIMEOUT` caveat for RAP generators

The template follows the convention SAP recommends in its [ADT-for-VS-Code FAQ](https://community.sap.com/t5/technology-blog-posts-by-sap/abap-development-tools-for-visual-studio-code-your-questions-answered/ba-p/14269432) and extends it with the project's full rule set.

---

## Updating

```bash
claude plugin marketplace update abap-agent-skills
claude plugin update clean-abap
claude plugin update abap-cloud-rap
```

---

## Uninstall

```bash
claude plugin uninstall clean-abap
claude plugin uninstall abap-cloud-rap
claude plugin marketplace remove abap-agent-skills
```

---

## Repo layout

```
abap-agent-skills/
├── .claude-plugin/marketplace.json    # Claude Code marketplace listing both plugins
├── clean-abap/                        # Plugin 1 (Agent Plugins + Claude Code manifests)
│   ├── plugin.json                    # agent-plugins.org manifest
│   ├── .claude-plugin/plugin.json     # Claude Code manifest
│   ├── RULES.md                       # universal Clean ABAP rule set (single source)
│   └── skills/{review,refactor}/      # SKILL.md + generated references/RULES.md
├── abap-cloud-rap/                    # Plugin 2
│   ├── plugin.json
│   ├── .claude-plugin/plugin.json
│   ├── RULES.md                       # RAP / ABAP Cloud overlay rule set (single source)
│   └── skills/{rap-bo-design,rap-bo-tests,cds-view-design,atc-remediation,clean-core-check,bugfix,ticket-check}/
├── scripts/
│   ├── sync_skills.py                 # copy RULES.md into skills, validate against the specs
│   └── build_portable.py              # render rules + skills for Copilot, Cursor, AGENTS.md readers
├── templates/AGENTS.md                # workspace bootstrap for any AI coding agent
├── docs/
├── AGENTS.md                          # instructions for working on this repo (CLAUDE.md imports it)
├── CLAUDE.md
├── CONTRIBUTING.md
├── LICENSE
└── README.md
```

---

## Tool routing — ARC-1 first, official ADT MCP as a supplement

The skills are built around the [ARC-1](https://github.com/arc-mcp/arc-1) MCP server, which covers the whole loop: read, search, dependency analysis, syntax check, ABAP Unit, ATC, quick fixes, lint — and, when its write scope is enabled, create/write/activate, RAP generation, service-binding publish, and transports. The official `SAPSE.adt-vscode` MCP is an optional supplement: it takes a `destination` (multi-system), has ATC, its own generators and quick-fix tools, but no way to *read* an existing object or *search* the repository.

The skills pick a tool **per capability**, ARC-1 first:

| Capability                              | Primary (ARC-1)                                             | Fallback                              |
|-----------------------------------------|-------------------------------------------------------------|---------------------------------------|
| Read source of an existing object       | `SAPRead`                                                   | paste from ADT                        |
| Search repository / list a package      | `SAPSearch`, `SAPRead type=DEVC`                            | ask the user                          |
| Dependencies, where-used, CDS impact    | `SAPContext`, `SAPNavigate`                                 | ask the user                          |
| Syntax-check existing / draft source    | `SAPDiagnose action="syntax"`                               | activate and read the error           |
| Run ATC, list variants                  | `SAPDiagnose action="atc"` / `"atc_variants"`               | `abap-adt` `abap_atc_run` + `abap_atc_get_result` |
| ATC quick fixes                         | `SAPDiagnose action="quickfix"` → `"apply_quickfix"`        | `abap-adt` deterministic quickfixes / AI fix |
| Run ABAP Unit                           | `SAPDiagnose action="unittest"`                             | `abap-adt` `abap_run_unit_tests`      |
| Generate a full RAP stack               | `SAPWrite action="generate"` (`dryRun=true` first)          | `abap-adt` `abap_generators-*`        |
| Create objects, write source, activate  | `SAPWrite` + `SAPActivate` (when write scope is on)         | `abap-adt` (`abap_creation-*`, `abap_activate_objects`) |
| Publish a service binding               | `SAPActivate action="publish_srvb"`                         | publish in ADT                        |
| Transports                              | `SAPTransport`                                              | `abap-adt` `abap_transport-*`         |
| API release contract (C0–C4)            | read `SAPRead type=API_STATE` / set `SAPManage action="set_api_state"` | ADT                |
| Local lint / pretty-print               | `SAPLint`                                                   | none                                  |

**This table is an observation, not a contract.** It reflects ARC-1's published tool reference and `SAPSE.adt-vscode` **1.1.1** (verified 2026-08). Both servers gain tools over time, so the skills key off *"is this tool and action present in the session"*, never off a version number. If the live tool list disagrees with this table, the live list wins.

Notes worth knowing before you rely on this:

- **ARC-1 is bound to one system** with no destination selector. If you work against several systems, only the official server can switch.
- **ARC-1 writes are opt-in and self-declaring.** They are gated behind server-side flags (`SAP_ALLOW_WRITES`, `SAP_ALLOWED_PACKAGES`, `SAP_ALLOW_TRANSPORT_WRITES`). The gating is observable: when write scope is off, the mutating actions are **absent from each tool's `action` enum**. The skills check that before promising a write.
- **A successful ARC-1 write means "lint passed", not "this compiles."** `SAPWrite` blocks on abaplint errors by default (`SAP_LINT_BEFORE_WRITE`, `FUNC` excluded), and can additionally run SAP's server-side syntax check (`SAP_CHECK_BEFORE_WRITE`) — advisory by design, because intermediate writes in a multi-object sequence legitimately fail to compile until their dependencies land. Activation is the real gate, so the skills read the object back after writing and confirm `SAPRead type=INACTIVE_OBJECTS` is clear after activating.
- **No server is strictly required.** With nothing connected, all the skills still work on pasted source. They will never fabricate source, findings, or object names.

---

## Contributing

Contributions are very welcome. The bar is **high quality, opinionated, enforced rules** with working ABAP/CDS/BDEF code examples and a clear rationale. See `CONTRIBUTING.md` for the full process and scope policy.

---

## License

Apache 2.0 — see `LICENSE`. The Clean ABAP rules in `clean-abap/RULES.md` are adapted from the [SAP Clean ABAP styleguide](https://github.com/SAP/styleguides) (© SAP SE, [CC BY 3.0](https://creativecommons.org/licenses/by/3.0/)) and changed; see the attribution in that file.

## Credits

The `bugfix` and `ticket-check` skills and the rule `no-business-data-in-the-ai-context` were inspired by the workflow skills in [marian-kamenistak/sap-ai-skills](https://github.com/marian-kamenistak/sap-ai-skills) (MIT), which cover the ABAP development cycle from ticket to transport for classic ABAP systems. The text here is written for ABAP Cloud and ARC-1 and does not copy theirs.

## Author

[Mattias Johansson](https://github.com/matt1as)
