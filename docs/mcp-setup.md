# MCP Setup — connecting an AI agent to your ABAP system

The skills use **ARC-1 first** and the official SAP ADT MCP as an optional
supplement. Nothing in `abap-agent-skills` starts or implements either server.

- **ARC-1** (primary): install and configure it following its own README at
  <https://github.com/arc-mcp/arc-1>. The section
  "ARC-1 — notes for these skills" near the end of this page covers how the
  skills use it and how to check its write scope.
- **Official SAP ADT MCP** (`SAPSE.adt-vscode`, optional supplement): the rest
  of this page is a walkthrough for it, from a fresh install to a working
  connection. Use it for multi-system work, its RAP generators, or as the write
  path when ARC-1 is read-only.

## What you will finish with (official ADT MCP)

At the end of the official-server setup:

- `claude mcp list` shows `abap-adt` as connected
- `mcp__abap-adt__abap_list_destinations` returns at least one configured
  destination
- `mcp__abap-adt__abap_generators-list_generators` returns the three RAP
  generators

The official server cannot read existing object source or search the repository,
so run it alongside ARC-1 (see the end of this page); with neither connected,
the review/refactor/audit skills work on pasted source only.

If you want to use the RAP generator skill, launch Claude Code with a longer
timeout:

```bash
MCP_TIMEOUT=600000 claude
```

## Prerequisites

Install and confirm these first:

