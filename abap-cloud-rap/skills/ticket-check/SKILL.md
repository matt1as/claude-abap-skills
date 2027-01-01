---
name: ticket-check
description: Score an ABAP ticket, user story or bug report before any coding starts, ask about what is missing one question at a time, and hand over to the right skill (rap-bo-design, cds-view-design, bugfix, atc-remediation, clean-core-check). Use when the user pastes or describes a requirement, says "can you start on this ticket", or asks whether a ticket is ready. Works without an SAP system; ARC-1 is optional, only to check that the objects a ticket names exist. Not for writing code. Applies the rule set in references/RULES.md (loaded on invocation). Targets BTP ABAP Environment and S/4HANA on-prem in the ABAP Cloud development model.
license: Apache-2.0
---

# abap-cloud-rap:ticket-check

Decide whether a ticket is ready to build before anyone builds it. A missing rule, key, authorization or expected result found after the design costs far more than one question now. This skill writes no code. It scores the ticket, asks about the gaps, and names the skill to run next.

## What this command does

Takes a ticket (pasted text, a description, or a bug report) and produces a scorecard, the open questions, the assumptions the user accepted, a sharpened version of the ticket with testable acceptance criteria, and a handover to the next skill. It applies the rules in `references/RULES.md`; the one that matters most here is `no-business-data-in-the-ai-context`, because tickets often contain names, addresses, order numbers and screenshots of real records.

**Tool routing.** The skill works on pasted text alone. Read the `## Tooling` section in `references/RULES.md` only if you are going to make the optional existence check:

| Step | Primary (ARC-1) | Fallback |
|---|---|---|
| Does a named object exist (class, CDS view, table, BDEF, package)? | `SAPSearch` with `searchType="object"`; a package with `SAPRead type=DEVC` | ask the user to confirm it in ADT |
| Is a named SAP object released for ABAP Cloud? | `SAPRead type=API_STATE` | ask the user to check the release state in ADT |

Use ARC-1 for object names only: never read table contents, and never read source just to score the ticket. If ARC-1 is not connected, or the user does not want a system lookup, skip the check and mark the names "not verified". Never invent an object name or a release state.

If the target system is unclear, ask whether it is BTP ABAP Environment or S/4HANA on-prem in the ABAP Cloud development model. It changes the answers on released APIs, ATC variants and available diagnostics.

## Procedure

1. **Read the ticket and protect the data.** If it contains personal or business values (names, addresses, bank details, order numbers, prices, screenshots of records), do not repeat them: refer to them by field name and ask the user to mask them before pasting more. See the rule `no-business-data-in-the-ai-context`.
2. **Check the scope first.** If the ticket needs something this library does not cover (ECC, classic dynpro or `FORM` routines, a BAPI or function module where a released API exists, direct `SELECT` from SAP-owned tables, unreleased SAP objects), say so, name the legacy pattern, and propose the ABAP Cloud way to meet the same need as a question for the user. Do not score the ticket as written.
3. **Classify it.** Exactly one primary type:

   | Type | Signs | Hand over to |
   |---|---|---|
   | New transactional object or behavior | "create / change / delete / approve a …", a new app, draft, action | `rap-bo-design` |
   | Read model or data access | a list, report, analytical view, new fields on an existing view | `cds-view-design` |
   | Defect | "fails", "wrong", a dump, an error message | `bugfix` |
   | Findings or compliance | ATC findings, upgrade, clean core, unreleased API | `atc-remediation` or `clean-core-check` |
   | Unclear or mixed | more than one of the above | ask the user to split it or pick one |

   If the ticket mixes types, say so and propose the split. Score each part separately.
4. **Score it.** Use the checklist for the type (below). Give each item 0 (missing), 1 (vague or partly there) or 2 (clear and testable), and quote the words that earn the score. Do not give credit for what you could guess.
5. **Verdict.** The maximum counts only the items that apply. Ready: every blocking item scored 2, and total at least 75 % of the maximum. Ready with assumptions: no blocking item at 0, but at least one blocking item at 1 that you can cover with a stated assumption the user accepts. Not ready: any blocking item at 0, or the type is unclear.
6. **Ask about the gaps, one question at a time.** Start with the blocking item that unblocks the most others. Give your recommended answer with each question so the user can reply "yes". After each answer, update the score. Stop when the verdict is Ready or the user says to proceed; anything still open becomes a written assumption or risk. Do not ask ten questions at once.
7. **Optional existence check.** If ARC-1 is available and the user agrees, verify the named objects and their release state. Report found, not found, and not released. A name that does not exist is a finding for the ticket, not something to create silently.
8. **Write the result.** Use the output format below, with the sharpened ticket in the user's own facts. Mark everything you added yourself as an assumption.
9. **Hand over.** Name the next skill and the exact input it should start from. Do not start it unless the user asks. Do not edit the ticket in any tracker.

