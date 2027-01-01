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

1. **Parse the BDEF.** Collect: root and child entity names and aliases, the persistent table / CDS data source, the strategy (`managed` or `unmanaged`), draft or not, the key fields, every `validation` with its trigger (`on save`, fields), and every `mandatory` or `readonly` field.
2. **Resolve the dependency list.** Read the root CDS view and follow `select from` and associations used by the validations. Each data source the validation logic reads, directly or through the managed persistence, becomes one `i_dependency_list` entry. Use `type = 'CDS_VIEW'` for CDS entities and `type = 'TABLE'` for database tables. Only release-contract-C1 objects may appear here. If a dependency is unreleased, report it instead of faking it.
3. **Plan the tests.** For **each validation**, two methods:
   - `<validation>_fails_when_<condition>`: negative case, asserts the entity key appears in `failed` and a message in `reported`.
   - `<validation>_passes_when_valid`: positive case, asserts `failed` is initial.
   Name the condition after the business meaning, not the field.
4. **Generate the class** using the template below. Every test follows given / when / then.
5. **Flag the gaps.** List what the user must complete: mandatory fields the skeleton could not infer, `<TODO>` test data, and validations for which the behavior pool source was unavailable.

## Output template

Emit one fenced `abap` block, then the gap list. Replace the bracketed parts.

```abap
CLASS ltc_<bo_alias> DEFINITION FINAL FOR TESTING
  DURATION SHORT
  RISK LEVEL HARMLESS.

  PRIVATE SECTION.
    CLASS-DATA cds_test_environment TYPE REF TO if_cds_test_environment.

    CLASS-METHODS class_setup.
    CLASS-METHODS class_teardown.

    METHODS setup.
    METHODS teardown.

    " one pair per validation
    METHODS <validation>_fails_when_<condition> FOR TESTING.
    METHODS <validation>_passes_when_valid      FOR TESTING.
ENDCLASS.

CLASS ltc_<bo_alias> IMPLEMENTATION.

  METHOD class_setup.
    cds_test_environment = cl_cds_test_environment=>create(
      i_for_entity      = '<ROOT_CDS_VIEW>'
      i_dependency_list = VALUE #( ( name = '<DEPENDENCY_1>' type = 'CDS_VIEW' ) ) ).
  ENDMETHOD.

  METHOD class_teardown.
    cds_test_environment->destroy( ).
  ENDMETHOD.

  METHOD setup.
    cds_test_environment->clear_doubles( ).
  ENDMETHOD.

  METHOD teardown.
    ROLLBACK ENTITIES.
  ENDMETHOD.

  METHOD <validation>_fails_when_<condition>.
    " given: test data that violates the validation
    " <TODO: insert_test_data for dependencies, if the validation reads them>

    " when
    MODIFY ENTITIES OF <root_bdef>
      ENTITY <Alias>
        CREATE FIELDS ( <fields> )
          WITH VALUE #( ( %cid = 'C1' <field> = <invalid value> ) )
      MAPPED   DATA(mapped)
      FAILED   DATA(failed)
      REPORTED DATA(reported).

    COMMIT ENTITIES RESPONSE OF <root_bdef>
      FAILED   DATA(commit_failed)
      REPORTED DATA(commit_reported).

    " then
    cl_abap_unit_assert=>assert_not_initial( commit_failed-<alias> ).
    cl_abap_unit_assert=>assert_not_initial( commit_reported-<alias> ).
  ENDMETHOD.

  METHOD <validation>_passes_when_valid.
    " given
    " <TODO: insert_test_data for dependencies>

    " when
    MODIFY ENTITIES OF <root_bdef>
      ENTITY <Alias>
        CREATE FIELDS ( <fields> )
          WITH VALUE #( ( %cid = 'C1' <field> = <valid value> ) )
      MAPPED   DATA(mapped)
      FAILED   DATA(failed)
      REPORTED DATA(reported).

    COMMIT ENTITIES RESPONSE OF <root_bdef>
      FAILED   DATA(commit_failed)
      REPORTED DATA(commit_reported).

    " then
    cl_abap_unit_assert=>assert_initial( failed ).
    cl_abap_unit_assert=>assert_initial( commit_failed ).
  ENDMETHOD.

ENDCLASS.
```

Rules for filling it in:

- Validations with `on save` only run at save time, so the tests `COMMIT ENTITIES` before asserting. A validation triggered on a field change can be asserted from the `MODIFY ENTITIES` response.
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
- Never reference an unreleased SAP object in `i_dependency_list`.
- If the run step is available and the user confirms the test class is activated, run the tests and report failures verbatim. Do not claim the tests pass without a run.
