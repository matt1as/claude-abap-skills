<!-- GENERATED from clean-abap/RULES.md by scripts/sync_skills.py. Do not edit; edit the source and re-run the script. -->

# Clean ABAP — always-on rules

Universal rules for any modern ABAP work (BTP ABAP Environment or S/4HANA on-prem in ABAP Cloud development model). Derived from the [SAP Clean ABAP styleguide](https://github.com/SAP/styleguides/blob/main/clean-abap/CleanABAP.md), distilled into AI-enforceable form.

**Attribution.** This rule set is adapted from the [SAP Clean ABAP styleguide](https://github.com/SAP/styleguides) © SAP SE, licensed under [CC BY 3.0](https://creativecommons.org/licenses/by/3.0/). Changes were made: the guide's recommendations were selected, condensed, reworded and extended with AI-enforcement criteria and examples. SAP does not endorse this work.

These rules apply **before** the ABAP Cloud / RAP overlay. The overlay refines and extends them — it does not relax them.

When generating or reviewing ABAP, apply every rule below. When two rules appear to conflict, prefer the one with the stronger consequence stated in the **Why** line.

---

## Tooling — ARC-1 MCP server first, official SAP ADT MCP as a supplement

Tool names below are the servers' own (`SAPRead`, …); your client may prefix them (for example `mcp__arc-1__SAPRead`).

- **[`ARC-1`](https://github.com/arc-mcp/arc-1)** — primary server, one system per instance. Reads, searches, analyses dependencies, runs diagnostics (syntax, ABAP Unit, ATC), lints, and — when the operator enables write scope — writes and activates.
- **Official SAP ADT MCP (`abap-adt`, in `SAPSE.adt-vscode`)** — optional supplement, for a capability ARC-1 lacks in the session or as the write path when ARC-1 is read-only. It has no source-read or repository-search tool. Its tools take a `destination` parameter.

**Selection rule: for each capability, call the ARC-1 tool. Fall back only when the ARC-1 tool or action is absent from the session or returns a hard error** (tool not found, logged off, unauthorized). Say which server produced a result when it matters. Never call an action that is not in the `action` enum you were given.

**Detecting whether ARC-1 writes are enabled.** ARC-1 is read-only by default and the gating is observable: when write scope is off, `SAPActivate` is not offered and mutating actions are absent from the `action` enums (a read-only `SAPManage` has no `create_package`). Check what you have before promising a write-back. `SAP_ALLOWED_PACKAGES` (default `$TMP`) can still refuse a write on a `Z*`/`Y*` object even when writes are on — a configuration limit to report, not to retry around.

| Capability | Primary (ARC-1) | Fallback |
|---|---|---|
| Read object source | `SAPRead` (classes: `method="*"` then `method="NAME"`, or `grep=`) | ask the user to paste it |
| Search repository, list a package | `SAPSearch`, `SAPRead type=DEVC` | ask the user |
| Callers / where-used before a signature change | `SAPNavigate action="references"`, `SAPContext action="usages"` | ask the user |
| Run ATC | `SAPDiagnose action="atc"` | `abap-adt` `abap_atc_run` + `abap_atc_get_result` |
| Run ABAP Unit (regression proof after refactor) | `SAPDiagnose action="unittest"` | `abap-adt` `abap_run_unit_tests` |
| Syntax-check refactored source before write-back | `SAPDiagnose action="syntax"` with `source` (a true dry run — safe here, since a refactor touches one object with no pending dependencies) | write, then activate and read the error |
| Write source back | `SAPWrite` (`update`, `edit_method`, …) when write scope is on | `abap-adt` `abap_creation-*`; otherwise hand the diff to the user to paste in ADT |
| Activate | `SAPActivate`; then confirm `SAPRead type=INACTIVE_OBJECTS` is clear | `abap-adt` `abap_activate_objects` |
| Local lint / pretty-print | `SAPLint` | none |

**This table is an observation, not a contract** (ARC-1 tool reference; `SAPSE.adt-vscode` 1.1.1, verified 2026-08). If the live tool list disagrees, **trust the live list** and say the table is out of date.

**A successful `SAPWrite` means "lint passed", never "this compiles".** abaplint blocks on errors (default on; not for `FUNC`); SAP's server-side syntax check is off by default and advisory. Activation is the real gate: read the object back, activate, and confirm `INACTIVE_OBJECTS` is clear.

If no server is connected, both skills still work on **pasted** source. Never invent source or findings.

---

## RULE: use-problem-domain-names
**Why**: Technical or abbreviated names (`lv_tab1`, `l_str`, `it_tab`) force every reader to reverse-engineer intent from usage, slowing reviews and hiding bugs in name/value mismatches.
**Do**:
```abap
DATA(open_sales_orders)        = sales_order_reader->read_open( customer_id ).
DATA(max_retry_count)          = 5.
CONSTANTS status_blocked       TYPE i_salesorder-overallstatus VALUE 'B'.
```
**Avoid**:
```abap
DATA: lt_tab1 TYPE STANDARD TABLE OF zsorder,
      lv_i    TYPE i VALUE 5,
      lc_b    TYPE c LENGTH 1 VALUE 'B'.
```
**ATC**: code pal for ABAP — *Naming Conventions* / *Prefix Notation*

---

## RULE: no-magic-numbers-or-literals
**Why**: A bare `'B'` or `42` in a condition is unsearchable, unexplainable, and impossible to change safely — the next reader has no way to know what else depends on the same value.
**Do**:
```abap
CONSTANTS status_blocked TYPE i_salesorder-overallstatus VALUE 'B'.

IF order-overallstatus = status_blocked.
  RAISE EXCEPTION NEW zcx_order_blocked( order_id = order-salesorder ).
ENDIF.
```
**Avoid**:
```abap
IF order-overallstatus = 'B'.
  RAISE EXCEPTION NEW zcx_order_blocked( order_id = order-salesorder ).
ENDIF.
```
**ATC**: code pal for ABAP — *Magic Number*

---

## RULE: prefer-inline-declarations
**Why**: Up-front `DATA:` blocks separate a variable's declaration from its first use, defeating type inference and making refactoring noisier. Inline declarations make scope obvious and remove unused-variable risk.
**Do**:
```abap
DATA(order) = sales_order_reader->read_single( order_id ).
DATA(line_count) = lines( order-items ).
```
**Avoid**:
```abap
DATA: order      TYPE zsales_order,
      line_count TYPE i.

order      = sales_order_reader->read_single( order_id ).
line_count = lines( order-items ).
```
**ATC**: code pal for ABAP — *Chained Statement Usage*

---

## RULE: no-default-key-on-internal-tables
**Why**: `DEFAULT KEY` builds an implicit key from all non-numeric components — slow, surprising, and silently changing behaviour when fields are added. Always state the key (or `EMPTY KEY`) explicitly.
**Do**:
```abap
DATA orders TYPE SORTED TABLE OF zsales_order
            WITH UNIQUE KEY salesorder.

DATA error_messages TYPE STANDARD TABLE OF string
                    WITH EMPTY KEY.
```
**Avoid**:
```abap
DATA orders          TYPE STANDARD TABLE OF zsales_order WITH DEFAULT KEY.
DATA error_messages  TYPE STANDARD TABLE OF string       WITH DEFAULT KEY.
```
**ATC**: SAP standard ATC — *Internal Table with DEFAULT KEY*

---

## RULE: use-string-templates-not-concatenate
**Why**: `CONCATENATE` with explicit separators is verbose, error-prone, and obscures the intended message structure. String templates show the literal text with variable interpolation in place.
**Do**:
```abap
DATA(message) = |Order { order_id } rejected: status is { status } (expected { expected_status })|.
```
**Avoid**:
```abap
DATA message TYPE string.
CONCATENATE 'Order' order_id 'rejected: status is' status
            'expected' expected_status INTO message SEPARATED BY space.
```
**ATC**: code pal for ABAP — *Prefer String Template to & Operator*

---

## RULE: prefer-is-not-initial-over-negation
**Why**: `NOT ... IS INITIAL` forces a mental double-negation. `IS NOT INITIAL` reads in the same direction as the data flow, with no precedence ambiguity.
**Do**:
```abap
IF order-customer_id IS NOT INITIAL.
  process_customer_order( order ).
ENDIF.

IF line_exists( orders[ salesorder = order_id ] ).
  ...
ENDIF.
```
**Avoid**:
```abap
IF NOT order-customer_id IS INITIAL.
  process_customer_order( order ).
ENDIF.

IF NOT line_exists( orders[ salesorder = order_id ] ).
  RETURN.
ENDIF.
```
**ATC**: code pal for ABAP — *Equals Sign Chaining* / *IS NOT* preference

---

## RULE: prefer-case-over-long-if-elseif
**Why**: A chain of `IF ... ELSEIF ... ELSEIF` on the same variable obscures that the branches are mutually exclusive on a single discriminator, and grows worse with every new case. `CASE` makes exclusivity explicit and lets `WHEN OTHERS` enforce completeness.
**Do**:
```abap
CASE order-overallstatus.
  WHEN status_open.
    process_open_order( order ).
  WHEN status_blocked.
    raise_blocked( order ).
  WHEN status_closed.
    archive_order( order ).
  WHEN OTHERS.
    RAISE EXCEPTION NEW zcx_unknown_status( status = order-overallstatus ).
ENDCASE.
```
**Avoid**:
```abap
IF order-overallstatus = 'O'.
  process_open_order( order ).
ELSEIF order-overallstatus = 'B'.
  raise_blocked( order ).
ELSEIF order-overallstatus = 'C'.
  archive_order( order ).
ENDIF.
```
**ATC**: code pal for ABAP — *Nesting Depth* / *Cyclomatic Complexity*

---

## RULE: use-table-expressions-not-read-table-plus-sy-subrc
**Why**: `READ TABLE ... WITH KEY` followed by `IF sy-subrc = 0` is two statements where one would do, leaks `sy-subrc` into surrounding logic, and is easy to forget. Table expressions express intent directly; `line_exists` and `line_index` cover the presence checks.
**Do**:
```abap
IF line_exists( orders[ salesorder = order_id ] ).
  DATA(order) = orders[ salesorder = order_id ].
  process( order ).
ENDIF.

TRY.
    DATA(order) = orders[ salesorder = order_id ].
  CATCH cx_sy_itab_line_not_found.
    RAISE EXCEPTION NEW zcx_order_not_found( order_id = order_id ).
ENDTRY.
```
**Avoid**:
```abap
DATA order TYPE zsales_order.
READ TABLE orders INTO order WITH KEY salesorder = order_id.
IF sy-subrc = 0.
  process( order ).
ENDIF.
```
**ATC**: SAP standard ATC — *Avoidable READ TABLE*

---

## RULE: methods-do-one-thing-and-stay-small
**Why**: A method that does more than one thing cannot be named accurately, cannot be tested in isolation, and grows beyond what a reviewer can hold in their head. Single-purpose methods are the smallest unit of reuse.
**Do**:
```abap
METHOD release_order.
  validate_order( order ).
  reserve_stock( order ).
  send_release_event( order ).
ENDMETHOD.

METHOD validate_order.
  IF order-quantity <= 0.
    RAISE EXCEPTION NEW zcx_invalid_quantity( order_id = order-salesorder ).
  ENDIF.
ENDMETHOD.
```
**Avoid**:
```abap
METHOD release_order.
  IF order-quantity <= 0.
    RAISE EXCEPTION NEW zcx_invalid_quantity( order_id = order-salesorder ).
  ENDIF.
  SELECT SINGLE * FROM zstock WHERE matnr = @order-material INTO @DATA(stock).
  IF stock-quantity < order-quantity. RAISE EXCEPTION NEW zcx_out_of_stock( ). ENDIF.
  UPDATE zstock SET quantity = quantity - @order-quantity WHERE matnr = @order-material.
  cl_bgmc_process_factory=>get_default_factory( )->create( ... ).
ENDMETHOD.
```
**ATC**: code pal for ABAP — *Method Length*

---

## RULE: at-most-three-importing-parameters
**Why**: A method with more than three importing parameters almost always has more than one responsibility. Long parameter lists are easy to call wrong (especially in ABAP where optional parameters can be silently omitted) and resist refactoring.
**Do**:
```abap
METHODS schedule_delivery
  IMPORTING order_id          TYPE zsales_order_id
            requested_date    TYPE dats
            carrier_selection TYPE zcarrier_selection.
```
**Avoid**:
```abap
METHODS schedule_delivery
  IMPORTING order_id            TYPE zsales_order_id
            requested_date      TYPE dats
            carrier_id          TYPE zcarrier_id
            carrier_service     TYPE zcarrier_service
            allow_partial       TYPE abap_bool OPTIONAL
            allow_express       TYPE abap_bool OPTIONAL
            cost_limit          TYPE p LENGTH 13 DECIMALS 2 OPTIONAL
            requested_by_user   TYPE syuname OPTIONAL.
```
**ATC**: code pal for ABAP — *Number of Method Parameters*

---

## RULE: prefer-returning-over-exporting
**Why**: `RETURNING` enables functional call style (`DATA(x) = obj->calc( ... )`), removes a whole class of "I forgot to read the EXPORTING parameter" bugs, and signals that the method has one output instead of several.
**Do**:
```abap
METHODS calculate_total
  IMPORTING order_id     TYPE zsales_order_id
  RETURNING VALUE(total) TYPE zsales_total
  RAISING   zcx_order_not_found.

DATA(total) = calculator->calculate_total( order_id ).
```
**Avoid**:
```abap
METHODS calculate_total
  IMPORTING order_id TYPE zsales_order_id
  EXPORTING total    TYPE zsales_total
            currency TYPE waers
            line_cnt TYPE i.

DATA total    TYPE zsales_total.
DATA currency TYPE waers.
DATA line_cnt TYPE i.
calculator->calculate_total(
  EXPORTING order_id = order_id
  IMPORTING total    = total
            currency = currency
            line_cnt = line_cnt ).
```
**ATC**: code pal for ABAP — *Use RETURNING Instead of EXPORTING*

---

## RULE: class-based-exceptions-not-sy-subrc
**Why**: Class-based exceptions carry context (custom attributes, `previous`, message), force callers to handle them, and survive refactoring. Method-level `sy-subrc` is invisible at the call site, silently zero when not set, and quietly forgotten.
**Do**:
```abap
METHODS read_single
  IMPORTING order_id      TYPE zsales_order_id
  RETURNING VALUE(result) TYPE zsales_order
  RAISING   zcx_order_not_found.

TRY.
    DATA(order) = sales_order_reader->read_single( order_id ).
  CATCH zcx_order_not_found INTO DATA(error).
    log->error( error->get_text( ) ).
    RAISE EXCEPTION NEW zcx_order_processing_failed( previous = error ).
ENDTRY.
```
**Avoid**:
```abap
sales_order_reader->read_single(
  EXPORTING order_id = order_id
  IMPORTING result   = DATA(order)
            ev_subrc = DATA(subrc) ).
IF subrc <> 0. RETURN. ENDIF.
```
**ATC**: SAP standard ATC — *Check on SY-SUBRC after Method Call*

---

## RULE: catch-specific-exceptions-not-cx-root
**Why**: `CATCH cx_root` swallows everything including programming errors and resource exhaustion, hiding the bug you would otherwise have caught in test. A specific catch documents which failures the code is actually prepared to handle.
**Do**:
```abap
TRY.
    DATA(order) = sales_order_reader->read_single( order_id ).
  CATCH zcx_order_not_found INTO DATA(not_found).
    log_warning( not_found->get_text( ) ).
  CATCH zcx_order_locked INTO DATA(locked).
    retry_later( locked->lock_owner ).
ENDTRY.
```
**Avoid**:
```abap
TRY.
    DATA(order) = sales_order_reader->read_single( order_id ).
  CATCH cx_root.
    " what just happened? we will never know
ENDTRY.
```
**ATC**: SAP standard ATC — *CATCH for too generic exception class CX_ROOT*

---

## RULE: final-classes-and-private-members-by-default
**Why**: Non-`FINAL` classes invite subclassing that was never designed for; public attributes invite coupling that survives forever. `FINAL` and `PRIVATE` by default mean every relaxation is an explicit design decision instead of an accident.
**Do**:
```abap
CLASS zcl_sales_order_processor DEFINITION
  PUBLIC FINAL
  CREATE PRIVATE.

  PUBLIC SECTION.
    INTERFACES zif_sales_order_processor.
    CLASS-METHODS create
      RETURNING VALUE(result) TYPE REF TO zif_sales_order_processor.

  PRIVATE SECTION.
    DATA reader TYPE REF TO zif_sales_order_reader.
    METHODS validate IMPORTING order TYPE zsales_order
                     RAISING   zcx_invalid_order.
ENDCLASS.
```
**Avoid**:
```abap
CLASS zcl_sales_order_processor DEFINITION
  PUBLIC
  CREATE PUBLIC.

  PUBLIC SECTION.
    DATA reader TYPE REF TO zif_sales_order_reader.
    METHODS process.
    METHODS validate.
    METHODS reserve_stock.
ENDCLASS.
```
**ATC**: code pal for ABAP — *Final Class*

---

## RULE: prefer-new-over-create-object
**Why**: `NEW` is the modern constructor expression, composes inside functional calls, and matches every other modern ABAP construct. `CREATE OBJECT` is a relic that requires a separate variable declaration and reads as if it were a 2010 program.
**Do**:
```abap
DATA(processor) = NEW zcl_sales_order_processor( reader = sales_order_reader
                                                 log    = application_log ).

response = NEW zcl_response( status = 200 body = payload ).
```
**Avoid**:
```abap
DATA processor TYPE REF TO zcl_sales_order_processor.
CREATE OBJECT processor
  EXPORTING reader = sales_order_reader
            log    = application_log.
```
**ATC**: code pal for ABAP — *CREATE OBJECT Statement Usage*

---

## RULE: stable-package-interfaces-no-cycles
**Why**: Package interfaces are the only contract other packages may rely on. A dependency cycle or a read that skips the interface makes a package impossible to change, test, or transport on its own — and in ABAP Cloud, the package check turns it into a hard error rather than a style point.
**Do**:
```
Z_SALES_ORDER_API    (package interface: zif_sales_order_api, zcx_sales_order_error)
   ▲ uses
Z_SALES_ORDER_APP    (application layer: behavior pools, services)
   ▲ uses
Z_SALES_ORDER_UI     (UI layer: service definitions, bindings)
```
Dependencies point one way only (UI → application → API). Anything another package needs is published **explicitly** in the package's interface; everything else stays hidden.
**Avoid**:
```
Z_SALES_ORDER_APP  →  Z_SALES_ORDER_UI     (upward: application reads a UI-layer object)
Z_SALES_ORDER_UI   →  Z_SALES_ORDER_APP    (cycle: the two packages now depend on each other)
Z_BILLING          →  Z_SALES_ORDER_APP    (cross-layer read of an object that is not in a package interface)
```
**ATC**: SAP standard ATC — *Package Check* (use of objects that are not visible through a package interface)

---

## RULE: prefer-string-functions-over-condense-shift
**Why**: `CONDENSE`, `SHIFT` and friends modify the variable in place, so the original value is lost and the result cannot be used inside an expression. String functions return a new value, compose in string templates and `COND`/`SWITCH`, and make the data flow obvious.
**Do**:
```abap
DATA(clean_name)   = condense( val = customer_name ).
DATA(without_zero) = shift_left( val = material_number sub = `0` ).
DATA(label)        = |{ to_upper( condense( val = category ) ) }: { description }|.
DATA(masked)       = replace( val = iban sub = substring( val = iban off = 4 ) with = `****` ).
```
**Avoid**:
```abap
DATA(clean_name) = customer_name.
CONDENSE clean_name.

DATA(without_zero) = material_number.
SHIFT without_zero LEFT DELETING LEADING '0'.
```
**ATC**: none dedicated — code pal for ABAP *Obsolete Statement* covers related legacy string statements (check the variant you run)

---

## RULE: use-packed-numbers-for-money-never-float
**Why**: Binary floating point (`f`) cannot represent most decimal fractions exactly, so sums of currency amounts drift by fractions of a cent and comparisons with `=` fail unpredictably. Amounts need exact decimal arithmetic.
**Do**:
```abap
TYPES ty_amount TYPE p LENGTH 15 DECIMALS 2.

DATA(net_amount)   = CONV ty_amount( '100.10' ).
DATA(tax_amount)   = CONV ty_amount( net_amount * '0.19' ).
DATA(gross_amount) = net_amount + tax_amount.
```
In CDS and RAP, declare amounts with the released currency-amount types and annotate the currency reference (`@Semantics.amount.currencyCode`) instead of defining your own.
**Avoid**:
```abap
DATA net_amount   TYPE f VALUE '100.10'.
DATA gross_amount TYPE f.
gross_amount = net_amount * '1.19'.   " 119.18999999999999…
```
**ATC**: none dedicated — flag every `TYPE f` that holds a monetary or quantity value during review

---

## RULE: prefer-rtti-classes-over-describe-field
**Why**: `DESCRIBE FIELD` returns one attribute per statement into separate variables and cannot describe structures, tables, or references in a uniform way. The RTTI classes return one typed object that answers every question and works for any data object.
**Do**:
```abap
DATA(type_descr) = cl_abap_typedescr=>describe_by_data( value ).

IF type_descr->kind = cl_abap_typedescr=>kind_struct.
  DATA(components) = CAST cl_abap_structdescr( type_descr )->get_components( ).
ENDIF.
```
**Avoid**:
```abap
DATA: field_type TYPE c LENGTH 1,
      field_len  TYPE i.
DESCRIBE FIELD value TYPE field_type LENGTH field_len IN CHARACTER MODE.
```
**ATC**: none dedicated — verify the class is released (C1) on your target system before use

---

## RULE: one-exception-class-per-concern-with-context
**Why**: A single catch-all exception class with a free-text message forces callers to parse strings to decide what to do. One class per failure concern lets callers catch exactly what they can handle, and typed attributes carry the context (which order, which field) without string parsing.
**Do**:
```abap
CLASS zcx_order_blocked DEFINITION PUBLIC
  INHERITING FROM cx_static_check FINAL CREATE PUBLIC.
  PUBLIC SECTION.
    INTERFACES if_t100_message.
    DATA order_id TYPE i_salesorder-salesorder READ-ONLY.
    METHODS constructor
      IMPORTING textid   LIKE if_t100_message=>t100key OPTIONAL
                previous LIKE previous                 OPTIONAL
                order_id TYPE i_salesorder-salesorder  OPTIONAL.
ENDCLASS.

CLASS zcx_order_blocked IMPLEMENTATION.
  METHOD constructor.
    super->constructor( previous = previous ).
    me->order_id = order_id.
    CLEAR me->textid.
    IF textid IS INITIAL.
      if_t100_message~t100key = if_t100_message=>default_textid.
    ELSE.
      if_t100_message~t100key = textid.
    ENDIF.
  ENDMETHOD.
ENDCLASS.

" Caller can react to the concern and read the context
TRY.
    processor->release( order_id ).
  CATCH zcx_order_blocked INTO DATA(blocked).
    log->add( |Order { blocked->order_id } is blocked| ).
ENDTRY.
```
**Avoid**:
```abap
" One class for everything; the reason exists only as text
RAISE EXCEPTION TYPE zcx_error
  EXPORTING text = |Order { order_id } is blocked|.
```
**ATC**: none dedicated — see also `class-based-exceptions-not-sy-subrc` and `catch-specific-exceptions-not-cx-root`
