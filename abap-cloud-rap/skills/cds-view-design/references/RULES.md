<!-- GENERATED from abap-cloud-rap/RULES.md by scripts/sync_skills.py. Do not edit; edit the source and re-run the script. -->

# ABAP Cloud / RAP — always-on rules

System-specific, opinionated rules for the RAP programming model, clean core, and ABAP Cloud development. Applies to **BTP ABAP Environment** and **S/4HANA on-prem in the ABAP Cloud development model**.

These rules are **self-contained** for the RAP and ABAP Cloud context. They do not depend on, and do not load, the companion `clean-abap` plugin's rule set at runtime. Install the `clean-abap` plugin separately if you want its universal Clean ABAP rules and skills (`/clean-abap:review`, `/clean-abap:refactor`).

Where BTP and S/4HANA on-prem behave differently, the rule calls it out explicitly.

When generating or reviewing code that touches CDS, BDEF, behavior implementation classes, or any object that runs in ABAP Cloud language scope, apply every rule below.

---

## Tooling — ARC-1 MCP server first, official SAP ADT MCP as a supplement

All system access goes through MCP servers; this library never ships its own connector. Tool names below are the servers' own names (`SAPRead`, …) — your client may prefix them (for example `mcp__arc-1__SAPRead`).

- **[`ARC-1`](https://github.com/arc-mcp/arc-1)** — the primary server. One system per instance, no destination selector. It covers the whole workflow: reading (`SAPRead`, `SAPSearch`, `SAPNavigate`, `SAPContext`), diagnostics (`SAPDiagnose`: syntax, ABAP Unit, ATC, quick fixes), lint (`SAPLint`), and — when the operator enables write scope — creating, writing, activating, publishing, and transports (`SAPWrite`, `SAPActivate`, `SAPTransport`, `SAPManage`).
- **Official SAP ADT MCP (`abap-adt`, shipped in `SAPSE.adt-vscode`)** — optional supplement. Use it only for a capability ARC-1 lacks in the current session, or as the write path when ARC-1 is read-only. Its tools take a `destination` parameter (`abap_list_destinations`). It has no source-read and no repository-search tool.

**Selection rule: for each capability, call the ARC-1 tool. Fall back to the supplement only when the ARC-1 tool or action is absent from the session or returns a hard error** (tool not found, logged off, unauthorized). Say which server produced a result when it matters. Never call an action that is not in the `action` enum you were given.

**Detecting what ARC-1 lets you do — before planning around writes.** ARC-1 is read-only by default, and the gating is observable: when write scope is off, `SAPActivate` is not offered and mutating actions are absent from the `action` enums (a read-only `SAPManage` has `probe`/`features`/`cache_stats` but no `create_package`; `SAPTransport` has no `create`/`release`). `SAPManage action="features"` reports probed system capabilities (`rap`, `transport`, `abapGit`, …) and the server version. Even with writes on, `SAP_ALLOWED_PACKAGES` (default `$TMP`) is enforced fail-closed on every mutation against the object's real package, and transport mutations additionally need `SAP_ALLOW_TRANSPORT_WRITES`. A refusal on a `Z*`/`Y*` object is that configuration limit, not a broken connection — report it, do not retry around it.

| Capability | Primary (ARC-1) | Fallback |
|---|---|---|
| Read object source | `SAPRead` (classes: `method="*"` then `method="NAME"`, or `grep=`; `version=inactive` for pending changes) | ask the user to paste it |
| Search objects / source text, list a package | `SAPSearch` (`searchType` = `object`, `source_code`, `tadir_lookup`), `SAPRead type=DEVC` | ask the user |
| Where-used, go-to-definition | `SAPNavigate` (`definition`, `references`, `completion`, `hierarchy`), `SAPContext action="usages"` | ask the user |
| Dependencies, CDS upstream/downstream impact | `SAPContext` (`deps`, `impact`, `structure`) | read the source and follow `FROM`/`ASSOCIATION` |
| API release state (C0–C4) | `SAPRead type=API_STATE` | ask the user to check in ADT |
| Set the API release contract | `SAPManage action="set_api_state"` | do it in ADT |
| Syntax check (existing object or draft `source`) | `SAPDiagnose action="syntax"` (or `SAPRead type=SYNTAX`) | `abap-adt` `abap_creation-run_validation` (creation payloads only) |
| Run ATC | `SAPDiagnose action="atc"` (`variant`, `objects`, `resultFormat="structured"`); CI-style gate: `action="atc_ci"` | `abap-adt` `abap_atc_run` + `abap_atc_get_result` |
| List ATC check variants | `SAPDiagnose action="atc_variants"` | ask the user for the variant name |
| ATC / syntax quick fixes | `SAPDiagnose action="quickfix"` → `"apply_quickfix"` (returns deltas, writes nothing) | `abap-adt` `abap_atc_execute_deterministic_quickfixes`, `abap_atc_apply_ai_fix` + `abap_atc_get_ai_fix_result` |
| Run ABAP Unit | `SAPDiagnose action="unittest"` (`coverage=true`, `type=DEVC` for a package); CI-style: `unittest_ci` | `abap-adt` `abap_run_unit_tests` |
| CDS test-double scaffolding | `SAPDiagnose action="cds_testcases"` | write the tests by hand |
| Create objects / write source | `SAPWrite` (`create`, `update`, `edit_method`, `batch_create`, class-section surgery) | `abap-adt` `abap_creation-create_object` (after `abap_creation-run_validation`) |
| Generate a RAP stack from a table | `SAPWrite action="generate"` (`generator="ui-service"` / `"webapi-service"`, always `dryRun=true` first) | `abap-adt` `abap_generators-*`; else hand-crafted skeletons through `SAPWrite` |
| RAP handler scaffolding | `SAPWrite` `scaffold_rap_handlers`, `generate_behavior_implementation` | write by hand |
| Activate (single or batch) | `SAPActivate` (`objects=[…]` for a RAP stack, so dependent objects activate together) | `abap-adt` `abap_activate_objects` |
| Publish / unpublish a service binding | `SAPActivate action="publish_srvb"` / `"unpublish_srvb"` | publish in ADT |
| Confirm nothing is left inactive | `SAPRead type=INACTIVE_OBJECTS` | ask the user |
| Create a package | `SAPManage action="create_package"` | `abap-adt` `abap_creation-create_object` |
| Transports | `SAPTransport` — `list`/`get`/`diff`/`check` always; `create`/`release`/`reassign` with transport writes on | `abap-adt` `abap_transport-*` |
| OData / service-binding info | `SAPRead type=SRVB` (`include="service_info"`) | `abap-adt` `abap_business_services-*` |
| Local lint / pretty-print | `SAPLint` (`lint`, `lint_and_fix`, `format`) | none |

**This table is an observation, not a contract.** It reflects ARC-1's published tool reference and `SAPSE.adt-vscode` **1.1.1** (verified 2026-08). Both servers gain tools over time. Skills decide by asking *"is this tool and action present in this session"*, never by version number. If the live tool list disagrees with this table, **trust the live list** and say the table is out of date.

**Writing through ARC-1 — what it checks, and what it does not.**

- **abaplint** (`SAP_LINT_BEFORE_WRITE`, default on) **blocks** a write on lint errors for `PROG`, `CLAS`, `INTF`, `INCL`, `DDLS`. `FUNC` is excluded.
- **SAP's server-side syntax check** (`SAP_CHECK_BEFORE_WRITE`, default off) is **advisory by design**: findings are appended to the write result and the source is written anyway, because intermediate writes in a multi-object sequence legitimately fail to compile until their dependencies land.

**A successful `SAPWrite` means "lint passed", never "this compiles". Activation is the real gate:** (1) read the object back with `SAPRead`; (2) `SAPActivate` (batch for a RAP stack); (3) confirm `SAPRead type=INACTIVE_OBJECTS` is clear. For a single object with no pending dependencies, `SAPDiagnose action="syntax"` with `source` is a true dry run and worth running first. After activation of a behavior pool or class with tests, run `SAPDiagnose action="unittest"`.

If **no** server is connected, every skill still works on **pasted** source. Never invent source, ATC findings, object names, or release states — if neither server can answer, ask the user to paste.

---

## RULE: released-apis-only
**Why**: ABAP Cloud language scope only allows objects with a public C1 release contract. Using an unreleased class, interface, function module, or CDS entity will fail syntax check, will not activate, and breaks the moment SAP changes the unreleased object.
**Do**:
```abap
" Verify the release contract before use — use a released API
DATA(uuid) = cl_system_uuid=>create_uuid_x16_static( ).

DATA(messages) = NEW cl_ble_log_message_collector( ).
```
**Avoid**:
```abap
" Unreleased internal class — works today, breaks tomorrow, fails ATC in Cloud
DATA(uuid) = cl_uuid_factory=>create_system_uuid( )->create_uuid_x16( ).

" Unreleased internal helper — no C1 contract
CALL FUNCTION 'GUID_CREATE' IMPORTING ev_guid_16 = DATA(guid).
```
**System scope**: BTP — hard error at activation. S/4HANA on-prem Cloud development — ATC error in the ABAP Cloud development variant.
**ATC**: SAP standard ATC — *Usage of released APIs* (variant `ABAP_CLOUD_DEVELOPMENT_DEFAULT`)

---

## RULE: no-direct-select-on-sap-owned-tables
**Why**: SAP-owned database tables (e.g. `VBAK`, `MARA`, `BKPF`) are not part of the public API contract — their structure, semantics, and even existence are not guaranteed across releases. Released CDS view entities are the supported access path.
**Do**:
```abap
SELECT FROM I_SalesOrder
       FIELDS SalesOrder, OverallSalesStatus, TotalNetAmount
       WHERE SoldToParty = @customer_id
       INTO TABLE @DATA(orders).
```
**Avoid**:
```abap
" Direct SELECT on a SAP-owned table — not released for use in ABAP Cloud
SELECT FROM vbak
       FIELDS vbeln, gbstk, netwr
       WHERE kunnr = @customer_id
       INTO TABLE @DATA(orders).
```
**System scope**: BTP — hard error at activation. S/4HANA on-prem Cloud development — ATC error.
**ATC**: SAP standard ATC — *Released Database Tables and Views* (variant `ABAP_CLOUD_DEVELOPMENT_DEFAULT`)

---

## RULE: abap-cloud-language-scope-only
**Why**: ABAP Cloud language scope forbids constructs that bind to the old SAP GUI stack, the classic non-Cloud database access model, or unreleased runtime services. Constructs like classic dynpro, `CALL TRANSACTION`, `SUBMIT`, `FORM`/`PERFORM`, classic batch input, and unreleased function modules either fail syntax check or fail activation.
**Do**:
```abap
" Modern Cloud-compatible constructs only
CLASS zcl_order_processor DEFINITION
  PUBLIC FINAL
  CREATE PRIVATE.

  PUBLIC SECTION.
    INTERFACES if_oo_adt_classrun.
ENDCLASS.

CLASS zcl_order_processor IMPLEMENTATION.
  METHOD if_oo_adt_classrun~main.
    out->write( |Hello from ABAP Cloud| ).
  ENDMETHOD.
ENDCLASS.
```
**Avoid**:
```abap
" Classic dynpro — forbidden in ABAP Cloud
CALL SCREEN 100.

" Classic SUBMIT — forbidden in ABAP Cloud
SUBMIT zreport WITH p_kunnr = customer_id AND RETURN.

" FORM/PERFORM — forbidden in ABAP Cloud
PERFORM process_order USING order_id.

FORM process_order USING p_order TYPE vbeln.
ENDFORM.
```
**System scope**: BTP — these constructs do not exist. S/4HANA on-prem Cloud development — ATC error; the same source file may compile in Classic ABAP scope, which is why scope must be set per package.
**ATC**: SAP standard ATC — *ABAP Language Version: ABAP for Cloud Development* (variant `ABAP_CLOUD_DEVELOPMENT_DEFAULT`)

---

## RULE: no-modification-of-sap-standard
**Why**: Direct modification of SAP standard objects breaks clean core, blocks upgrades, and is impossible to deploy in BTP. All extension must go through released extension points — Cloud BAdIs, key user extensibility, custom CDS views consuming released SAP entities, or RAP extensions where exposed.
**Do**:
```abap
" Implement a released Cloud BAdI for an extension point SAP exposes
CLASS zcl_check_order_priority DEFINITION
  PUBLIC FINAL
  CREATE PUBLIC.   " implements the released Cloud BAdI interface below

  PUBLIC SECTION.
    INTERFACES if_sales_order_priority.
ENDCLASS.
```
**Avoid**:
```abap
" Modifying a SAP standard class via Forbidden modification
" Or copying SAP source into Z* — both break the upgrade contract.
CLASS cl_sales_order_processor DEFINITION
  INHERITING FROM /sap/cl_sales_order_processor   " SAP class — not for inheritance
  FINAL.
  ...
ENDCLASS.
```
**System scope**: BTP — modification is technically impossible. S/4HANA on-prem Cloud development — ATC blocks modifications of SAP-owned objects.
**ATC**: SAP standard ATC — *Modification check* / *Use of released enhancement options only*

---

## RULE: managed-vs-unmanaged-decision-criteria
**Why**: Choosing the wrong RAP implementation type costs weeks of refactoring later. `managed` is correct when the BO owns its persistence; `unmanaged` is only correct when persistence already exists in legacy code that cannot be migrated.
**Do**:
```bdef
" New BO on a new Z* table -> managed
managed implementation in class zbp_r_salesorder unique;
strict ( 2 );

define behavior for ZR_SalesOrder alias SalesOrder
persistent table zsalesorder
lock master
authorization master ( instance )
etag master LastChangedAt
{
  field ( numbering : managed, readonly ) SalesOrderUUID;
  field ( readonly ) CreatedAt, CreatedBy, LastChangedAt, LastChangedBy;
  field ( mandatory ) Customer;

  create;
  update;
  delete;
}
```
**Avoid**:
```bdef
" Choosing unmanaged just because the developer is uncomfortable with managed.
" Unmanaged is only correct when an existing non-RAP persistence layer (BAPI,
" legacy update task) must be reused and migration is out of scope.
unmanaged implementation in class zbp_r_salesorder unique;

define behavior for ZR_SalesOrder alias SalesOrder
implementation in class zbp_r_salesorder unique
{
  create;
  update;
  delete;
}
```
**Decision rule**: New BO on customer tables → **managed**. Wrapping a legacy BAPI / update module you cannot rewrite → **unmanaged**. There is no third option.
**System scope**: Identical on BTP and S/4HANA on-prem.

---

## RULE: semantic-key-alongside-technical-uuid
**Why**: A UUID primary key is correct for technical stability and concurrency, but UUIDs are unreadable to humans and unusable as a business reference. Every BO needs both: UUID as the technical key, plus a human-readable, externally meaningful semantic key (e.g. `SalesOrder`, `MaterialNumber`).
**Do**:
```cds
" Database table
@EndUserText.label : 'Sales Order'
define table zsalesorder {
  key client          : abap.clnt not null;
  key salesorder_uuid : sysuuid_x16 not null;     " technical key
      salesorder      : zsales_order_no;          " semantic key, unique
      customer        : kunnr;
      ...
}

" CDS interface entity exposes both
define view entity ZI_SalesOrder
  as select from zsalesorder as SalesOrder
{
  key SalesOrderUUID,
      @ObjectModel.text.element: [ 'CustomerName' ]
      SalesOrder,
      Customer,
      ...
}

" BDEF: UUID is the BO key, but the semantic key is mandatory and unique
field ( numbering : managed, readonly ) SalesOrderUUID;
field ( mandatory ) SalesOrder;
```
**Avoid**:
```cds
" UUID-only — operationally unusable. A user cannot quote it on a support ticket.
@EndUserText.label : 'Sales Order'
define table zsalesorder {
  key client          : abap.clnt not null;
  key salesorder_uuid : sysuuid_x16 not null;
      customer        : kunnr;
      ...
}
```
**System scope**: Identical on BTP and S/4HANA on-prem.

---

## RULE: draft-handling-with-correct-lock-strategy
**Why**: Drafts are required when an editable BO needs multi-step input, server-side validation while typing, or any UI that allows incremental save. Enabling drafts without `lock master` produces concurrent edits with silent data loss; enabling them without a draft table prevents activation.
**Do**:
```bdef
managed implementation in class zbp_r_salesorder unique;
strict ( 2 );
with draft;

define behavior for ZR_SalesOrder alias SalesOrder
persistent table zsalesorder
draft table zsalesorder_d
lock master total etag LastChangedAt
authorization master ( instance )
etag master LastChangedAt
{
  field ( numbering : managed, readonly ) SalesOrderUUID;
  field ( mandatory ) Customer;

  create;
  update;
  delete;

  draft action Edit;
  draft action Activate optimized;
  draft action Discard;
  draft action Resume;
  draft determine action Prepare;
}
```
**Avoid**:
```bdef
" Draft declared on behaviour but no draft table — does not activate.
managed implementation in class zbp_r_salesorder unique;
with draft;

define behavior for ZR_SalesOrder alias SalesOrder
persistent table zsalesorder
" no draft table
lock master                       " no 'total' modifier => lock contention bugs
{
  create;
  update;
  delete;
  " missing draft Edit/Activate/Discard/Resume/Prepare actions
}
```
**System scope**: Identical on BTP and S/4HANA on-prem.

---

## RULE: separate-determinations-validations-and-side-effects
**Why**: Mixing default calculation, input rejection, and UI-refresh triggering into one behavior method makes the BO impossible to reason about: validations end up writing data, determinations end up vetoing input, and side effects fire on the wrong events. Each has a single, distinct purpose.
**Do**:
```bdef
define behavior for ZR_SalesOrder alias SalesOrder
{
  " Determination: compute or default fields. Never reject.
  determination calculateGrossAmount on save { create; field Quantity, NetPrice; }

  " Validation: check input. Never write. Returns failed-state on rejection.
  validation validateCustomerExists on save { create; field Customer; }
  validation validateQuantityPositive on save { create; field Quantity; }

  " Side effect: tell the UI which fields need refreshing after a change.
  side effects {
    field Quantity affects field GrossAmount;
    field Customer affects field CustomerName;
    action Block affects field OverallStatus;
  }
}
```
**Avoid**:
```bdef
" A validation that also writes default values. The framework treats this as
" a validation only — the writes can be silently discarded or fire twice.
validation validate_and_set_defaults on save { create; field Customer, Quantity; }

" A determination that decides whether to reject. Determinations cannot fail
" the operation cleanly — use a validation.
determination reject_blocked_customer on save { create; field Customer; }
```
**System scope**: Identical on BTP and S/4HANA on-prem.

---

## RULE: action-design-instance-static-factory
**Why**: Actions are the only RAP construct for non-CRUD behavior. Choosing the wrong kind makes UIs awkward and confuses the framework: instance actions need an entity in context, static actions run without one, factory actions create new instances. Mixing them up makes the action either uncallable or unusable.
**Do**:
```bdef
define behavior for ZR_SalesOrder alias SalesOrder
{
  " Instance action — operates on a specific order
  action Block result [1] $self;
  action Unblock result [1] $self;

  " Static action — runs without a selected instance
  static action ImportFromFile parameter zr_file_import result [0..*] $self;

  " Factory action — creates new instances from an existing context
  factory action CopyFrom [1];
}
```
**Avoid**:
```bdef
define behavior for ZR_SalesOrder alias SalesOrder
{
  " A "create from template" implemented as a regular instance action.
  " The Fiori UI cannot navigate to the new instance because the action
  " is not declared as a factory action.
  action CopyFromTemplate result [1] $self;

  " A "system-wide cleanup" declared as instance action — every caller has
  " to pick an arbitrary instance to invoke it.
  action CleanupOldDrafts result [0..0];   " should be static
}
```
**System scope**: Identical on BTP and S/4HANA on-prem.

---

## RULE: feature-control-static-or-dynamic-where-each-belongs
**Why**: Feature control determines whether a field is read-only, whether an action is enabled, and whether an entity is creatable. Static feature control is evaluated at design time and visible in tooling; dynamic feature control runs in the behavior pool and can react to instance state. Using dynamic where static would do bloats the behavior pool with trivial checks; using static where dynamic is needed gives the UI wrong information.
**Do**:
```bdef
define behavior for ZR_SalesOrder alias SalesOrder
{
  " Static: the rule does not depend on instance state.
  field ( readonly ) SalesOrderUUID, CreatedAt, CreatedBy, LastChangedAt, LastChangedBy;
  field ( mandatory ) Customer;

  " Dynamic: depends on the current OverallStatus of the instance.
  action ( features : instance ) Block result [1] $self;
  action ( features : instance ) Unblock result [1] $self;

  field ( features : instance ) Customer;   " e.g. read-only once order is released
}

" In the behavior pool:
METHOD get_instance_features.
  READ ENTITIES OF zr_salesorder IN LOCAL MODE
    ENTITY SalesOrder
       FIELDS ( OverallStatus )
       WITH CORRESPONDING #( keys )
    RESULT DATA(orders).

  result = VALUE #( FOR order IN orders
                    ( %tky                = order-%tky
                      %action-Block       = COND #( WHEN order-OverallStatus = status_open
                                                    THEN if_abap_behv=>fc-o-enabled
                                                    ELSE if_abap_behv=>fc-o-disabled )
                      %action-Unblock     = COND #( WHEN order-OverallStatus = status_blocked
                                                    THEN if_abap_behv=>fc-o-enabled
                                                    ELSE if_abap_behv=>fc-o-disabled )
                      %field-Customer     = COND #( WHEN order-OverallStatus = status_open
                                                    THEN if_abap_behv=>fc-f-read_only
                                                    ELSE if_abap_behv=>fc-f-mandatory ) ) ).
ENDMETHOD.
```
**Avoid**:
```bdef
" Dynamic feature control for a rule that does not depend on instance state —
" UUID is ALWAYS read-only. This runs the behavior pool on every UI refresh
" for no reason.
field ( features : instance ) SalesOrderUUID;

" Static read-only for a field whose editability depends on status —
" the UI will permanently show the field as read-only even when it should be editable.
field ( readonly ) Customer;
```
**System scope**: Identical on BTP and S/4HANA on-prem.

---

## RULE: cds-layering-interface-then-projection-then-consumption
**Why**: A CDS view that mixes data shaping, business logic, and UI annotations cannot be reused, refactored, or tested. The interface/projection/consumption split is non-negotiable: it lets the same data feed an OData service, an analytical query, and another internal consumer without duplicating SQL.
**Do**:
```cds
" Layer 1 — Interface entity. Pure data shape. Stable contract. Reused everywhere.
@AbapCatalog.viewEnhancementCategory: [#NONE]
@AccessControl.authorizationCheck: #CHECK
@EndUserText.label: 'Sales Order — Interface'
@Metadata.ignorePropagatedAnnotations: true
@VDM.viewType: #BASIC
define view entity ZI_SalesOrder
  as select from zsalesorder as SalesOrder
  composition [0..*] of ZI_SalesOrderItem as _Items
  association [1]    to I_Customer        as _Customer on $projection.Customer = _Customer.Customer
{
  key SalesOrderUUID,
      SalesOrder,
      Customer,
      OverallStatus,
      _Customer,
      _Items
}

" Layer 2 — Projection. Structural reshape for one consumer. No business logic.
@AccessControl.authorizationCheck: #CHECK
@EndUserText.label: 'Sales Order — Projection'
@Metadata.allowExtensions: true
define root view entity ZR_SalesOrder
  provider contract transactional_query
  as projection on ZI_SalesOrder
{
  key SalesOrderUUID,
      SalesOrder,
      Customer,
      OverallStatus,
      _Customer,
      _Items : redirected to composition child ZR_SalesOrderItem
}

" Layer 3 — Consumption. UI/OData annotations live here, nowhere else.
@AccessControl.authorizationCheck: #CHECK
@EndUserText.label: 'Sales Order — Consumption'
@Metadata.allowExtensions: true
@UI.headerInfo: { typeName: 'Sales Order', typeNamePlural: 'Sales Orders' }
define root view entity ZC_SalesOrder
  provider contract transactional_query
  as projection on ZR_SalesOrder
{
  key SalesOrderUUID,
      @UI.lineItem: [{ position: 10 }]
      SalesOrder,
      ...
}
```
**Avoid**:
```cds
" One view doing everything: SQL, business logic, UI annotations.
" Cannot be reused, cannot be safely refactored, every consumer pays for every annotation.
@AccessControl.authorizationCheck: #CHECK
@UI.headerInfo: { typeName: 'Sales Order' }
define view entity ZC_SalesOrder_EVERYTHING
  as select from vbak as SalesOrder       " also: direct table SELECT — see released-apis-only
  inner join vbap as Item on SalesOrder.vbeln = Item.vbeln
{
  key SalesOrder.vbeln                                                      as SalesOrderUUID,
      SalesOrder.kunnr                                                      as Customer,
      case when SalesOrder.gbstk = 'C' then 'X' else '' end                 as IsClosed,   " logic in interface
      @UI.lineItem: [{ position: 10 }]                                                       " UI in interface
      SalesOrder.netwr                                                      as NetAmount
}
```
**System scope**: Identical on BTP and S/4HANA on-prem.

---

## RULE: interface-entity-required-annotations
**Why**: Interface entities are the long-term contract for every downstream consumer. Missing `@AccessControl.authorizationCheck` opens an authorization hole; a missing `@EndUserText.label` leaves tooling showing the raw name; missing `@VDM.viewType` makes the entity invisible to SAP's own tooling.
**Do**:
```cds
@AbapCatalog.viewEnhancementCategory: [#NONE]
@AccessControl.authorizationCheck: #CHECK
@EndUserText.label: 'Sales Order — Interface'
@Metadata.ignorePropagatedAnnotations: true
@VDM.viewType: #BASIC
define view entity ZI_SalesOrder
  as select from zsalesorder as SalesOrder
{
  key SalesOrderUUID,
      SalesOrder,
      Customer,
      OverallStatus
}
```
**Avoid**:
```cds
" Missing authorization check — every caller bypasses authority by default.
" Missing label — tooling shows the raw name.
define view entity ZI_SalesOrder
  as select from zsalesorder as SalesOrder
{
  key SalesOrderUUID,
      SalesOrder,
      Customer
}
```
**System scope**: Identical on BTP and S/4HANA on-prem. `@AbapCatalog.sqlViewName` is **not** used on view entities — it belongs to legacy DDL views (`define view`), which are forbidden in ABAP Cloud. Always use `define view entity`. Do **not** copy `@AbapCatalog.compiler.compareFilter` or `@AbapCatalog.preserveKey` from older DDIC-based views: per the ABAP Keyword Documentation `compareFilter` is "not required and not allowed" in view entities (the filter is compared implicitly), and `preserveKey` is obsolete (it defined the key of the CDS-managed DDIC view that view entities do not have). `@AbapCatalog.viewEnhancementCategory` is allowed on view entities. For the access-control value, see `access-control-on-every-entry-point-entity` (`#MANDATORY` where the entity must never be readable without a DCL).
**ATC**: SAP standard ATC — *CDS: Mandatory annotations*

---

## RULE: projection-views-contain-no-business-logic
**Why**: A projection view's job is to expose a tailored shape of an interface view to one consumer (a RAP service, an OData service, an analytical query). The moment a projection adds a case expression, a join, or a calculated field, it stops being a projection and becomes a hidden second interface — invisible to other consumers and impossible to evolve.
**Do**:
```cds
" Pure structural mapping. Field selection, aliases, redirected associations only.
@AccessControl.authorizationCheck: #CHECK
define root view entity ZR_SalesOrder
  provider contract transactional_query
  as projection on ZI_SalesOrder
{
  key SalesOrderUUID,
      SalesOrder,
      Customer,
      OverallStatus,
      GrossAmount,
      Currency,
      _Items : redirected to composition child ZR_SalesOrderItem,
      _Customer
}
```
**Avoid**:
```cds
" Joins, case expressions, computed fields, currency conversion — none of this
" belongs in a projection. Move it to the interface layer or a dedicated calculation view.
@AccessControl.authorizationCheck: #CHECK
define root view entity ZR_SalesOrder
  provider contract transactional_query
  as projection on ZI_SalesOrder
  inner join I_Customer as Customer
    on $projection.Customer = Customer.Customer       " join in projection
{
  key SalesOrderUUID,
      SalesOrder,
      $projection.Customer,
      case when $projection.OverallStatus = 'C'        " logic in projection
           then 'X' else '' end as IsClosed,
      currency_conversion(                              " calculation in projection
        amount => $projection.GrossAmount,
        source_currency => $projection.Currency,
        target_currency => cast( 'EUR' as abap.cuky ) ) as GrossAmountEUR
}
```
**System scope**: Identical on BTP and S/4HANA on-prem.

---

## RULE: composition-for-children-association-for-references
**Why**: `composition` declares a parent-owns-child relationship — the lifecycle, locking, draft, and authorization of the child follow the root. `association` declares a non-owning reference. Using association where composition is needed breaks draft and lock handling silently; using composition where association is needed creates phantom ownership of data the BO does not own.
**Do**:
```cds
define view entity ZI_SalesOrder
  as select from zsalesorder as SalesOrder
  composition [0..*] of ZI_SalesOrderItem as _Items          " owned children
  association [1]    to I_Customer        as _Customer       " reference to another BO
                       on $projection.Customer = _Customer.Customer
{
  key SalesOrderUUID,
      SalesOrder,
      Customer,
      _Items,
      _Customer
}

" In the BDEF: declare the composition child relationship
define behavior for ZI_SalesOrder alias SalesOrder
{
  association _Items { create; with draft; }
}
```
**Avoid**:
```cds
" Items modelled as association — items will not be locked with the order,
" will not be part of the draft, will not respect parent authorization.
define view entity ZI_SalesOrder
  as select from zsalesorder as SalesOrder
  association [0..*] to ZI_SalesOrderItem as _Items
                       on $projection.SalesOrderUUID = _Items.SalesOrderUUID
{
  key SalesOrderUUID,
      _Items
}

" Customer modelled as composition — implies SalesOrder owns Customer,
" which is wrong and breaks downstream when another BO also "owns" the Customer.
define view entity ZI_SalesOrder
  as select from zsalesorder as SalesOrder
  composition [1] of I_Customer as _Customer
{
  key SalesOrderUUID,
      _Customer
}
```
**System scope**: Identical on BTP and S/4HANA on-prem.

---

## RULE: access-control-on-every-entry-point-entity
**Why**: CDS access control is evaluated only for the entity that ABAP SQL (or a service framework) reads directly. It is **not** inherited by an entity that selects from a protected one, so a new view or projection on top of a protected interface view silently returns every row unless it has an access control of its own. Unprotected entry points are an authorization hole that no ATC check on the interface view can see.
**Do**:
```cds
" Interface entity: MANDATORY makes a missing or deleted DCL a runtime error instead of a silent gap.
@AccessControl.authorizationCheck: #MANDATORY
@EndUserText.label: 'Sales Order — Interface'
define view entity ZI_SalesOrder
  as select from zsalesorder as SalesOrder
{
  key SalesOrderUUID,
      SalesOrder,
      SalesOrganization,
      Customer
}
```
```cds
@EndUserText.label: 'Access control for ZI_SalesOrder'
@MappingRole: true
define role ZI_SalesOrder
{
  grant select on ZI_SalesOrder
    where ( SalesOrganization ) = aspect pfcg_auth( ZSALESORG, SALESORG, ACTVT = '03' );
}
```
```cds
" Projection on top: reuse the conditions 1:1 instead of copying them.
@EndUserText.label: 'Access control for ZR_SalesOrder'
@MappingRole: true
define role ZR_SalesOrder
{
  grant select on ZR_SalesOrder
    where inheriting conditions from entity ZI_SalesOrder;
}
```
**Avoid**:
```cds
" #CHECK only warns when no DCL exists, and #NOT_REQUIRED (the default) does not even warn.
" The projection has no DCL, so the service returns rows of every sales organization.
@AccessControl.authorizationCheck: #NOT_REQUIRED
define root view entity ZR_SalesOrder
  provider contract transactional_query
  as projection on ZI_SalesOrder
{
  key SalesOrderUUID,
      SalesOrder,
      SalesOrganization,
      Customer
}
```
**System scope**: Identical on BTP and S/4HANA on-prem. `#NOT_ALLOWED` is correct only for technical entities where access control would be harmful (for example a value-list helper with no business data); say so in a comment. Access control is off for user `SAP*` (emergency mode) and for ABAP SQL with `PRIVILEGED ACCESS`: never use `PRIVILEGED ACCESS` to make a missing DCL "work". Keep classic authority checks for start authorizations and use DCL for row-level protection. The DCL syntax above follows the ABAP keyword documentation (`DEFINE ROLE`, PFCG conditions, `INHERITING CONDITIONS FROM ENTITY`) and is **not verified against a live system**: confirm it in ADT before relying on it, and check the authorization object name exists in your system.
**ATC**: SAP standard ATC — *CDS: Mandatory annotations* flags a missing `@AccessControl.authorizationCheck`. It does not detect a projection that lacks its own DCL.

---

## RULE: associations-declare-cardinality-and-stay-exposed
**Why**: An association is only turned into a join when a path expression uses it, so exposing associations costs nothing and lets each consumer pay only for what it reads. A join written into the view makes every consumer pay for it. An association without a declared cardinality defaults to *many to one*, which is wrong for a to-many target and then either blocks path expressions in `WHERE` or returns duplicated rows.
**Do**:
```cds
@AccessControl.authorizationCheck: #MANDATORY
@EndUserText.label: 'Sales Order Item — Interface'
define view entity ZI_SalesOrderItem
  as select from zsalesorderitem as Item
  association to parent ZI_SalesOrder as _SalesOrder
    on $projection.SalesOrderUUID = _SalesOrder.SalesOrderUUID
  association of many to one I_Product as _Product
    on $projection.Product = _Product.Product
{
  key SalesOrderItemUUID,
      SalesOrderUUID,
      Product,
      _SalesOrder,
      _Product
}
```
**Avoid**:
```cds
" Join instead of association: every reader of this view pays for the product join.
" No cardinality on the association: defaults to many-to-one, which is wrong for a to-many target.
@AccessControl.authorizationCheck: #MANDATORY
@EndUserText.label: 'Sales Order Item — Interface'
define view entity ZI_SalesOrderItem
  as select from zsalesorderitem as Item
    inner join I_Product as Product
      on Item.Product = Product.Product
  association to ZI_SalesOrderSchedule as _Schedule
    on $projection.SalesOrderItemUUID = _Schedule.SalesOrderItemUUID
{
  key Item.SalesOrderItemUUID,
      Item.Product,
      Product.ProductType
}
```
**System scope**: Identical on BTP and S/4HANA on-prem. Write the cardinality in words (`association of many to one`, `of one to many`): the keyword documentation recommends it over the bracket form. An exposed association needs the fields of its `ON` condition in the select list. An association whose target is a **projection view** cannot be used in a path expression, so point associations at interface entities. Use a join only when the data truly belongs in every row of the result (an inner join that filters rows, or a union).
**ATC**: none known for cardinality; the syntax check reports the unexposed `ON` fields.

---

## RULE: amounts-and-quantities-carry-currency-or-unit-reference
**Why**: An amount is stored as a bare number and only the currency key tells how many decimals it has and what it means; a quantity is the same with its unit. Without the reference annotation, an amount or quantity shown in Fiori, exposed through OData, or used in an expression is formatted with default decimals and can be summed across currencies without notice.
**Do**:
```cds
@AccessControl.authorizationCheck: #MANDATORY
@EndUserText.label: 'Sales Order Item — Interface'
define view entity ZI_SalesOrderItem
  as select from zsalesorderitem as Item
{
  key SalesOrderItemUUID,
      @Semantics.amount.currencyCode: 'TransactionCurrency'
      NetAmount,
      TransactionCurrency,
      @Semantics.quantity.unitOfMeasure: 'OrderQuantityUnit'
      OrderQuantity,
      OrderQuantityUnit
}
```
**Avoid**:
```cds
" NetAmount and OrderQuantity have no reference: the consumer cannot tell the currency or
" unit, and both reference fields are missing from the projection list as well.
@AccessControl.authorizationCheck: #MANDATORY
@EndUserText.label: 'Sales Order Item — Interface'
define view entity ZI_SalesOrderItem
  as select from zsalesorderitem as Item
{
  key SalesOrderItemUUID,
      NetAmount,
      OrderQuantity
}
```
**System scope**: Identical on BTP and S/4HANA on-prem. For the database type `CURR` the reference is mandatory; for other numeric types it is what makes the field an amount. Reference annotations are propagated through view entities that select from tables or other CDS entities, but **keep the currency or unit field in every projection list**, or the reference breaks. Never add or compare amounts in different currencies: convert first with `currency_conversion`.
**ATC**: none known; per the keyword documentation the CDS syntax check itself requires the reference for a `CURR` field.

---

## RULE: every-behavior-class-has-abap-unit-with-cds-test-doubles
**Why**: A RAP behavior implementation that has no test cannot be safely changed, and the framework will not catch logic errors in determinations and validations — only syntax errors. ABAP Unit tests must live in the same include as the implementation, must use the CDS test double framework for the data they read and an SQL test double for the BO's persistence table, so nothing touches live data, and must never assume any specific row exists in the database.
**Do**:
```abap
" Local test class in the same include as the behavior pool
CLASS ltc_validate_customer DEFINITION FINAL FOR TESTING
  DURATION SHORT
  RISK LEVEL HARMLESS.

  PRIVATE SECTION.
    CLASS-DATA cds_test_environment TYPE REF TO if_cds_test_environment.
    CLASS-DATA sql_test_environment TYPE REF TO if_osql_test_environment.
    CLASS-METHODS class_setup.
    CLASS-METHODS class_teardown.

    METHODS setup.
    METHODS teardown.

    METHODS reject_unknown_customer FOR TESTING.
    METHODS accept_known_customer   FOR TESTING.
ENDCLASS.

CLASS ltc_validate_customer IMPLEMENTATION.

  METHOD class_setup.
    cds_test_environment = cl_cds_test_environment=>create(
      i_for_entity = 'ZI_SalesOrder'
      i_dependency_list = VALUE #( ( name = 'I_Customer' type = 'CDS_VIEW' ) ) ).
    " the BO's persistence table is doubled too, so COMMIT ENTITIES never writes to the system
    sql_test_environment = cl_osql_test_environment=>create(
      i_dependency_list = VALUE #( ( 'ZSALESORDER' ) ) ).
  ENDMETHOD.

  METHOD class_teardown.
    cds_test_environment->destroy( ).
    sql_test_environment->destroy( ).
  ENDMETHOD.

  METHOD setup.
    cds_test_environment->clear_doubles( ).
    sql_test_environment->clear_doubles( ).
  ENDMETHOD.

  METHOD teardown.
    ROLLBACK ENTITIES.
  ENDMETHOD.

  METHOD reject_unknown_customer.
    " given — customer 1000 exists in the test double, 9999 does not
    cds_test_environment->insert_test_data( VALUE i_customer( ( customer = '1000' ) ) ).

    " when
    MODIFY ENTITIES OF zr_salesorder
      ENTITY SalesOrder
         CREATE FIELDS ( SalesOrder Customer )
           WITH VALUE #( ( %cid     = 'C1'
                           SalesOrder = '4711'
                           Customer = '9999' ) )       " unknown
      MAPPED   DATA(mapped)
      FAILED   DATA(failed)
      REPORTED DATA(reported).

    " validations run in the save sequence: evaluate the COMMIT response, not the MODIFY response
    COMMIT ENTITIES RESPONSE OF zr_salesorder
      FAILED   DATA(commit_failed)
      REPORTED DATA(commit_reported).

    " then — the tested instance failed; only this validation can have rejected it
    cl_abap_unit_assert=>assert_equals( exp = 1 act = lines( commit_failed-salesorder ) ).
    cl_abap_unit_assert=>assert_equals( exp = '4711' act = commit_failed-salesorder[ 1 ]-salesorder ).
    cl_abap_unit_assert=>assert_not_initial( commit_reported-salesorder ).
  ENDMETHOD.

  METHOD accept_known_customer.
    cds_test_environment->insert_test_data( VALUE i_customer( ( customer = '1000' ) ) ).

    MODIFY ENTITIES OF zr_salesorder
      ENTITY SalesOrder
         CREATE FIELDS ( SalesOrder Customer )
           WITH VALUE #( ( %cid     = 'C1'
                           SalesOrder = '4712'
                           Customer = '1000' ) )
      MAPPED   DATA(mapped)
      FAILED   DATA(failed)
      REPORTED DATA(reported).

    COMMIT ENTITIES RESPONSE OF zr_salesorder
      FAILED   DATA(commit_failed)
      REPORTED DATA(commit_reported).

    cl_abap_unit_assert=>assert_initial( failed ).
    cl_abap_unit_assert=>assert_initial( commit_failed ).
  ENDMETHOD.

ENDCLASS.
```
**Avoid**:
```abap
" No test class at all — behavior changes have no safety net.

" Or: a test class that hits the live database directly, depending on the
" presence of customer '1000' in the test system. Breaks the moment the
" test system is refreshed. Cannot run in CI/CD against a clean tenant.
METHOD reject_unknown_customer.
  SELECT SINGLE FROM kna1 FIELDS kunnr WHERE kunnr = '1000' INTO @DATA(exists).
  cl_abap_unit_assert=>assert_not_initial( exists ).
  ...
ENDMETHOD.
```
**System scope**: Identical on BTP and S/4HANA on-prem. The CDS and SQL test double frameworks (`cl_cds_test_environment`, `cl_osql_test_environment`) are available on both.

---

## RULE: no-business-data-in-the-ai-context
**Why**: Everything the agent reads goes into the model's context and usually into the client's logs and history. Table rows, application logs and the variable values in a short dump hold personal and business data (names, addresses, bank details, prices) that must not leave the system, and a test that copies such values turns them into source code that is committed and transported.
**Do**: work from structure and invented data. Read source, DDIC definitions and CDS definitions, never rows; ask the user to describe a data pattern ("two items with the same key") rather than to paste the data. Mask values before pasting a dump or log excerpt, and write test data that is obviously made up:
```abap
METHOD reject_duplicate_item.
  cds_test_environment->insert_test_data( VALUE i_salesorderitem(
    ( salesorder = '9000000001' salesorderitem = '10' material = 'TEST-MAT-01' )
    ( salesorder = '9000000001' salesorderitem = '10' material = 'TEST-MAT-02' ) ) ).
ENDMETHOD.
```
**Avoid**: reading row contents to look at "the bad record", pasting an unmasked dump, or copying real values into a test:
```abap
METHOD reject_duplicate_item.
  " Values copied from a real dump: a real customer's order and a real person's name
  cds_test_environment->insert_test_data( VALUE i_salesorderitem(
    ( salesorder = '0000812345' salesorderitem = '10' material = 'MARIA-SCHMIDT-TEL-0151' ) ) ).
ENDMETHOD.
```
**Tools**: ARC-1 puts row access behind its data scope: `SAPRead type=TABLE_CONTENTS` / `type=TABLE_QUERY`, `SAPQuery` (including `action="application_log"`), `SAPDiagnose action="odata_perf"` and `action="authorization_trace"` all need `SAP_ALLOW_DATA_PREVIEW`, and free-form SQL needs `SAP_ALLOW_FREE_SQL` on top. Leave both off unless the user turns it on for a stated reason, and even then do not read tables that hold personal data. **Dumps are not behind that gate**: in ARC-1 1.13.2 `SAPDiagnose action="dumps"` is classified as a read-scope action, so a read-only connection can still return variable values in a dump detail. Request only the sections the diagnosis needs, do not set `includeFullText`, and tell the user before pasting any of it into a ticket, a test or a commit message. If such data has reached the conversation, say so, do not repeat it, and do not write it to any file.
**System scope**: Identical on BTP and S/4HANA on-prem. Production systems make this stricter, not looser: point the agent at a development or test system only.
**ATC**: none (this is a rule about the agent's own behaviour, not about code)