1. `Claude Code`
2. Visual Studio Code
3. The official SAP extension:
   [`SAPSE.adt-vscode`](https://marketplace.visualstudio.com/items?itemName=SAPSE.adt-vscode)
4. Access to one supported target:
   - SAP BTP ABAP Environment
   - SAP S/4HANA on-prem, developed in the ABAP Cloud development model

The extension supports different connection types depending on the landscape.
For BTP ABAP Environment you normally connect over HTTPS. For on-prem or private
landscapes, your team may instead expose the system through RFC or a private
network path managed by Basis.

## Before you register Claude Code

In VS Code, confirm the extension can already reach your ABAP system through
ADT. The MCP server sits on top of that working ADT configuration.

Use this order:

1. Create or import the ADT destination in the extension
2. Log on successfully
3. Only then enable the MCP server and register it with Claude Code

If ADT logon is not working yet, stop and fix that first. Claude Code will not
be able to compensate for a broken ADT destination.

## Path A: SAP BTP ABAP Environment

### 1. Collect the system details

From your BTP subaccount and ABAP environment, collect:

- The ABAP service endpoint / host used for ADT
- The user you will use from ADT
- The password or other credential required by your landscape
- A service key, if your team uses one to discover the endpoint and landscape
  details

For a trial system this is usually direct internet access over HTTPS. In a
production landscape, private connectivity or corporate routing rules may still
apply.

### 2. Cloud Connector is not part of this path

Cloud Connector is **not** required for workstation-to-BTP ADT access. SAP
Cloud Connector is an on-prem agent that opens a tunnel from your on-prem
network to a BTP subaccount, so BTP-hosted applications can reach on-prem
systems. The direction is BTP → on-prem, not workstation → BTP.

Your VS Code / Claude Code workstation reaches BTP ABAP Environment directly
over HTTPS using the ADT endpoint from the service key. Cloud Connector only
becomes relevant if your BTP ABAP Environment itself needs to call back into
on-prem systems — which is out of scope for this setup guide.

### 3. Create the ADT logon in VS Code

In VS Code:

1. Open the SAP ABAP extension UI
2. Create a new system / destination
3. Enter the BTP ABAP Environment endpoint details
4. Save the destination
5. Log on once and confirm the connection succeeds

Use the same endpoint and credentials your team already uses for ADT. Do not
invent a second set of connection details just for Claude Code.

### 4. Enable the MCP server in the extension

Open VS Code settings and enable:

```text
adt.mcpServer.enabled = true
```

After enabling it, retrieve the bearer token exposed by:

```text
adt.mcpServer.token
```

Treat that token like a local secret. Anyone with the token can talk to the MCP
server running on your machine.

### 5. Register the MCP server in Claude Code

Run this in a terminal:

```bash
claude mcp add --transport http abap-adt http://localhost:2236/mcp --header "Authorization: Bearer <TOKEN>"
```

Replace `<TOKEN>` with the value from `adt.mcpServer.token`.

If you rotate the token later, remove and re-add the MCP entry or update the
stored header so Claude Code stops using the old bearer token.

## Path B: S/4HANA on-prem in the ABAP Cloud development model

### 1. Confirm the system is in scope

This repo only supports:

- SAP S/4HANA on-prem releases that support the ABAP Cloud development model
- Development performed in the ABAP Cloud development model

Do not use this setup guide for ECC or classic non-Cloud ABAP development.

### 2. Confirm the workstation prerequisites

For on-prem access you usually need:

- Network access to the ABAP system from your workstation
- Any required corporate VPN or private route
- SAP GUI or other landscape tooling already used by your team for SSO or trust
- SNC configured on your workstation — for now this setup requires it
- A working ADT user with the required authorizations

The exact transport path is Basis-dependent. The important requirement for this
guide is simple: ADT in VS Code must already work before you involve Claude
Code.

### 3. Create and test the ADT logon in VS Code

In VS Code:

1. Create the S/4HANA destination
2. Enter the host, port, and client details provided by your team
3. Log on with the same user you use for ADT development
4. Verify the connection succeeds

If your landscape uses certificates, reverse proxies, or corporate SSL
inspection, finish that trust setup here first.

### 4. Enable the MCP server and capture the token

Enable this setting:

```text
adt.mcpServer.enabled = true
```

Then copy the value from:

```text
adt.mcpServer.token
```

### 5. Register the MCP server in Claude Code

Run:

```bash
claude mcp add --transport http abap-adt http://localhost:2236/mcp --header "Authorization: Bearer <TOKEN>"
```

This registration step is the same for BTP and S/4HANA because Claude Code is
connecting to the local MCP server exposed by VS Code, not directly to your
backend ABAP host.

## Verify the connection

Run these checks in order.

### 1. Check Claude Code sees the MCP

```bash
claude mcp list
```

You want to see `abap-adt` with a connected status.

### 2. Check the destination list

In Claude Code, call:

```text
mcp__abap-adt__abap_list_destinations
```

Expected result: the destination you configured in VS Code appears in the
response.

### 3. Check the RAP generators are exposed

In Claude Code, call:

```text
mcp__abap-adt__abap_generators-list_generators
```

Expected result: three generators are listed:

- `x-ui-service`
- `ui-service`
- `webapi-service`

If those checks succeed, the MCP path is working end-to-end.

## Troubleshooting

### Authentication failures

Symptoms:

- `claude mcp list` shows the server but not as connected
- MCP calls fail with unauthorized or forbidden responses

Checks:

- Confirm `adt.mcpServer.enabled` is still `true`
- Copy a fresh value from `adt.mcpServer.token`
- Re-run the `claude mcp add ... --header "Authorization: Bearer <TOKEN>"`
  command with the new token
- Make sure ADT logon itself still works in VS Code

Common cause: the local bearer token was rotated but Claude Code still has the
old one stored.

### SSL trust issues

Symptoms:

- ADT logon in VS Code fails before Claude Code is involved
- Certificates are rejected for on-prem or proxied systems

Checks:

- Fix certificate trust in the workstation / corporate environment first
- Re-test ADT in VS Code before re-testing Claude Code

Claude Code depends on the local VS Code extension path. If ADT cannot establish
trust, the MCP layer will not recover on its own.

### Port conflicts on `2236`

Symptoms:

- The MCP server does not start
- Claude Code cannot reach `http://localhost:2236/mcp`

Checks:

- Close any stale local process already bound to port `2236`
- Restart VS Code after freeing the port
- Re-check `claude mcp list`

### Long-running generator calls time out

For RAP generator workflows, start Claude Code with a longer MCP timeout:

```bash
MCP_TIMEOUT=600000 claude
```

Without this, the local MCP server can be healthy while Claude Code still gives
up too early on valid long-running generator operations.

## ARC-1 — notes for these skills

The official server has no source-read and no repository-search tool. Everything
in this repo that inspects existing code — `/clean-abap:review`,
`/clean-abap:refactor`, `/abap-cloud-rap:clean-core-check`, and the
post-generation review inside `/abap-cloud-rap:rap-bo-design` — therefore falls
back to source you paste in, unless a second, read-capable MCP is connected.

[ARC-1](https://github.com/arc-mcp/arc-1) is the community server this repo's
skills are written against. It is the primary server: leave every server out
and the skills still run, just on pasted source.

Two things to understand before installing it:

- ARC-1 binds to **one** SAP system per instance — there is no destination
  selector. The official server keeps the multi-destination story.
- ARC-1 **write** actions are gated behind server-side environment flags
  (`SAP_ALLOW_WRITES`, `SAP_ALLOW_TRANSPORT_WRITES`, `SAP_ALLOW_GIT_WRITES`).
  The skills use ARC-1 first and check that its write scope is actually
  enabled; when it is read-only they fall back to the official server for writes.

### Checking whether ARC-1 writes are enabled

You do not have to guess, and neither does Claude. The gating shows up in the
tool schema itself: **when write scope is off, the mutating actions are absent
from each tool's `action` enum.** A read-only instance looks like this:

| Tool | Read-only enum | With write scope, also offers |
|---|---|---|
| `SAPManage` | `features`, `probe`, `cache_stats`, `flp_list_*` | `create_package`, `delete_package`, `change_package`, `set_api_state`, `flp_create_*` |
| `SAPTransport` | `list`, `get`, `check`, `history`, `layers`, `targets` | `create`, `release`, `delete`, `reassign`, `remove_object`, `release_recursive` |
| `SAPGit` | `list_repos`, `whoami`, `config`, `branches`, `history`, `objects`, `check`, `external_info` | `clone`, `pull`, `commit`, `push`, `stage`, `switch_branch`, `create_branch`, `unlink` |

With write scope on, two further tools appear that are absent entirely in
read-only mode: **`SAPWrite`** (create/update object source) and
**`SAPActivate`**. `SAPQuery` appears when `SAP_ALLOW_DATA_PREVIEW` /
`SAP_ALLOW_FREE_SQL` are set.

If you enabled writes but still see the read-only enums, the flags did not reach
the running server process — restart it and reconnect the MCP, then re-check.
The most common cause is setting the flag in one registration while a *different*
one is live: ARC-1 can be registered both as a Claude Code plugin (which has its
own `sap_allow_writes` toggle in `userConfig`) and by hand via `claude mcp add`.
Those are separate server entries with separate env; the flag has to be on the
one that is actually running.

### `SAP_ALLOW_WRITES` alone is not enough

Writes are also constrained by **`SAP_ALLOWED_PACKAGES`, which defaults to
`$TMP`** and is enforced fail-closed on every mutation — including activation —
against the object's *real* package. Enabling writes without widening this
produces refusals on any object in a normal `Z*` / `Y*` package, which reads like
a broken connection but is the allowlist doing its job.

Set it to cover the packages you actually develop in, e.g.:

```bash
--env 'SAP_ALLOWED_PACKAGES=$TMP,Y*,Z*'
```

Quote the value — an unquoted `$TMP` is expanded by your shell before ARC-1 ever
sees it. `SAP_ALLOW_TRANSPORT_WRITES` and `SAP_ALLOW_GIT_WRITES` each *also*
require `SAP_ALLOW_WRITES`.

### If you write through ARC-1

ARC-1 validates before it writes, in two layers — but only one of them stops a
bad write, and it is worth knowing which:

| Layer | Env var | Default | Blocks the write? |
|---|---|---|---|
| abaplint | `SAP_LINT_BEFORE_WRITE` | on | **Yes**, on lint errors — for `PROG`, `CLAS`, `INTF`, `INCL`, `DDLS`. `FUNC` is excluded by design (abaplint cannot parse source-based FM signatures). |
| SAP server-side syntax check | `SAP_CHECK_BEFORE_WRITE` | off | **No** — findings are appended to the write result, the source is written regardless. |

The non-blocking behaviour is deliberate, not an oversight: in a multi-object
edit, intermediate writes legitimately fail to compile until their dependencies
land — a BDEF written before its behavior pool is the normal case — so real
blocking is deferred to activation.

**So a successful write means "lint passed", never "this compiles."** The steps
that actually protect you, which the skills follow and you should too:

1. After writing, read the object back with `SAPRead` and compare.
2. Run `SAPActivate`.
3. Confirm `SAPRead type=INACTIVE_OBJECTS` is clear. This is what catches a
   half-activated RAP stack.

For a **single** object with no pending dependencies, `SAPDiagnose
action="syntax"` with the `source` parameter is still worth running first — a
true dry run that turns a compile error into a pre-write finding. Do not use it
as a gate when writing a multi-object stack.

Once both are connected, `claude mcp list` shows `abap-adt` and `arc-1`, and the
skills route per capability — see the tool-routing table in `README.md` and in
each plugin's `RULES.md`.

### Smoke test for the pair

```text
mcp__abap-adt__abap_list_destinations      # official server reachable
mcp__arc-1__SAPRead   type=DEVC name=<your package>   # read path works
mcp__arc-1__SAPDiagnose action=atc_variants variant=* # ATC variants + system default
```

If `abap_atc_run` fails with `Your user was logged off`, the ADT session behind
the official server has expired — re-authenticate in VS Code. That is an auth
failure, not a missing capability, and it is the main case where the skills fall
back to ARC-1 for ATC.

## Recommended first smoke test

After the connection works, use a minimal sequence:

1. `claude mcp list`
2. `mcp__abap-adt__abap_list_destinations`
3. `mcp__abap-adt__abap_generators-list_generators`

Do not start with a large RAP generation flow. Prove the transport, token, and
destination wiring first.

## What this guide intentionally does not cover

This page stays narrow on purpose. It does not attempt to document:

- General VS Code usage
- Full ADT feature coverage
- ABAP development outside the supported scope of this repo
- Classic ABAP or ECC setup

Once the MCP connection works, return to the repo README and install the plugin
or plugins you need.
