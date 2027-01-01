# abap-agent-skills

This repository contains **two independent rule-set packages (each shipped as a Claude Code plugin, and renderable for any other AI coding agent)** for modern ABAP development. It does not contain any MCP server code — it contains the rules, prompt templates, and slash commands that turn raw model output into **production-quality modern ABAP**.

> The official SAP ABAP MCP Server (`SAPSE.adt-vscode`) gives your AI coding agent **hands and eyes** into the system.
> This library gives it the **brain**: how to write good code, not just what to access.

This file describes the library for anyone working **on** it. End users install the plugins in their AI coding agent (Claude Code, VS Code/Copilot, Cursor, Codex, …) or render rule files with `scripts/build_portable.py` — see `README.md`.

---

## Target systems

This library targets **modern ABAP only**:

- **SAP BTP ABAP Environment** (Steampunk)
- **SAP S/4HANA on-prem**, when developed in the **ABAP Cloud development model**

Everything in this library assumes those two scopes. The guidance is opinionated and intentionally narrow.

---

## Out of scope — never suggest

When working with this library, **never** generate code, refactorings, or recommendations that depend on any of the following:

- SAP ECC
- Classic non-Cloud ABAP development model (any release)
- Classic dynpro (SE51), screen exits, GUI status programming
- Logical databases, SAP Query, classic batch input
- Unreleased SAP APIs, function modules, classes, or CDS entities
- `SELECT` directly from SAP-owned application tables (e.g. `VBAK`, `MARA`)
- BAPI-style RFM modules where a released cloud API exists
- `FORM`/`PERFORM` routines, includes-only programs, classic exception groups
- `CALL FUNCTION ... DESTINATION` patterns over released communication scenarios

If existing legacy code is provided, your job is to **recognise the legacy pattern, name it, and propose a modern Cloud-compatible alternative** — not to maintain or extend the legacy pattern.

---

## Tooling — ARC-1 first, official SAP ADT MCP as a supplement

All system access goes through MCP servers. This library never implements its own connector.