## Checklists

Blocking items are marked **B**. Maximum is 2 points per item.

**New behavior or object** (`rap-bo-design`)

| Item | Ready when the ticket says |
|---|---|
| **B** Goal and user | who does what, and why, in one sentence |
| **B** Data | the business fields, their meaning, the key (what identifies one instance) and the parent/child structure |
| **B** Operations | which of create, update, delete and which actions exist, and which are out of scope |
| **B** Business rules | each validation, derived value and status change as "when X then Y", including the message for the user |
| **B** Acceptance criteria | at least one positive and one negative case someone can run as a test |
| **B** Authorization | who may do what, in role terms |
| **B** Target system | BTP ABAP Environment or S/4HANA on-prem in the ABAP Cloud model |
| **B** Released APIs and existing objects | which released (C1) SAP objects or own objects it builds on, by name |
| Draft and concurrency | whether users edit over several steps, and what happens on two editors |
| UI and service | Fiori Elements list and object page, or a web API only, and who consumes it |
| Volume and performance | expected row counts and peak load, if they matter |
| **B** Package and transport | the package (and software component) the objects go in, and whether a new package is needed |

**Read model or data access** (`cds-view-design`)

| Item | Ready when the ticket says |
|---|---|
| **B** Purpose and consumer | who reads it and for what (app, API, analytics) |
| **B** Fields and source | the fields needed and the released source they come from |
| **B** Keys and joins | what one row is, and how entities relate, with cardinality |
| **B** Access control | who may see which rows |
| Amounts and quantities | which field carries the currency or unit |
| Filters and sorting | default filters, required parameters, sort order |
| Volume | expected rows and how often it is read |
| Target system | BTP ABAP Environment or S/4HANA on-prem in the ABAP Cloud model |

**Defect** (`bugfix`)

| Item | Ready when the ticket says |
|---|---|
| **B** Expected vs actual | what should happen and what happens, in words |
| **B** Steps to reproduce | the exact sequence and the kind of input, described as a pattern rather than real values |
| **B** Where | the app, report, action or job, and the system (development or test) |
| **B** Evidence | the runtime error name and dump id, the message text, or the log entry, masked |
| When it started | after which change, transport or release, if known |
| How often | always, sometimes, for one kind of data |
| Impact and workaround | who is blocked, and how they get by |

**Findings or compliance** (`atc-remediation`, `clean-core-check`)

| Item | Ready when the ticket says |
|---|---|
| **B** Scope | the package or the objects |
| **B** Check variant or standard | for example `ABAP_CLOUD_DEVELOPMENT_DEFAULT`, or "upgrade to ABAP Cloud" |
| **B** Done means | zero findings of which priority, and whether exemptions are allowed |
| Findings list | the ATC result, or permission to run it |
| Target system | BTP ABAP Environment or S/4HANA on-prem in the ABAP Cloud model |

## Output format

```
# Ticket check — <ticket title or one-sentence summary>

Type: new behavior | read model | defect | findings | unclear (split: …)
System: BTP ABAP Environment | S/4HANA on-prem (ABAP Cloud) | unknown
Verdict: Ready | Ready with assumptions | Not ready     Score: <n> of <max>

## Scorecard
| Item | Score | Evidence from the ticket |
| … | 0 / 1 / 2 | "quoted words" or "missing" |

## Open questions (most blocking first)
1. <question>. Suggested answer: <…>

## Assumptions accepted by the user
- <assumption>

## Sharpened ticket
Goal: …
Scope: … Out of scope: …
Acceptance criteria:
- Given <state>, when <action>, then <result>.
Rules: …

## Objects named in the ticket
<name>: found | not found | not verified | not released

## Next step
Run /abap-cloud-rap:<skill> with: <the sharpened ticket>
```

## Hard rules for this command

- **No code, no design.** Naming the next skill is the end of this skill's work.
- **No credit for guesses.** Score what the ticket says, not what it probably means.
- **One question at a time**, each with a recommended answer.
- **Assumptions are written down and accepted by the user.** Silence is not acceptance.
- **No business data.** Do not repeat personal or business values from the ticket, and do not read table contents to "see what the data looks like". Ask for a description of the pattern.
- **Never invent** object names, release states, field names or requirements. Ask.
- **Do not pad the checklist.** Skip items that do not apply (for example draft handling for a read-only view) and say that you skipped them.
- **The user decides** when a ticket is ready enough. You report the verdict; you do not block the user from proceeding, but you list the risk.
