---
name: rap-bo-tests
description: Generate a paste-ready local ABAP Unit test class for a RAP behavior definition (BDEF), using cl_cds_test_environment for CDS test doubles. One positive and one negative test per validation. Use when the user asks for unit tests, ABAP Unit, or test doubles for a RAP BO, behavior pool, or validation. Output is paste-only; it never writes back. Targets BTP ABAP Environment and S/4HANA on-prem in the ABAP Cloud development model.
license: Apache-2.0
---

# abap-cloud-rap:rap-bo-tests

Generate a local ABAP Unit test class for a RAP business object, derived from its behavior definition.

## What this command does

`rap-bo-design` generates a full RAP stack but never emits tests, and the rule `every-behavior-class-has-abap-unit-with-cds-test-doubles` in `references/RULES.md` requires them. This command closes that gap: it reads a BDEF and produces a **test class skeleton** the user pastes into the behavior pool's local test include (`CCAU`).

**Output is paste-only.** Do not write the test class back to the system: modifying the test include of an existing behavior pool is not something every server supports, and a generated skeleton always needs a human pass on test data first.

Read `references/RULES.md` before generating anything, in particular `every-behavior-class-has-abap-unit-with-cds-test-doubles` and the rules on released APIs. Test doubles must only be created for entities the BO actually depends on.

**Tool routing.** Read the `## Tooling` section in `references/RULES.md` first. This skill is read-only except for an optional test run:

| Step | Primary | Fallback |
|---|---|---|
| Read the BDEF | `arc-1` `SAPRead type=BDEF` | ask the user to paste it |
| Find the BDEF from a name or package | `arc-1` `SAPSearch`, `SAPRead type=DEVC` | ask the user |
| Read the root CDS view and its data sources (for the double list and key fields) | `arc-1` `SAPRead type=DDLS`, `SAPContext action="deps"` | ask the user to paste the DDL source |
| Read the behavior pool, to see which validations are implemented | `arc-1` `SAPRead type=CLAS` | skip; test from the BDEF alone |
| Run the tests once the user has pasted them in and activated | `abap-adt` `abap_run_unit_tests` | `arc-1` `SAPDiagnose action="unittest"` |

Never invent a BDEF, field name, or validation. If neither path yields the BDEF, ask the user to paste it.

## Inputs

1. **The BDEF**: object name, or pasted source.
2. **Target system**: BTP ABAP Environment or S/4HANA on-prem (ABAP Cloud). Ask only if it is unclear; the generated code is identical on both.
3. **Scope**: by default the root entity. Child entities are covered only on request.

## Procedure

1. **Parse the BDEF.** Collect: root and child entity names and aliases, the persistent table / CDS data source, the strategy (`managed` or `unmanaged`), draft or not, the key fields, and every `mandatory` or `readonly` field. Also collect the **operations the entity actually supports** (`create`, `update`, `delete`: a BDEF can omit any of them) and, for every `validation`, its **trigger** (`on save { create; update; field X; }`) and the message it reports, read from the behavior pool when available.
2. **Plan the test doubles.** Two environments, never one:
   - **CDS environment** (`cl_cds_test_environment`) for the root CDS view and every CDS entity or table the validation logic *reads* (`select from`, associations). One `i_dependency_list` entry per data source: `type = 'CDS_VIEW'` for CDS entities, `type = 'TABLE'` for database tables.
   - **SQL environment** (`cl_osql_test_environment`) for the BO's **persistence table**, so the save sequence writes to a double and never to the system.
   Release state: only **SAP-delivered** dependencies need a C1 contract; check them with `SAPRead type=API_STATE`. Objects of the BO's own software component (its persistence table, its own CDS views) need no release contract. If an SAP-delivered dependency is unreleased, report it instead of faking it.
3. **Plan the tests.** For **each validation**, two methods:
   - `<short>_fail`: negative case.
   - `<short>_ok`: positive case.
   **ABAP method names are limited to 30 characters.** Choose a short, unique `<short>` of at most 25 characters for each validation (for example `cust_exists`, not `validateCustomerExists`) and use the identical name in the definition and the implementation. Never append long condition text.
   **Choose the operation the validation actually fires on.** Take the intersection of the entity's supported operations and the validation's trigger. If the trigger is `create`, use `CREATE`. If it is only `update` (or a field change on update), create the instance in the *given* step with valid data and commit it, then `UPDATE` it in the *when* step. If the intersection is empty, do not generate a test for that validation and list it in the gap list.
4. **Generate the class** using the template below. Every test follows given / when / then.
5. **Assert precisely.** Keep every input that belongs to a *different* validation valid, so that only the validation under test can reject. In the negative test, assert the **key of the tested instance** in `failed` and the **specific message** (message class and number, severity error) in `reported`. In the positive test, assert that `failed` and `reported` are both initial. Never assert only "not initial".
6. **Flag the gaps.** List what the user must complete: mandatory fields the skeleton could not infer, `<TODO>` test data, validations skipped in step 3, and validations for which the behavior pool source was unavailable.

## Output template

Emit one fenced `abap` block, then the gap list. Replace the bracketed parts.

