# Disclosing go-swagger-defects.md as GitHub issues (2026-12-27)

Recheck on master e5e131b51 (after #3638). Binary `swagger-merged`. Scratch:
`/home/fred/tmp/claude-1000/s/894382111625/scratchpad/defects-recheck.oDlT` (`g.sh <name> <kind> <spec> [flags]`,
reduced specs `*.yml`/`*.yaml`, round-trip tests `out/*/models/rt_test.go`).

ID collision: go-swagger-defects.md has D33 = `x-go-type` with a strfmt type; the polymorphism review used D33 for the
base-name payload and went on to D42. Below, "D33s" is the strfmt one; the review IDs keep their own meaning.

## Still reproduces, no issue yet

| ID | Defect | Observed on master | Track |
|---|---|---|---|
| D30 (= D25) | `items` on `type: object` panics in `NewSliceBranch` (invalid spec, `--skip-validation`) | panic: nil pointer dereference (1238) | v0.x, crash |
| D31b | two inline item types get the same hoisted name: one property gets the other's type | `BlueprintInputs []*ClusterBlueprintInputsItems0` holds `referenceConfiguration`; `propertyValue` lost (6/6 runs same) | v0.x, wrong output |
| D32 | `--with-expand`: enum of a property nested in an inline allOf: validator undeclared, or another property's | 1479-part: `m.validateIsolationEnum undefined` | v0.x, no build |
| D33s | `x-go-type` with a strfmt type never generates | `package aliased as "strfmtext" points to different packages` | v0.x |
| D9 | required `$ref` to `x-go-type` with `hints.kind: interface` calls `Validate` | `m.Ext.Validate undefined (type io.Reader ...)` | v0.x (workaround `noValidation: true`) |
| D19 | an operation without operationId is replaced by one whose operationId equals its generated name | `GET /a` (operationId `GetItems`) dropped; only `GET /items` served | v0.x, silent |
| D22 | security schemes `my-key` and `my_key` both give `MyKeyAuth` | 5 errors, `MyKeyAuth redeclared` | v0.x |
| D38 | `--struct-tags yaml`: embedded allOf member has no `yaml:",inline"` | YAML `named:\n    name: box\nsize: 2` | v0.x |
| D41 | subtype marshals `null` for an empty anonymous allOf member and for unset inherited arrays | `{"BooleanSchemaAllOf1":null,"enum":null,"kind":"BooleanSchema"}` | v0.x |
| D29 | full flatten generates an unused model for a shared response's inline schema | `responses_problem_schema.go` used nowhere | low (harmless) |
| D37 | minimal flatten of 1767: invalid recursive type | `invalid recursive type: Identifier refers to itself` (+3) | not analysed |
| D27 | subtype with its own, different discriminator field | `undefined: sub` (3 errors) | v2 (per-level discriminator) |
| D14 | `generate cli` with a discriminator | 7 errors, `invalid composite literal type models.Pet` | cli rethink |
| D20 | `generate cli` without discriminator: array default `[]any{…}` (1753, 2096); redeclared flag funcs (733); `undefined: formats` (2306, 26 errors) | as listed | cli rethink |

## Already an issue

D7 / D31a → #3642 · D8 → #1561 · D28, D36 → #3640 · D34 → #2269 · A2 → #3641 · D42 → #3643 · D33 (review) → #3639 ·
objects without properties (duplicate keys) → #1880, the rest documented in `mapping.md#object-as-map`.

## Fixed by #3638

D18 / A1, A3 (a3.yaml builds), D35, D39, D40, D26 (earlier, v0.39.0).

## Decisions and drafts (2026-12-27)

- Fred: each new issue carries a reproducer; D29 goes in as `future/maybe`.
- D29: no `--prune-unused` flag exists (`--prune` is for `generate spec` only). `--with-flatten=remove-unused` with
  `--with-flatten=full`, in either order, drops `responses_problem_schema.go`; the server builds.
- D37 analysed: inline objects of a self-referencing type render as nested struct values; full flatten builds. Known
  failure in `hack/codegen-testdata.yaml` (`knownFlattenMinimalFailure`). Drafted as `v2` (pointer rendering).
- D32 also fails without `--with-expand` (default minimal flatten).
- cli: drafted one issue per cause (D14, D20a array default, D20b function name clash, D20c `formats` tag alias).
- Opened 2026-12-27 as #3646–#3661 (numbers in go-swagger-defects.md). Drafts: [defects-disclosure/issues.md](defects-disclosure/issues.md) (16 issues, built by `issues.py` from
  `specs/`). Every workaround in it was run on master.
