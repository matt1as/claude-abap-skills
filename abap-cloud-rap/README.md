# `abap-cloud-rap` plugin

ABAP Cloud / RAP rules and seven skills for AI coding agents (Agent Skills / Agent Plugins format; also installs as a Claude Code plugin). One of two plugins in the [abap-agent-skills](../README.md) repo (the other is [`clean-abap`](../clean-abap/README.md) — independent).

```bash
claude plugin install abap-cloud-rap@abap-agent-skills
```

Independent from the [`clean-abap`](../clean-abap/README.md) plugin — install both for full coverage, but neither loads the other at runtime.

---

## What this plugin gives you

- **19 ABAP Cloud / RAP rules** in [`RULES.md`](RULES.md), covering clean core (released APIs, no SAP-owned table reads, ABAP Cloud language scope, no SAP-standard modification), RAP behavior design (managed vs unmanaged, semantic key, draft handling, determinations/validations/side effects, action design, feature control), CDS design (interface → projection → consumption layering, required annotations, no business logic in projections, composition vs association, access control on every entry-point entity, association cardinality, currency and unit references), testing (ABAP Unit with CDS test doubles), and keeping personal and business data out of the AI context. Each rule has concrete CDS/BDEF/ABAP examples and the related ATC checks. Where BTP and S/4HANA on-prem differ, the rule calls it out.
- **Seven skills** invokable in any Claude Code session once installed:

| Skill | Invoke when |
|-------|-------------|
| **`/abap-cloud-rap:rap-bo-design`** | The user asks to design, scaffold, generate, or create a new RAP BO, OData service, or Fiori UI service. Prefers the official SAP ADT MCP's `x-ui-service` / `ui-service` / `webapi-service` generators (creates the persistent table, draft table, CDS layers, BDEFs, behavior pool, access control, service def/binding, metadata extension in one call); falls back to hand-crafted CDS/BDEF skeletons when no generator fits. |
| **`/abap-cloud-rap:rap-bo-tests`** | The user asks for unit tests, ABAP Unit, or test doubles for a RAP BO, behavior pool, or validation. Reads the BDEF and emits a paste-only local test class using `cl_cds_test_environment`, with a positive and negative test per validation. |
| **`/abap-cloud-rap:cds-view-design`** | The user asks to design, model, or review CDS view entities, layering, associations, or DCL access control, outside of a full RAP BO generation. Read-only review by default; reads through ARC-1 (`SAPRead` DDLS/DCLS/DDLX), writes only when asked. |
| **`/abap-cloud-rap:atc-remediation`** | The user asks to fix, remediate, address, or triage ATC findings on an object, package, or transport. Groups findings by category, proposes a concrete fix per finding, refuses pseudo-comment suppressions by default. |
| **`/abap-cloud-rap:clean-core-check`** | The user asks to audit clean core compliance, ABAP Cloud compatibility, released-API usage, or extension-point usage. Read-only. Distinguishes hard violations (never allowed in either system) from soft warnings (transitional in S/4HANA on-prem, hard in BTP). |
| **`/abap-cloud-rap:ticket-check`** | The user has a ticket or requirement and wants to know if it is ready to build. Scores it against what an ABAP Cloud change needs (target system, named objects and released APIs, data model and keys, rules, authorization, package, testable acceptance criteria), asks about the gaps one question at a time, and names the skill to run next. Needs no SAP system; ARC-1 only checks that named objects exist. |
| **`/abap-cloud-rap:bugfix`** | The user shares a short dump, error message, log entry or wrong result and wants it fixed. Finds the cause first (dumps read through ARC-1 `SAPDiagnose`), stops for the user to confirm it, reproduces it with a failing ABAP Unit test, then makes the smallest fix. Never reads table contents. |

## Scope — targets and out-of-scope

- **Supported:** SAP BTP ABAP Environment, SAP S/4HANA on-prem in the ABAP Cloud development model
- **Not supported:** SAP ECC, classic (non-Cloud) development model, classic dynpro / SUBMIT / FORM / unreleased FMs / direct SAP-table SELECTs

This plugin **enforces** clean core. It will not generate code that violates it. PRs adding content for unsupported scopes will be closed — see [`CONTRIBUTING.md`](../CONTRIBUTING.md).

## Token cost

Run `claude plugin details abap-cloud-rap` to see live numbers. As of v0.2.2:

| Layer | Cost |
|-------|------|
| Always-on (skill descriptions) | ~491 tok |
| `/abap-cloud-rap:rap-bo-design` on-invoke | ~3.5k tok |
| `/abap-cloud-rap:atc-remediation` on-invoke | ~1.5k tok |
| `/abap-cloud-rap:clean-core-check` on-invoke | ~1.6k tok |

The 19-rule RULES.md is **not** always-on — each skill reads it explicitly when invoked.

## MCP capability note

These skills route **per capability**, not per server. The full routing table lives in this plugin's `RULES.md` under `## Tooling`, and each SKILL.md repeats the slice it needs. The short version:

- **[ARC-1](https://github.com/arc-mcp/arc-1)** (primary) — object source reads, repository search, package listing, dependency/impact analysis, API release state (`SAPRead type=API_STATE`), syntax check, ABAP Unit, ATC and quick fixes (`SAPDiagnose`), and — where its write scope is enabled — object creation, activation, the RAP service generator (`SAPWrite action="generate"`), service-binding publish and transports. This is what `rap-bo-design` drives end-to-end, and what `clean-core-check` needs for live (rather than pasted) input.
- **Official `SAPSE.adt-vscode` MCP** (optional supplement) — `abap_creation-*`, `abap_generators-*` (including `x-ui-service`, which also creates the table), `abap_activate_objects`, `abap_transport-*`, ATC (`abap_atc_run` / `abap_atc_get_result`) and quick-fix tools. Use it when ARC-1 is read-only or lacks a capability. It has no source-read or search tool.
- **Neither connected** — every skill still runs on pasted source and pasted ATC output. None of them will fabricate findings.

See the top-level [README — Tool routing](../README.md#tool-routing--arc-1-first-official-adt-mcp-as-a-supplement).

### `MCP_TIMEOUT`

The RAP generators routinely take 60–180 s for a multi-entity BO; Claude Code's default MCP tool timeout (~30 s) is shorter. Launch Claude Code with `MCP_TIMEOUT=600000` (10 min) when running `/abap-cloud-rap:rap-bo-design`, or the tool call will report a false timeout while the server keeps generating in the background.

## Files in this plugin

```
abap-cloud-rap/
├── plugin.json                    # Agent Plugins manifest
├── .claude-plugin/plugin.json     # Claude Code manifest
├── RULES.md                       # rule set (single source of truth)
├── README.md                      # this file
└── skills/<skill>/                # SKILL.md + generated references/RULES.md
```

## License

Apache 2.0 — see [`../LICENSE`](../LICENSE).