<!-- abaplint:skip -->
```abap
CLASS ltc_<bo_alias> DEFINITION FINAL FOR TESTING
  DURATION SHORT
  RISK LEVEL HARMLESS.

  PRIVATE SECTION.
    CLASS-DATA cds_test_environment  TYPE REF TO if_cds_test_environment.
    CLASS-DATA sql_test_environment  TYPE REF TO if_osql_test_environment.

    CLASS-METHODS class_setup.
    CLASS-METHODS class_teardown.

    METHODS setup.
    METHODS teardown.

    " one pair per validation; names at most 30 characters
    METHODS <short>_fail FOR TESTING.
    METHODS <short>_ok   FOR TESTING.
ENDCLASS.

CLASS ltc_<bo_alias> IMPLEMENTATION.

  METHOD class_setup.
    cds_test_environment = cl_cds_test_environment=>create(
      i_for_entity      = '<ROOT_CDS_VIEW>'
      i_dependency_list = VALUE #( ( name = '<DEPENDENCY_1>' type = 'CDS_VIEW' ) ) ).
    sql_test_environment = cl_osql_test_environment=>create(
      i_dependency_list = VALUE #( ( '<PERSISTENCE_TABLE>' ) ) ).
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

  METHOD <short>_fail.
    " given: valid data for every other validation; invalid only for this one
    " <TODO: insert_test_data for dependencies, if the validation reads them>

    " when: an operation the entity supports AND the validation triggers on
    MODIFY ENTITIES OF <root_bdef>
      ENTITY <Alias>
        <CREATE|UPDATE> FIELDS ( <fields> )
          WITH VALUE #( ( <%cid = 'C1' | %key> <field> = <invalid value> ) )
      MAPPED   DATA(mapped)
      FAILED   DATA(failed)
      REPORTED DATA(reported).

    " validations run in the save sequence, so always evaluate the commit response
    COMMIT ENTITIES RESPONSE OF <root_bdef>
      FAILED   DATA(commit_failed)
      REPORTED DATA(commit_reported).

    " then: the tested instance failed, with this validation's message
    cl_abap_unit_assert=>assert_equals( exp = 1 act = lines( commit_failed-<alias> ) ).
    cl_abap_unit_assert=>assert_equals( exp = <expected key> act = commit_failed-<alias>[ 1 ]-<key field> ).
    cl_abap_unit_assert=>assert_true(
      xsdbool( line_exists( commit_reported-<alias>[ %msg = <message object or key for this validation> ] ) ) ).
  ENDMETHOD.

  METHOD <short>_ok.
    " given
    " <TODO: insert_test_data for dependencies>

    " when
    MODIFY ENTITIES OF <root_bdef>
      ENTITY <Alias>
        <CREATE|UPDATE> FIELDS ( <fields> )
          WITH VALUE #( ( <%cid = 'C1' | %key> <field> = <valid value> ) )
      MAPPED   DATA(mapped)
      FAILED   DATA(failed)
      REPORTED DATA(reported).

    COMMIT ENTITIES RESPONSE OF <root_bdef>
      FAILED   DATA(commit_failed)
      REPORTED DATA(commit_reported).

    " then
    cl_abap_unit_assert=>assert_initial( failed ).
    cl_abap_unit_assert=>assert_initial( commit_failed ).
    cl_abap_unit_assert=>assert_initial( commit_reported ).
  ENDMETHOD.

ENDCLASS.
```

Rules for filling it in:

- **Validations run in the save sequence, including field-triggered ones.** A field in the trigger list only decides *when* the validation is scheduled, not *where* it runs. Always assert on the `COMMIT ENTITIES` response, never on the `MODIFY ENTITIES` response alone.
- Where the system supports `COMMIT ENTITIES IN SIMULATION MODE RESPONSE OF ...`, it runs only the early save phase and writes nothing, which keeps the SQL double out of play; prefer it for validation tests and check `sy-subrc` as well. Otherwise use the full `COMMIT ENTITIES` shown above, which is why the persistence table is doubled. Flag in the gap list which variant was used and that it was not run.
- The `<expected key>` / `<message>` placeholders must come from the BDEF and the behavior pool. If the message cannot be determined, say so in the gap list instead of weakening the assertion to "not initial".
- Use the entity's real field names and the BDEF's alias, with correct `%cid`-based creates. For a draft BO, test the active (non-draft) path first and say that draft actions are not covered.
- Never depend on rows existing in the system. Every row the test reads comes from `insert_test_data`.
- Use realistic but obviously synthetic values. Never copy production data into a test.

## Out of scope

Say so explicitly in the gap list instead of guessing:

- Determinations, actions and side effects (a different test shape; offer as a follow-up)
- Integration tests against the OData service
- Authorization checks (`authorization master` needs its own access-control doubles)

## Hard rules

- Output must be paste-only; never call a write, create, or activate tool.
- Never generate a test for a validation that does not exist in the BDEF.
- Never reference an unreleased SAP-delivered object in `i_dependency_list`. Objects of the BO's own software component are not subject to release contracts.
- Never generate a method name longer than 30 characters, or a test operation the entity does not support.
- If the run step is available and the user confirms the test class is activated, run the tests and report failures verbatim. Do not claim the tests pass without a run.
