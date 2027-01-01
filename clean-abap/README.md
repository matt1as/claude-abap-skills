# `clean-abap` plugin

Universal Clean ABAP rules and two skills for AI coding agents (Agent Skills / Agent Plugins format; also installs as a Claude Code plugin). One of two plugins in the [abap-agent-skills](../README.md) repo (the other is [`abap-cloud-rap`](../abap-cloud-rap/README.md) — independent).

```bash
claude plugin install clean-abap@abap-agent-skills
```

---

## What this plugin gives you

- **15 always-on Clean ABAP rules** in [`RULES.md`](RULES.md), distilled from the [SAP Clean ABAP styleguide](https://github.com/SAP/styleguides/blob/main/clean-abap/CleanABAP.md) into AI-enforceable form with concrete Do/Avoid ABAP examples and the related ATC checks. Each skill reads the rule set on invocation — not loaded into your session by default.
- **Two skills** invokable in any Claude Code session once installed:

| Skill | Invoke when |
|-------|-------------|
| **`/clean-abap:review`** | The user asks to review, audit, or check ABAP for clean-code violations. Output: a structured report grouped by severity, ATC-checkable findings first. Read-only — never writes back. |
| **`/clean-abap:refactor`** | The user asks to refactor, clean up, modernize, or tidy ABAP. Applies the rules in deterministic passes (naming → declarations → expressions → method shape → errors → classes), asks before writing back via MCP, never changes behavior. |

## Scope — targets and out-of-scope

- **Supported:** SAP BTP ABAP Environment, SAP S/4HANA on-prem in the ABAP Cloud development model
- **Not supported:** SAP ECC, classic (non-Cloud) development model on any release, classic dynpro

The plugin is opinionated and intentionally narrow. PRs adding content for unsupported scopes will be closed — see [`CONTRIBUTING.md`](../CONTRIBUTING.md).

## Token cost

Run `claude plugin details clean-abap` to see live numbers. As of v0.2.2:

| Layer | Cost |
|-------|------|
| Always-on (skill descriptions) | ~255 tok |
| `/clean-abap:review` on-invoke | ~970 tok |
| `/clean-abap:refactor` on-invoke | ~1.3k tok |

The 20-rule RULES.md (~19 KB) is **not** always-on — each skill reads it explicitly when invoked.

## MCP capability note

These skills route **per capability**, not per server. The routing table lives in this plugin's `RULES.md` under `## Tooling`; the short version:

- **Reading, searching, ABAP Unit, ATC, syntax check** → [ARC-1](https://github.com/arc-mcp/arc-1) (`SAPRead`, `SAPSearch`, `SAPNavigate`, `SAPDiagnose`). The official `SAPSE.adt-vscode` MCP exposes no read or search tool; it can supplement ATC and ABAP Unit.
- **Writing back and activating** → ARC-1 `SAPWrite` + `SAPActivate` where its write scope is enabled, otherwise the official `SAPSE.adt-vscode` MCP.
- **Neither connected** → paste the source inline from ADT. Both skills still work; `refactor` then hands you the diff instead of writing it.

See the top-level [README — Tool routing](../README.md#tool-routing--arc-1-first-official-adt-mcp-as-a-supplement).

## Files in this plugin

```
clean-abap/
├── plugin.json                    # Agent Plugins manifest
├── .claude-plugin/plugin.json     # Claude Code manifest
├── RULES.md                       # rule set (single source of truth)
├── README.md                      # this file
└── skills/<skill>/                # SKILL.md + generated references/RULES.md
```

## License

Apache 2.0 — see [`../LICENSE`](../LICENSE).

The rules in `RULES.md` are adapted from the [SAP Clean ABAP styleguide](https://github.com/SAP/styleguides) (© SAP SE, [CC BY 3.0](https://creativecommons.org/licenses/by/3.0/)); they were condensed, reworded and extended. That material stays under CC BY 3.0.