| Server | Role | Notes |
|---|---|---|
| **`arc-1`** — community ([`arc-mcp/arc-1`](https://github.com/arc-mcp/arc-1)) | **Primary for everything**: reading, searching, dependency analysis, diagnostics (syntax, ABAP Unit, ATC, quick fixes), lint; also create/write/activate, RAP generation, service-binding publish, transports when the operator enables write scope | One system per instance, no destination selector. Write actions are gated behind `SAP_ALLOW_WRITES` and friends (`SAP_ALLOWED_PACKAGES`, `SAP_ALLOW_TRANSPORT_WRITES`) — **the gating is observable, not guessable: when writes are off, the mutating actions are absent from each tool's `action` enum.** |
| **`abap-adt`** — official, in `SAPSE.adt-vscode` | **Supplement**: the write path when ARC-1 is read-only, its own RAP generators (`x-ui-service` also creates the table), ATC/quick-fix tools, multi-system via `destination` | Tools take a `destination` parameter (`abap_list_destinations`). Has **no source-read and no repository-search tool**. |

**The rule for every skill: per capability, call the ARC-1 tool; fall back to the supplement only when the ARC-1 tool or action is missing from the session or returns a hard error** (tool not found, logged off, unauthorized). Never invent source, findings, names, or release states — if neither server can answer, ask the user to paste. Never call an `arc-1` action that is not in the enum you were given.

**A successful `arc-1` write means "lint passed", not "this compiles."** `SAPWrite` blocks on abaplint errors by default (`SAP_LINT_BEFORE_WRITE`; `FUNC` is excluded), and can also run SAP's server-side syntax check (`SAP_CHECK_BEFORE_WRITE`, off by default) — but that one is advisory by design, since intermediate writes in a multi-object sequence legitimately fail to compile until their dependencies land. **Activation is the real gate**: read the object back after writing, run `SAPActivate`, and confirm `SAPRead type=INACTIVE_OBJECTS` is clear.

**Capability claims here are dated, the routing rule is not.** The table reflects ARC-1's published tool reference and `SAPSE.adt-vscode` **1.1.1** (verified 2026-08). Skills decide by asking *"is this tool and action present in this session"*, never by version number, so a server that grows a capability is picked up automatically. When the live tool list and this document disagree, the live list wins and the document is stale.

The authoritative routing table lives in **each plugin's `RULES.md`**, because skills read their own plugin's rule file at runtime and cannot reach this one. Keep the two copies consistent when either changes:

- `clean-abap/RULES.md` → `## Tooling` (read/search/lint/unit-test slice)
- `abap-cloud-rap/RULES.md` → `## Tooling` (full table, incl. RAP generation, quick fixes, API release state)

Headline routes (all `arc-1` first): source reads → `SAPRead`; search → `SAPSearch` / `SAPRead type=DEVC`; ATC → `SAPDiagnose action="atc"` (fallback `abap-adt` `abap_atc_run` + `abap_atc_get_result`); ABAP Unit → `SAPDiagnose action="unittest"`; RAP generation → `SAPWrite action="generate"` (fallback `abap-adt` `abap_generators-*`); write/activate/publish → `SAPWrite` / `SAPActivate`; transports → `SAPTransport`; API release contract (C0–C4) → read `SAPRead type=API_STATE`, set `SAPManage action="set_api_state"`.

For setup instructions, see `docs/mcp-setup.md`.

---

## Repository layout

```
abap-agent-skills/                           # repo root
├── .claude-plugin/
│   └── marketplace.json                     # Claude Code marketplace listing both plugins
├── AGENTS.md                                # this file (CLAUDE.md imports it)
├── scripts/
│   ├── sync_skills.py                       # copies RULES.md into each skill's references/; validates against the specs
│   └── build_portable.py                    # renders rules/skills for Copilot, Cursor, AGENTS.md readers
├── templates/AGENTS.md                      # workspace bootstrap for ABAP projects
├── README.md  LICENSE  CONTRIBUTING.md
├── docs/
├── clean-abap/                              # Plugin 1 (Agent Plugins + Claude Code)
│   ├── plugin.json                          # Agent Plugins manifest (agent-plugins.org)
│   ├── .claude-plugin/plugin.json           # Claude Code manifest
│   ├── RULES.md                             # universal Clean ABAP rule set: the single source
│   └── skills/
│       ├── review/{SKILL.md, references/RULES.md}     # references/RULES.md is generated
│       └── refactor/{SKILL.md, references/RULES.md}
└── abap-cloud-rap/                          # Plugin 2
    ├── plugin.json
    ├── .claude-plugin/plugin.json
    ├── RULES.md                             # RAP / ABAP Cloud overlay rule set: the single source
    └── skills/
        ├── rap-bo-design/   rap-bo-tests/   cds-view-design/   atc-remediation/   clean-core-check/   bugfix/   ticket-check/
        └── (each: SKILL.md + generated references/RULES.md)
```

### How rules reach a skill at runtime

The layout follows two open standards: [Agent Skills](https://agentskills.io/specification) (`SKILL.md` with `name`/`description` frontmatter, supporting files under the skill folder) and [Agent Plugins](https://agent-plugins.org/specification) (`plugin.json` + `skills/`). Each plugin keeps its rules in one source file, `RULES.md`. Because a skill must be self-contained, `scripts/sync_skills.py` writes a generated copy to every skill's `references/RULES.md`, and each `SKILL.md` reads that file explicitly on invocation. **Edit `RULES.md`, never the copies; run `python3 scripts/sync_skills.py` before committing** (`--check` verifies the copies and validates frontmatter and manifests, and exits non-zero on problems).

The two plugins are **independent**: neither reads the other's rules, so each installs on its own. If a contributor wants a Cloud/RAP skill to also surface Clean ABAP findings, embed the relevant rule inline in `abap-cloud-rap/RULES.md`.

Always-on rules for tools that do not load skills (Copilot instructions, Cursor rules, AGENTS.md) are rendered from the same files by `scripts/build_portable.py`.

---

## Default behaviour

- **Always prefer released APIs.** Before suggesting any SAP object (CDS entity, class, interface, function module), assume it must have a C1 release contract. If unsure, ask the agent to verify the release state via the MCP before using it.
- **Always prefer modern ABAP constructs**: inline declarations, `VALUE #( )`, string templates, `COND`/`SWITCH`, table expressions, class-based exceptions, `NEW` over `CREATE OBJECT`.
- **Always prefer CDS-based data access** over `SELECT` from physical tables.
- **Always prefer RAP** for any new transactional behaviour. Do not propose hand-written `BAPI`-style update logic.

---

## When context is ambiguous — ask

Several rules in this library differ between **BTP ABAP Environment** and **S/4HANA on-prem in ABAP Cloud development model**. Examples:

- Some constructs are restricted on BTP but still allowed on S/4HANA on-prem in transitional cases (for example use of APIs released only for system-internal use); never assume the same release state on both
- The set of released APIs differs between systems
- Some ATC variants behave differently

**If the target system is not clear from context, ask the user before generating code.** Do not silently pick one. A single sentence — "Are you targeting BTP ABAP Environment or S/4HANA on-prem in the ABAP Cloud development model?" — is always the right move when in doubt.

---

## Operational note — MCP_TIMEOUT

The RAP generators (`x-ui-service`, `ui-service`) routinely take 60–180 s for a multi-entity BO. Many MCP clients (Claude Code included) default to a ~30 s tool timeout, which is shorter, producing false "operation timed out" while the server completes. **Raise your client's MCP tool timeout to ~10 min** when generation is on the plan (Claude Code: launch with `MCP_TIMEOUT=600000`).

---

## License

Apache 2.0 — see `LICENSE`.
