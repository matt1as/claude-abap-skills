---
name: bugfix
description: Fix a bug in ABAP Cloud code from a short dump, an error message, an application log or a wrong result. Finds the cause first, has the user confirm it, reproduces it with a failing ABAP Unit test, then makes the smallest fix. Use when the user shares a runtime error or exception, says a report, RAP action, validation or job fails, or asks why a value is wrong after save. Not for new requirements, and not for cleanup without a defect. Applies the rule set in references/RULES.md (loaded on invocation). Targets BTP ABAP Environment and S/4HANA on-prem in the ABAP Cloud development model.
license: Apache-2.0
---

# abap-cloud-rap:bugfix

Find the cause first, prove it, then fix it with the smallest change and a test that stops it coming back. A fix guessed from the dump text alone usually moves the bug. The user confirms the cause before any code changes.

## What this command does

Takes a defect report (short dump, error message, log entry, or "the total is wrong after save") and takes it through: evidence, call chain, confirmed cause, failing test, smallest fix, review. It applies the rules in `references/RULES.md`; the one that matters most here is `no-business-data-in-the-ai-context`.

**Tool routing.** Read the `## Tooling` section in `references/RULES.md` before the first tool call. For this skill:

| Step | Primary (ARC-1) | Fallback |
|---|---|---|
| List recent dumps, then read one | `SAPDiagnose action="dumps"` (filter with `user`, `from`, `to`, or `filters=[{attribute:"runtimeError",operator:"equals",values:["…"]}]`); detail with `id=…` | ask the user to paste a **masked** dump |
| Read the failing source | `SAPRead` (`grep=` for the failing statement, `method=` for a class method) | ask the user to paste it |
| Walk the call chain | `SAPNavigate action="references"` / `"definition"`, `SAPContext action="usages"` | ask the user |
| Trace what a CDS view or behavior depends on | `SAPContext action="deps"` / `"impact"` | read the source and follow `from` / `association` |
| Gateway errors for an OData call | `SAPDiagnose action="gateway_errors"` (S/4HANA on-prem only) | ask the user for the error text |
| Application log entries | `SAPQuery action="application_log"`, only if the user has enabled data preview and agrees (see Hard rules) | ask the user for a masked excerpt |
| Find the same pattern elsewhere | `SAPSearch` with `searchType="source_code"` | ask the user |
| Check a draft of the fix | `SAPDiagnose action="syntax"` with `source` | ask the user to check in ADT |
| Run the tests | `SAPDiagnose action="unittest"` | `abap-adt` `abap_run_unit_tests` |
| Write the test and the fix | `SAPWrite` (`edit_method`, `update`, `create`), then `SAPActivate`, then `SAPRead type=INACTIVE_OBJECTS` is clear | hand the diff to the user |
| Re-check findings on the touched object | `SAPDiagnose action="atc"` (variant `ABAP_CLOUD_DEVELOPMENT_DEFAULT`) | `abap-adt` `abap_atc_run` + `abap_atc_get_result` |

If no server is connected, work from pasted, masked evidence and pasted source, and say that nothing was verified against a system. Never invent a dump, a call stack, or source. If the system is unclear, ask whether it is BTP ABAP Environment or S/4HANA on-prem in the ABAP Cloud development model: some diagnostics exist only on-prem.

ARC-1 writes only where its operator enabled write scope. Check that the `SAPWrite` and `SAPActivate` tools and actions are in your session before you promise to write; otherwise hand over the test and the diff as text.

## Procedure

1. **Read the evidence.** From a dump: runtime error, exception class, program and include, line, the call stack, and only the variable values the failing statement needs. From a wrong result: the steps, the input, expected vs actual. Restate the bug in one sentence. If the dump detail contains personal or business values, do not repeat them; refer to them by field name. See the rule `no-business-data-in-the-ai-context`.
2. **Trace back.** Start at the failing statement and walk the call chain toward the entry point (RAP handler, class method, API call). At each hop ask where the bad value or state came from. For a shared object, read its where-used. For a RAP behavior, check which determination, validation or action ran (`SAPRead` the behavior pool and BDEF).
3. **Name the cause, then STOP.** Describe the cause and quote the lines that prove it. With several candidates, rank them with evidence and say what would separate them (for example a breakpoint at a named line, or an ABAP Unit test that sets up a named data pattern). **Wait for the user to confirm the cause before you change anything.**
4. **Reproduce with a failing test.** Write an ABAP Unit test that fails on the current code for exactly this bug, with test doubles for data (`cl_osql_test_environment`, `cl_cds_test_environment`; the rule `every-behavior-class-has-abap-unit-with-cds-test-doubles` applies to RAP). Use invented data, never values from the dump. Method names in local test classes are limited to 30 characters. Run it and check that it fails for the right reason: the asserted wrong result or the same exception, not a syntax error or missing test data. If the code cannot be tested, make the smallest testability change first and say so.
5. **Make the smallest fix.** Change only what the cause needs. Use released APIs only. If the cause is inside SAP-delivered code, do not modify it: say so, and propose a workaround in your own code or an SAP incident. Syntax-check the draft, write it, activate, confirm `SAPRead type=INACTIVE_OBJECTS` is clear, run the new test and the existing tests of the touched class, and re-run ATC on the touched objects. All of them must pass.
6. **Look for the same pattern.** Search for the same construct elsewhere. Report what you find with object and line. Do not fix those in this change.
7. **Show the diff, then STOP for review.** The user reviews the fix and the test. Write the cause, the fix and the test name in a short note the user can paste into their ticket. Creating or assigning to a transport only when the user asks and transport writes are on; **never release a transport.**

## Output format

```
# Bugfix — <one-sentence bug>

System: BTP ABAP Environment | S/4HANA on-prem (ABAP Cloud) | unknown
Evidence from: arc-1 SAPDiagnose dumps | pasted by user (masked) | user description

## Call chain
<entry point> → <…> → <failing statement> (object, include/method, line)

## Cause
<what is wrong, with the quoted lines>   Status: proposed | confirmed by user

## Failing test
<test class and method, and the failing result before the fix>

## Fix
<diff>

## Results
Unit tests: <N passed / N>   ATC: <findings before → after>   Inactive objects: none

## Same pattern elsewhere
<object, line> … or none found

## Ticket note
<cause, fix, test, transport if any>
```

## Hard rules for this command

- **No fix before a confirmed cause.** A ranked guess is not a confirmation.
- **No business data.** Do not read table contents to look at "the bad record"; ask the user to describe the pattern instead. Do not turn on or use `SAP_ALLOW_DATA_PREVIEW` or free SQL to investigate. Ask the user for a masked excerpt rather than reading application logs yourself, unless they tell you to and the system is a development or test system.
- **Development or test systems only.** Reproduce with invented data; never debug or test against production.
- **One change, one concern.** A refactoring or a second fix found on the way goes into its own change.
- **Never suppress.** Do not silence a failing test or an ATC finding with a pseudo-comment or a skip to get green.
- **Never invent** dumps, call stacks, source, findings, or release states. Ask the user to paste.
- **The user releases transports.**
