---
name: cds-view-design
description: Design or review CDS view entities for ABAP Cloud — interface/projection/consumption layering, associations and cardinality, access control (DCL), currency and unit references, annotations. Use when the user asks to design, model, structure, review, or fix CDS views, data models, or DCL access control, outside of a full RAP BO generation. Read-only review by default; writes only when asked and ARC-1 write scope is on. Targets BTP ABAP Environment and S/4HANA on-prem in the ABAP Cloud development model.
license: Apache-2.0
---

# abap-cloud-rap:cds-view-design

Design a CDS data model, or review existing CDS view entities, against the CDS rules in `references/RULES.md`.

## What this skill does

Two modes. Pick from the request; ask if it is unclear.

- **Design** — from a short description of the data and its consumers, propose the set of CDS view entities (layers, keys, associations, access control, semantic annotations) as source the user can paste or, on request, write to the system.
- **Review** — read existing CDS entities and report findings against the rules, each with a concrete fix.

**Scope boundary.** This skill covers the CDS data model. Hand off instead of repeating other skills:

| Need | Use |
|---|---|
| A whole RAP business object (BDEF, behavior pool, service) | `/abap-cloud-rap:rap-bo-design` |
| Unit tests for a BO or CDS entity | `/abap-cloud-rap:rap-bo-tests` |
| Clean core audit (released APIs, unreleased sources) | `/abap-cloud-rap:clean-core-check` |
| ATC findings | `/abap-cloud-rap:atc-remediation` |
| Analytical cubes, dimensions, analytical queries | not covered here; say so |

**Tool routing.** Read the `## Tooling` section in `references/RULES.md` before the first tool call. Reading and review need only ARC-1 read scope:

| Step | Primary (ARC-1) | Fallback |
|---|---|---|
| Read a view, its access control, its metadata extension | `SAPRead` with `type=DDLS` / `DCLS` / `DDLX` | ask the user to paste it |
| Find views, or what uses one | `SAPSearch`, `SAPNavigate action="references"`, `SAPContext action="usages"` | ask the user |
| See what a view selects from, or what depends on it | `SAPContext action="deps"` / `action="impact"` | read the source and follow `from` / `association` |
| Check that a consumed SAP view is released | `SAPRead type=API_STATE` | mark *unverified*; never assert from memory |
| Syntax check of existing or draft source | `SAPDiagnose action="syntax"` | ask the user to check in ADT |
| ATC findings | `SAPDiagnose action="atc"` (variant `ABAP_CLOUD_DEVELOPMENT_DEFAULT`; see `atc_variants`) | `abap-adt` `abap_atc_run` + `abap_atc_get_result` |
| Write and activate (only when asked) | `SAPWrite` (`type=DDLS` / `DCLS` / `DDLX`), then `SAPActivate` with all new objects in one call, then `SAPRead type=INACTIVE_OBJECTS` is clear | `abap-adt` `abap_creation-*`, `abap_activate_objects` |

A successful `SAPWrite` means lint passed, not that the view compiles. Activation is the gate. If no server is connected, work from pasted source and say that nothing was verified against a system.

## Inputs

Ask in one short turn for anything missing.

1. **Target system** — BTP ABAP Environment, or S/4HANA on-prem (ABAP Cloud development model).
2. **Design mode:** the entities and their relationships, the consumers (RAP service, OData read-only, analytical, other CDS or ABAP), the key of each entity, amounts and quantities with their currency and unit fields, and who may see which rows.
   **Review mode:** the entity, package, or transport to review.
3. **Naming** — prefix and layer convention. Default: `ZI_` interface, `ZR_` RAP-restricted projection, `ZC_` consumption. Follow what the package already uses.

## Procedure — design

1. **Decide the layers** per `cds-layering-interface-then-projection-then-consumption`. Each persistent entity gets one interface entity; add projections only for a concrete consumer. Do not add a layer that has no consumer.
2. **Model each entity** as `define view entity` (never the legacy `define view`), with the annotations from `interface-entity-required-annotations`. Read from released CDS views or the user's own tables, never from SAP-owned tables (`released-apis-only`, `no-direct-select-on-sap-owned-tables`); confirm release state with `SAPRead type=API_STATE`.
3. **Relationships:** `composition` for owned children, `association` for references (`composition-for-children-association-for-references`). Declare cardinality in words and expose associations instead of joining (`associations-declare-cardinality-and-stay-exposed`).
4. **Amounts and quantities** get their reference annotations, and the reference field stays in every projection list (`amounts-and-quantities-carry-currency-or-unit-reference`).
5. **Access control** for every entity that is read directly by a service or by ABAP, including each projection (`access-control-on-every-entry-point-entity`). Ask the user which authorization object and fields apply; do not invent an authorization object that is not in the system.
6. **Keep projections thin** (`projection-views-contain-no-business-logic`). UI annotations go in metadata extensions (`DDLX`) or the consumption layer, not in the interface layer.
7. **Output** each object as its own labelled source block, in dependency order, with a short table of entities, layers, and keys. State the target system.
8. **Write to the system only if the user asked**, and only when `SAPWrite` is offered in this session. Activate the whole set at once, then run `SAPDiagnose action="syntax"` or `atc` on the result and report what came back.

## Procedure — review

1. Read each entity in scope with `SAPRead` (DDLS, and DCLS for each entity that has or should have access control). Do not paraphrase or imagine source.
2. Walk the CDS rules in `references/RULES.md`: layering, required annotations, no logic in projections, composition vs association, access control, cardinality and joins, currency and unit references.
3. For each finding record: object, element or line, rule name, and a **concrete replacement** in CDS. No finding without a rule in `references/RULES.md` and no rule without a fix.
4. Where a finding depends on an SAP object's release state, cite `SAPRead type=API_STATE` output or mark it *unverified*.
5. Do not write changes in review mode.

## Output format (review)

```
# CDS Review — <SCOPE>

Target system: BTP | S/4HANA on-prem
Entities reviewed: <N>   Findings: <N>   Unverified: <N>

## <ObjectName>
### F-001 — <one-line finding>
- **Rule:** <rule name from references/RULES.md>
- **Where:** <object, element or line>
- **Found:** <the offending snippet>
- **Fix:** <replacement snippet>
- **Verified by:** ARC-1 <tool and action> | pasted source only

## Summary
| Entity | Findings | Notes |
```

## Hard rules

- Only `define view entity` and `define view entity ... as projection on`. Never propose the legacy DDIC-based `define view` or `@AbapCatalog.sqlViewName`.
- Never assert that an SAP view is released, or what its fields are called, from memory. Check `SAPRead type=API_STATE` and the source, or say *unverified*.
- Never add `PRIVILEGED ACCESS`, `#NOT_ALLOWED`, or an open `grant select` to get past an access-control problem without saying what it opens up and getting the user's decision.
- Say plainly what was not verified. DCL and annotation syntax in this library is taken from SAP's documentation, not from a test system; a syntax check on the target system is the authority.
- Do not duplicate guidance that belongs to the RAP skills: behavior definitions, draft, determinations and validations are out of scope here.
