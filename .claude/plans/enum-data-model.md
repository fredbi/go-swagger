> [!NOTE]
> Last revision: 2026-12-26 — merged in master as #3633 (8790e6a2e), 25 commits. #1672 and #868 closed by the PR;
> #1328 and #861 still open, to close by hand. Left: enum `Default` from its constant, D32, the parked items.

# Enums in the codegen data model

## Summary

Give enums their own part of the codegen data model: a `GenEnum` built in Go, once per schema, parameter, header or items
with an `enum`. Templates render it from one sub-template, instead of six copies that compute names and literals inline.

On that base, land the enum issues together, in small steps that each have a clean regen diff:
custom constant names (`x-go-enum-varnames`), constants for any primitive type (#1672), a values slice built from the
constants with no `init()` (#861), and, opt-in, a named type for an inline enum (#1328, #868).

Work goes on branch `feat/enum-data-model` (worktree `.worktrees/enum-data-model`), off master. Master holds the
release-v039 work; v0.39.0 is not cut yet.

Scope for v0.39.0: steps 1, 2, 3, 4, 6, 9 (done), 5 (named types, joined 2026-12-25) and 8 (docs). Goal (Fred): close
#1672, #1328, #868, #861 fully, not with partial fixes. Enum `Default` from its constant: separate, later.
Codescan side of step 5: parked (see "Parked on codescan").

## Context

**Issues.**

| Issue | Ask | Kind |
|---|---|---|
| #1672 | constants for integer enums (today: string only) | additive |
| #861 | no `init()` + `json.Unmarshal` to build the values slice; use the constants | internal, output changes |
| #1328, #868 | an inline enum gets a named type, like a `$ref`'d one | breaking: field types change |
| #2515 (`v2`) | `MyEnumLovelyDashValue` instead of `MyEnumLovelyValue` | custom names give users the way out |
| #2292 ✅ | list the values (`...EnumValues()`, PR #3618) | merged 2026-12-24 |
| #484 ✅ | `New<Type>`, `Pointer()`, `Default()` on primitive enum types (PR #3593) | merged |
| #2956 ✅ | `$ref`'d enum under `allOf` | on release-v039 |

**Today (master 1b994dc97).**

- The data model carries the raw `Enum []any` (and `ItemsEnum`, `ItemsEnumSchema`), `IsEnumCI`. Nothing else. `checkEnum`
  (`generator/enum.go`) rejects values that don't decode into the Go type.
- `schemavalidator.gotmpl`: 368 of 1312 lines (28%) are enum code, in six near-copies (schema, items, additionalProperties,
  properties, allOf properties, additionalItems). Each copy builds const names in the template
  (`print $gotype (pascalize (cleanupEnumVariant .))`, or model + property + variant), emits consts only for strings,
  and fills a `[]any` from `json.Unmarshal` in `init()`. `schema.gotmpl` adds the #3593 factories.
- Operations: `server/parameter.gotmpl` passes `printGoLiteral .Enum` to `validate.EnumCase`; no constants. CLI flags
  print the values in help and completion.
- codescan (go-openapi/codescan) knows the Go const names of a `swagger:enum` type but emits only `x-go-enum-desc`
  (`<value> <doc>` lines). Nothing reads it back in codegen.

**Branch `customizable-enum`** (one commit, 2018-02-14, `0404531fa`, base 2018-08). Unfinished; "TODO: additionalItems +
conflicts". It had:

- `enumResolver` in `generator/enum.go`: names, value literals and the slice name built in Go, stored in
  `GenSchema.GenEnum` (`EnumList []GenEnumNameValue{Name, Value, ValueExpression}`, `EnumSliceVar`,
  `EnumSliceFromConst`, `IsComplexValue`, `IsEnumCI`, `IsExported`).
- A split between *native* values (primitives, string-backed formats, arrays of those: real `const`, slice built from
  them) and *complex* values (objects, dates, mixed: zero-valued vars, `init()` as today).
- Extensions `x-go-const-names` (positional names), `x-go-enum-name` (slice var), `x-go-enum-type` (named type for a
  primitive enum), and six flags (`--skip-enum-const`, `--skip-enum-export`, `--with-enum-ci`, `--with-enum-simple-types`,
  `--with-enum-export-slice`, `--skip-enum-conflict`).
- A package-wide symbol dictionary (`enum_dict.go`, global, mutex) to deconflict names, with a 3-stage fallback
  (suffix, model prefix, numbering).
- `docs/use/enum.md` (440 lines) and fixtures under `fixtures/bugs/1047`.

## Trajectory

1. ✅ `GenEnum` in the data model, templates switched to it, **no code change** (comments and order only) (regen diff empty). This step carries the
   risk; the rest builds on it.
2. ✅ Slice from `GenEnum.Elements` (#861): `var fooEnum = []Foo{FooA, FooB}` when every value has a Go literal;
   `init()` stays for the rest.
3. ✅ Custom names: `x-go-enum-varnames`, and `x-enum-varnames` (appendix A, Q1–Q2), with diagnostics for a wrong count or a clash.
4. ✅ Constants for every primitive type (#1672): integers, numbers, booleans, string-backed formats.
5. 📝 v0.39.0: opt-in named type for inline enums (#1328, #868, #861 item 3). Off by default in v0.x.
6. ✅ Operations: parameters and headers build a `GenEnum` too, with exported constants on server and client; server
   parameters validate with a switch and `errors.EnumFailT` (6a–6d, see Actions 6).
7. 🏁 ✅ Fixtures, regen diffs per step, compile and runtime checks (done at each commit).
8. 📚 ✅ Docs: one enum page under the models docs, the new extension, migration notes per step that changes output.
   Outline agreed 2026-12-26; done: 1dcee0c6c. Built with hugo (relearn 9.6.0 copy needed: the main checkout's
   relearn has no `callout`), playground tests pass (TestDocLinks runs the 6 new links). Each claim was checked against
   the branch binary or a master binary; dropped two migration items that did not hold (x-go-enum-desc was never read
   on master; x-go-enum-ci change not observable). Found on the way: `x-go-name` on an enum definition still breaks
   (constants and `New<T>` use the definition key); master is ahead on go-openapi/codegen v0.0.12 (rebase).
   - New page `use-cases/codegen/models/enums.md` "Enums", with a playground preset `presets/doc/enums.yaml` and `try`
     links (TestDocLinks runs them):
     1. What an enum becomes: constants for every primitive type and string formats, the `...Enum` slice, the
        `...EnumValues()` function, validation by `switch` and `errors.EnumFailT`; enums with no constants (dates,
        arrays, objects) keep `validate.EnumCase`.
     2. Name the constants: default names, `x-go-enum-varnames` (and `x-enum-varnames`), clashes and
        `codegen.name-conflict`.
     3. Document the values: `x-enum-descriptions`, `x-go-enum-desc` (both forms).
     4. Case-insensitive enums: move "Accept any case in an enum" from validation.md, leave a link.
     5. A type for inline enums: `--with-enum-types`, `x-go-enum-type` (name, `true`, `false`), `x-go-type` wins, what
        cannot have a type.
     6. Parameters and headers: constants, types, `...EnumValues()`, server-side checks; headers are not validated.
     7. Large integers: values past 2^53 and `codegen.inexact-integer`; out-of-range values fail generation.
   - validation.md: "List the enum values" is out of date (integers now have constants): replace by a link.
   - models/_index.md: extension table gains `x-go-enum-varnames`, `x-enum-descriptions`, `x-go-enum-desc`,
     `x-go-enum-type`; `x-go-enum-ci` points to the new page.
   - mapping.md: format table gains uuid7, cidr, currency, country, duration (commit 0f91c3fed); the x-go-name +
     enum warning stays (still broken: constants and `New<T>` use the definition key, checked 2026-12-26).
   - server/client pages: one paragraph and a link for parameter and header enums.
   - migrate/v0.39: new page `enums.md` + rows in the table: requires go-openapi/errors ≥ v0.23.0 (`EnumFailT`) and
     strfmt ≥ v0.27.0 (new formats); field types change for the new formats; int64/uint64 values out of range fail
     generation; no `init()` for scalar enums; new exported constants and functions in operations packages (possible
     clash with hand-written code); `x-go-const-names` from #1672 is `x-go-enum-varnames`.
   - features.md: one line if enums are listed there.
9. ✅ Lean validation for scalar enums (#861 §1–2), pulled forward (2026-12-25, 5396157e5). `switch value` with constant
   names or literals; default branch calls `validate.EnumCase` to build the identical error. Case-insensitive: switch on
   `strings.ToLower`, cases lowered at generation time (not EqualFold: `ſ`/`s` now differ). `x-go-enum-ci` limited to
   string kinds (`stringFormats`). Typed slice var, `slices.Clone` values func, values and constants deduped.
   Pointer values, null values, non-constant types keep `EnumCase`. Gate: 738 switches, same 258/279 model builds.
   Left: init still decodes JSON (could be a slice literal of constants); Validate comments shortened (44e526a9d).
10. ♥️ Parked (2026-12-24, Fred: "keep it for now"): `Mangler.EnumVariantName`, so each mangler owns enum constant names.
    `funcmaps.CleanupEnumVariant` stays as is meanwhile; the funcmap entry `cleanupEnumVariant` stays too (custom templates).
    - Why the cleanup is still needed: `naming.New` spells out only a leading symbol; inner symbols separate words, so
      `a-b`, `a.b`, `a/b` all give `AB`, and `v1.2.3`/`v123` both give `V123`. `NewLegacy` is worse: `1.0`/`10` both
      give `Nr10`, `>=` gives an empty name.
    - What the cleanup costs: mixed spellings (`2.4Ghz` → `TwoDot4Ghz`, not `TwoDotFourGhz`), it overrides the
      mangler's own (`c++` → `CPlusPlus`, not `CIncrement`; `-1` → `Dash1`, not `MinusOne`), and misses `a_b`/`a b`.
    - Proposal: legacy keeps cleanup + `ExportedName` (names unchanged); the codegen mangler spells symbols out in one
      pass. That renames constants, so it goes behind the naming option, with round-2 "better names" (Q2).
    - Clashes left over go to the step 3 name index (`codegen.name-conflict`); users fix them with `x-go-enum-varnames`.
11. ✅ Untyped enums (Fred, 2026-12-26; 50900a918). An `enum` with no `type` gives `any`, and every
    `IsInterface` gate dropped its validations. v0.x cannot apply type-dependent JSON Schema validations (v2
    canonicalizes them into a `oneOf` by type); the enum is the exception it can catch, untyped. Generic path only:
    `validate.EnumCase` on the `[]any` slice from `init`, no constants, no `switch`.
    - ✅ `hasUntypedEnum` lifts the enum past the `IsInterface` gates: properties, items, map stack, additionalProperties,
      `rendersValidators`, `shallowValidationLookup`.
    - ✅ Definitions, option (b): `type X any` gets `ValidateX(path, location, value any) error` + `XEnumValues()`,
      indexed as "enum validation function". `GenSchema.UntypedEnumValidator` (`models.ValidateX` when qualified) is
      set on `$ref`s; property, items, map values and the server body binder call it.
    - ✅ Inline body `enum` without type: `buildOperationSchema` kept nothing for interfaces; it now keeps `Enum`.
      `planBodyEnum` gives `validateBodyEnum` + `<Op>ParamsBodyEnumValues()`; `GenParameter.UntypedBodyEnum`.
    - ✅ Required interface property with enum: null check, then the enum.
    - ✅ Found: the server JSON consumer uses `UseNumber`, so numbers in `any` are `json.Number` and never matched the
      `float64` slice (master's map-value check had this bug). The untyped validator normalizes with
      `jsonutils.FromDynamicJSON` first.
    - ✅ Tests: `enum_untyped_test.go` (model + server body), name clash subtest, 844-variations/1479/itching
      expectations; runtime probe (good/bad, objects, arrays, json.Number bodies); sabotage fails 4 tests.
    - ✅ Gate: server 6 / client 7 targets changed (811, gsma, 1479 x2, 844-variations, itching, + polymorphism
      noise); all build except client itching (1487 D31) and polymorphism, both failing on HEAD too.
    - ✅ Docs: enums.md "Enums without a type", json-schema-support.md row + `any` section, migration section + row.
    - ❌ Found, not fixed: `fixture-polymorphism` client output is nondeterministic on HEAD
      (`MyBaseTypeMyObjectResellersItems0` missing 3 runs in 5); `bugs/1238` panics in `NewSliceBranch` on HEAD.
    - Out of scope: other validations on `any` (v2), allOf members, tuples. Client does not validate bodies.

## Actions

### 1. Data model, no output change

Split in two: 1a ✅ names in Go, templates read them; 1b ✅ one sub-template.

1b. ✅ `enumDeclarations` (`.` is a `GenEnum`) replaces the twelve blocks; `schemavalidator.gotmpl` 1312 → 1046 lines.
    `GenEnum` gains `Values`, `Receiver`, `ValuePointer`, `IsCI`, `ValueSchema` (`json:"-"`, for `dereffedSchemaType`).
    Fred: unify the block comments ("// for schema", "// prop value enum"... dropped).
1c. 📝 D32 (below): enums the declarations miss. Call sites fall back to today's name when `GenEnum` is nil.

1. ✅ `GenEnum` type in `structs.go`: `Type` (Go type of values and constants), `Values []any`,
   `Consts []GenEnumConst{Name, Value, Literal}`, `SliceVar`, `ValidateFunc`, `ValuesFunc`, `IsCI`, and `IsScalar`
   (string, boolean or numeric underlying type, from `isScalarGoType`, as for `UniqueScalarItems`). Set on the schema
   that holds the values; `ItemsGenEnum` next to `ItemsEnum`. `Enum []any` stays for `primitive.gotmpl`,
   `structfield.gotmpl` and the CLI. Names set in one pass per definition, after the `GenDefinition` is built, walking
   the `GenSchema` tree in template order (site table: [enum-data-model-sites.md](enum-data-model-sites.md)).
2. ✅ One resolver (`generator/enum.go`), called where `Enum` is set today: `makeGenSchema`, items (`ItemsEnum`),
   additionalProperties, additionalItems, tuple elements. Names reproduce today's template rules exactly, by position.
3. ✅ One sub-template `enumDeclarations` replaces the six copies; validators call `validate.EnumCase` on `SliceVar`.
4. ✅ Gate: regen diff on every fixture against a baseline binary is empty; non-vacuous check (a sabotaged resolver must
   change the diff).

### 2. Slice from constants (#861)

1. ✅ Native values: slice literal from `Elements` (constant names, else literals), one element per line, models and
   parameters alike. No `init()`, no `encoding/json` import for it.
2. ✅ Complex values (objects, arrays, `date`, untyped `[]any`): `init()` as today.
3. ✅ `null` in an enum: no literal, so `elements()` returns nil and `init()` stays (fixture with `[..., null]`).
4. 📝 Separate, later (Fred): the enum `Default` from its constant (`schema.gotmpl`), same shape.

### 3. Custom names

1. ✅ Names extension (Q1, Q2): `enumPlanner.varNames` / `namedConsts`, mangled once with `ExportedName`. Short list:
   constants only for named values; long list, non-string entry, not a list: `codegen.invalid-extension` warning. Applies
   to string enums at every site, including those with no default constants (additionalProperties, additionalItems,
   allOf member properties). Non-string enums ignore the names until step 4.
2. ✅ Package-level name index (Q2b): `checkModelNames` (`package_names.go`), models package only, run after the model
   loop in `makeCodegenApp` and `GenerateDefinition`. Indexes type names, enum constants, slice vars, values funcs.
   `codegen.name-conflict` warning, `ErrNameConflict` with `--stop-on-name-conflict`. Operation packages: step 6.
   Found on the way: `Pet.status` + `PetStatus` already clash today (`PetStatusAvailable`, `PetStatusEnumValues`),
   unreported until now. 0 warnings across the 388 fixtures.
3. ✅ Doc comments: `x-enum-descriptions` (positional list) wins over `x-go-enum-desc` (codescan format: one line per
   value, "value ConstName doc"; lines go by position, the constant name is dropped). Rendered with `lineComment` as a
   second paragraph under "captures enum value": output unchanged without descriptions. Playground preset
   `extensions.yaml` rewritten in codescan's format.
4. 📝 Deferred (Fred): codescan emits `x-go-enum-varnames` from the Go constant names, so a round trip keeps them.

### 4. Non-string constants (#1672)

1. ✅ `canHoldConsts`: string or string-backed strfmt (`isScalarGoType`, not `strfmt.Duration`), integer, number,
   boolean; never `x-go-type`. One rule for every site. Fixes property and items constants for `date` / `date-time`
   (`const X strfmt.Date = "..."`, did not compile; only the top-level site had a guard).
   `strfmt.ULID` is a struct: the `zeroes` table says `strfmt.ULID("")` (wrong, unused by the rule now).
2. ✅ `enumLiteral`: JSON text from `json.Marshal` (`1000000`, `1e-7`), names from the same text (Q3).
3. ✅ Fixes to step 3 found on the way (`--with-expand` sweep):
   - `planEnums` ran before `shallowValidationLookup` reset the definition's `HasValidations`: a discriminated base type
     (2911) got enums its template never declares → false clashes. Now planned after it, and only when
     `rendersValidators` (the guard of `schema.gotmpl`).
   - A type clash no longer cascades into one warning per member (17 → 5 on todolist.enums.flattened).
   - Sweep: 11 specs warn with `--with-expand`, all 10 checked fail `go build` with "redeclared".

### 5. Named type for inline enums (#1328, #868)

1. 📝 Option and extension, settled in Q4. The type is hoisted like `makeNewStruct` does for objects; field types
   change.
   - Generate flag (name to pick, e.g. `--with-enum-types`): every inline enum gets a defined type, name inferred.
   - `x-go-enum-type` on the schema: a type name (explicit), or `true` (inferred name). `false` opts a schema out when
     the flag is on.
   - `x-go-type` wins over `x-go-enum-type`, with a warning diagnostic.
   - Why opt-in (Fred): a named type gives type safety when using the values; some authors prefer plain
     string/numeric types. Both stay first-class.
2. ✅ 5a, schemas (#1328, #861 item 3): models, properties at any depth (inline objects in array items), items,
   inline bodies. Field follows the `$ref` pointer rule. Own regen gate. Done: d87374295.
   - Not hoisted (bare type kept): additionalProperties values, additionalItems, tuple elements, a top-level inline
     body enum. Not asked by the issues.
3. ✅ 5b, parameters and headers (#868, Fred 2026-12-25: same guardrails as 5a): the type goes in the operations
   package beside its constants; server binder and client writer convert. `x-go-enum-type` on the parameter or header
   (and items). Own regen gate. Done: e048d56be. ⭐⭐
   - Model: the parameter, header or items level is marked like an aliased type (GoType = T, AliasedType = base,
     unexported `isEnumType`); `resolvedType` gains `BaseGoType`, `Typed`, `TypedRef`, `TypedPtr`, `Untyped`,
     `UntypedValue`. An array level becomes `[]T` only when a deeper level is typed. Converters and formatters stay
     those of the base type; `InvalidType` messages name the base type.
   - Templates: server binder, URL builder and header writer; client writer and header reader. A shared
     `valueString` template (schemavalidator.gotmpl) writes a value to the wire for all of them.
   - Name index: kind "enum type", hint "Set x-go-enum-type to choose the name of the type".
   - Gate: no flag, regen identical to HEAD (395 specs, server and client); with the flag, 26 server + 27 client
     targets change, same generation failures, all build except 1487 (D31, fails on HEAD too). Fixed on the way:
     1392-3 `.String()` on an items value of a typed uri enum; `FormatOf` on a nullable typed uuid pointer.
   - Probes: bind good/bad values on query, path, header, formData, pipes items; client → server round trip on
     uuid, uri, number, bool, arrays, form data; typed response headers both ways. Sabotages fail the tests.
   - ✅ Follow-up (Fred, 2026-12-25, after testing examples/demo-model): parameter and header enums with constants get
     `<prefix>EnumValues() []T` on both sides, flag or not. Server parameters with a switch clone their slice; the
     others return a new literal. Gate: no-flag diff only adds lines (4322 server, 4886 client), 106/108 changed
     targets build (1487, D31), warnings identical. The sanitize harness caught a newline in a name escaping the
     `// ... of the <holder>` comments (also in the 5b type comment, flag only): both now go through `lineComment`, and
     the harness gains a `--with-enum-types` server case. Done: 23a0d3add.
   - Fred's check: `formats.Parse` returns a pointer (`reflect.New` in strfmt), so `value.(*strfmt.X)` is right.
4. ✅ Design points 1–7 agreed (Fred, 2026-12-25): flag `--with-enum-types`; name = prefix of the constants;
   explicit name keeps the constant prefix; the type carries what a `$ref`'d enum carries; pointer = `$ref` rule;
   only enums that can hold constants; 5a then 5b, empty regen diff without the flag.
5. 📝 codescan side parked (see "Parked on codescan").

### 6. Operations

1. ✅ Parameters and headers carry a `GenEnum`; validation uses its literals. Constants in the operations package (Q6).

Survey (2026-12-25, testdata, 39 specs with enums outside body schemas):

- Parameters: 413 query, 39 formData, 9 path, 8 header; 464 string, 3 integer, 2 array; 22 more on `items`; 2 with
  `x-go-enum-ci`. `server/parameter.gotmpl` (`sliceparamvalidator`, `validation/primitive.gotmpl`) calls
  `validate.EnumCase` inline with `printGoLiteral .Enum`. No constants, no switch, no `EnumFailT`.
- Client: validates no parameter; `client/<tag>` params structs have plain `string`/`int64` fields.
- Response headers: 23 enums, validated by neither side. Out of scope unless asked.
- Precedent: `--validation-constants` declares unexported constants beside the server params struct
  (`GenParameter.DeclaredValidationConstants`), server side only.
- Name index: `checkModelNames` covers models only. Operation packages also hold `ExtraSchemas` (with their own enums),
  `<Op>Params`, responses: the index must extend there before new exported names land.
- Later (Fred, 2026-12-25): the `init()` slice-literal follow-up stays parked. Unparked the same day: done, models first;
  the enum `Default` follows separately.

Decisions (Fred, 2026-12-25): constants in **server and client** packages, **exported**; server validation becomes the
**inline switch + `errors.EnumFailT`** (no per-parameter validate func, no values func); **v0.39.0, parameters and
response headers**.

Design (proposal):

- Data model: `GenEnum` on `GenParameter`, `GenItems` (array params, any depth) and `GenHeader`. The planner helpers
  (`canHoldConsts`, `isStringKind`, `underlyingGoType`, `enumLiteral`, `consts`, `varNames`, `descriptions`) take a
  `*resolvedType` and the extensions map instead of a `*GenSchema`; `GenEnum` keeps `ValueSchema` for models and gains an
  unexported `valueType *resolvedType` for `switchCases`. Same rules: `canHoldConsts` types only, `x-go-enum-varnames`,
  `x-enum-descriptions` / `x-go-enum-desc`, `x-go-enum-ci` on string kinds.
- Names (exported, typed with the Go type of the value):
  - parameter: `<Op>Params<Param><Variant>`, e.g. `ListPetsParamsStatusAvailable`; items: `<Op>Params<Param>Items<Variant>`
    (one `Items` per depth);
  - response header: `<Response><Header><Variant>`, e.g. `ListPetsOKXRateLimitHigh` (`ListPetsOK` is the response type);
  - slice var for the error: unexported, `<op>Params<Param>Enum` (server only).
- Where: server `<op>_parameters.go` and `<op>_responses.go`; client `<op>_parameters.go` and `<op>_responses.go`.
- Validation: server parameters only, as today. Inline `switch` with constant names or literals, `EnumFailT` in the
  default branch; `validate.EnumCase` stays where `switchCases` returns no cases. Response headers stay unvalidated.
- Name index: `checkModelNames` extended to each operation package (server and client): params, responses, extra
  schemas with their enums, the new constants. `codegen.name-conflict`, `--stop-on-name-conflict`.
- CLI: unchanged (prints `Enum` in help and completion).

Commits: 6a helpers on `resolvedType`, no output change (regen diff empty); 6b name index for operation packages (no
output change, 0 new warnings on the fixtures); 6c parameter constants and switch; 6d response header constants.
Gate per commit: regen diff vs baseline binary, server + client builds on the 39 specs, sabotage.

Progress:

- ✅ 6a (7ebde1076): `enumHolder`, helpers on `*resolvedType`, `GenEnum.valueType`. Regen identical (server, client, 391
  specs). Sabotage `underlyingGoType`: 53 files. Reading `resolvedType.Extensions` instead changes nothing: the resolver
  copies the same map.
- ✅ 6b (fb84f40d1): `checkOperationNames` (`package_names.go`), run per operation group in `makeCodegenApp` and per
  package in `GenerateServerOperation`. Indexes `<Op>Params`, response types, extra schemas with their enums (deduped by
  name, as the grouping does). A clash without location reports at the first declaration. Fixtures: same 18 server / 17
  client warnings as before (all model-side), output unchanged. E2E: `AddPetBody.status` enum value `params` vs operation
  `addPetBodyStatus` → reported by server, client, operation; client build fails "redeclared"; base binary silent.
  Template-only names (`<Op>`, `<Op>Handler`, `<Op>Reader`, `<Op>URL`) not indexed (Q2b).
- ✅ 6c (c963527b3): `planParameterEnums` in `MakeParameter` (non-body, every items level), `GenEnum.Elements`,
  `SwitchOn`, `enumConstants` sub-template; server declares consts + typed slice literal, client consts only;
  `validationPrimitive` switches + `EnumFailT`. Index adds parameter enums. Regen: 20 server / 21 client targets change,
  all build both sides; 487 of 506 `EnumCase` in server params become switches (19 left: body params, array enums);
  1443 client constants. Probe: errors equal `validate.EnumCase` (CI, int 1000000, nullable, uuid items, header).
  No new name conflicts.
- ✅ Fix (076918c5f): optional custom-format param (date, date-time, duration) with an enum rendered
  `validate.EnumCase(..., *o.Since.String(), ...)`: did not compile. `primitive.gotmpl` drops the `*` before `.String()`.
  Only `enum-parameters.yml` changes across 391 specs; probe: valid values pass, others fail.
- ✅ 6d (5c4ce846e): `planHeaderEnums` in `MakeResponse` (every items level), `GenHeader.GenEnum`,
  `GenHeader.DeclaredEnums`, `GenResponse.DeclaredEnums`; no slice var (`valueEnum` with empty `varPrefix`). Constants
  after the response type in server `responses.gotmpl` and client `response.gotmpl`. Index: `addResponses` (split out
  of `checkOperationNames` for gocognit). Gate: 7 specs change on both sides (393), only `*_responses.go` (+ 1487 D31);
  all build but 1487 (models, fails on base too); 0 new warnings. E2E: header varname `ModeFast` vs param → reported,
  `--stop` exits 1, client "redeclared". Sabotage `planHeaderEnums`: 4 subtests fail.
- ✅ Numeric edge cases (e3a0150a0; Fred 2026-12-25, option (a)): `enumLiteral` used `json.Marshal` → MaxInt64,
  MinInt64, MaxUint64, 1e21, out-of-range params/headers did not compile (master builds: `[]any` in `EnumCase`); model
  `init` decoding `[-9223372036854776000]` into `[]int64` would panic (master panics too for MaxInt64). Fix:
  `integerLiteral` (exact, range of the Go type), `fitsFloatType` (float32 overflow / rounding to 0), `exactIntegers`
  (`json.Number` in `Values`), `checkEnum` bounds int64/uint64 (models: generation error, as int32), warning
  `codegen.inexact-integer` from 2^53 on. Fixture `enum-numbers.yml`. Gate: only the new fixture changes (394 specs);
  HEAD fails to build it, the fix builds; runtime bind + model probes pass. Constant names for big values are odd
  (`Dash9223…`, `NineQuadrillion7Trillions…`): pre-existing variant naming, left as is.
- ✅ strfmt formats (Fred, 2026-12-25: "missing entries ... ULID doesn't work"):
  - ✅ ULID fix (06f8b02b2): `strfmt.ULID` (a struct) was missing from `customFormatters`; operations did not compile.
  - ✅ Map the missing formats (0f91c3fed): `uuid7`, `cidr`, `currency`, `country`, `duration-human`,
    `duration-iso8601`; were plain `string`. Generated code needs strfmt ≥ v0.27.0 → migration note in step 8 docs.
    Keys without dashes (lookups strip them, as strfmt.DefaultNameNormalizer); dead `"date-time"` key dropped.
    Test `TestStrfmtFormats`; docs features.md list gains `uuid7`, `cidr`.

## Parked on codescan (go-openapi/codescan)

- 📝 Emit `x-go-enum-varnames` from the Go constant names of a `swagger:enum` type (Q5), so a round trip keeps them.
- 📝 Read back or emit `x-go-enum-type` for a hoisted inline enum (step 5, Q4).

## Known issues (open, not blocking)

- 📝 Case-insensitive enum `[A, a]`: two constants with the same name (dedupe is by exact value).
- 📝 Values with no constant (no literal, out of range) lose their `x-enum-descriptions` without a diagnostic.
- 📝 Tuple enums with a `*T` value: not covered by the switch, keeps `EnumCase`; check what it renders.
- 📝 Integers from 2^53 on: `codegen.inexact-integer` warns; an `x-go-enum-desc` line written with the spec's
  unrounded value cannot match. Lossless reading is v2 (go-openapi/spec `json.Number`).
- 📝 Constant names for large numbers are odd (`Dash9223372036854775808`, `NineQuadrillion7Trillions...`): variant
  naming, item 10 (mangler proposal).
- 🔍 D31: nondeterministic output (fixtures 1487; 1429 and 1277 with `--with-expand`).
- 🔍 D32: enums no declaration covers (appendix C).
- 📝 Enum of a named `strfmt.Date` (`type Day strfmt.Date`): the defined type drops `String()`, so `EnumFailT` prints
  `{0 63902822400 <nil>}`. Predates step 2.

## Achievements

0. ✅ Step 5a, defined types for inline enums in schemas (2026-12-25, d87374295) ⭐⭐
   - `enum_type.go`: `enumTypeName` (flag, `x-go-enum-type` name | bool, `x-go-type` wins with a warning, skip for
     non-constant enums, clash with another definition = `CodeNameConflict` / `ErrNameConflict`), `makeNewEnumType`
     (hoists via `makeNewType`, split from `makeNewStruct`; field keeps description and field extensions
     `x-go-name`, `x-omitempty`, `x-order`, `x-go-custom-tag`, `x-go-json-string`; `x-go-enum-hoisted` marks origin).
   - Names: `ownerTypeName` (context `typeName` for allOf members and operation bodies), `enumItemsPrefix` for items.
   - Gate: without the flag, regen = HEAD (394 specs, both sides; 1487 D31 only). With the flag: 54 + 54 targets
     change, same generation failures, all build but 4 × 1767 (same errors without the flag). 3 warnings, all real
     clashes. `$ref` twin: same `Pet` struct, same API (except explicit-name constants), same validation errors.
   - Defects found by the gate and fixed: `x-go-name` named the type (gitea); identical schemas passed the clash check.
   - Sabotage: field extensions on the type (2 fail), every name a clash (1 fail), no allOf owner name (1 fail).

0. ✅ Step 2, slice from constants (2026-12-25, 8fa1c4ca9) ⭐⭐
   - `planEnums` fills `Elements` for models; `enumDeclarations` declares `SliceVar` from it, else `init()`.
   - `GenEnum.IsNamedType` (`isNamedType`): the values func doc links `[T]` only for a defined type.
   - Regen against e3a0150a0 (394 specs): 78 server and 69 client targets change; failure lists unchanged; every changed
     target builds except 8 that fail on HEAD too, with the same errors (1487 polymorphism varies run to run on both
     binaries: D31). Runtime probe ok; sabotage (drop `elements()` in `planEnums`) fails 13 tests.

1. ✅ Step 1 (2026-12-24, 2877007d8 on `feat/enum-data-model`) ⭐⭐
   - `GenEnum` / `GenEnumConst` (`structs.go`), `GenSchema.GenEnum`, `ItemsGenEnum`. `planEnums` (`enum.go`) runs on
     each definition and in `gatherExtraSchemas` (models and operations), and copies the twelve template naming rules.
   - `schemavalidator.gotmpl`: the twelve declaration sections read `GenEnum` (slice var, validate method, values func,
     constants); the eight call sites read `.GenEnum.ValidateFunc`, with today's name as fallback when it is nil.
   - Gate: regen diff against master 816b55dcd on 388 specs, `generate server`, `generate client`, server with
     `--with-expand`: identical except known nondeterministic fixtures (D31). Sabotage (renamed slice var): 402 files
     differ. `TestPlanEnums` covers each site kind. Tests and lint pass.
   - Found: D31 (nondeterministic output, 1487, and 1429 and 1277 with `--with-expand`); D32 below.
   - 1b gate (`check.sh`: comments-only / reordered / other): server 458 files (87 comments, 371 reordered, 0 other),
     client 465 (0 other), expand 1214 (12 other, all fixture 1277 = D31). Reordering: property enums now emit
     `const` before `var`/`init`, as the definition-level block did.

## Appendix A: questions and answers (2026-12-24)

- **Q1. Extension name.** ✅ Read both `x-go-enum-varnames` and `x-enum-varnames`; `x-go-enum-varnames` wins.
- **Q2. Better names.** ⛔ parked. The 2018 branch chased shorter names and ended in conflict detection. Default names
  stay today's rule; a round 2 may pick better ones.
  ✅ A listed name is the **full constant name**: no prefix. Fred: a mix ("you specify, but codegen still builds some
  names") makes the outcome confusing. It is mangled once, in the resolver, with the `ExportedName` mangler, as
  templates do for `x-go-name`: `lovely-value` → `LovelyValue`, `lovely` → `Lovely`; a valid exported identifier stays
  as is. Templates print the result unchanged.
- **Q2b. Clashes.** ✅ Enum constants and vars are package-level: they cannot clash with methods or fields
  (`memberNames`), only with each other and with other package-level names (types, other enums). No index of
  package-level names exists today. Add one, **per target package** (models today, operation packages later), built
  in the planning phase, before templates render in parallel. Detect and report (`codegen.name-conflict`, error with
  `--stop-on-name-conflict`); never rename. Coverage: the names the data model holds (types, enum constants, enum
  vars); names built only in templates (`New{{ .GoName }}`, `...EnumValues`) are invisible until moved to the model.
- **Q3. Numbers.** ✅ No special naming. Probe (default mangler): `0` → `StatusZero`, `-1` → `StatusDash1`,
  `2.5` → `StatusTwoDot5`, `404` → `StatusFourHundredAndFour`, `true` → `StatusTrue`; legacy mangler: `StatusNr404`.
  Same rule as for the string `"404"`. Only trap: format the value as JSON text, not with `%v`.
- **Q4. #1328 opt-in.** ✅ (Fred, 2026-12-25) Both: a generate flag (across the board, name inferred) and
  `x-go-enum-type: <type name> | true` (`true`: name inferred). `x-go-type` takes precedence over `x-go-enum-type`,
  with a warning diagnostic. codescan part parked.
- **Q5. codescan emits the names.** ⛔ parked; resync with step 5.
- **Q6. Operation constants.** ✅ Yes, parameters get constants. Most parameter enums are inline, so this meets the
  inline-enum option of step 5.
- **Q7. Release split.** ✅ v0.39.0: steps 1, 3, 4. Step 2: reassess at the end of the round. Step 6: reassess after
  step 4. Step 5: later.

## Appendix B: from the `customizable-enum` branch

Reuse:

- Build names and literals in Go, store them on the schema; templates only print.
- The native / complex split, and `EnumSliceFromConst`.
- Positional names with partial-list handling; the "flag sets the default, extension overrides locally" pattern.
- Parts of `docs/use/enum.md`, and the small fixtures (1066, 1093, 1203, 1328, additionalProps). Not the 36k-line specs.

Drop:

- The global symbol dictionary with its mutex: it breaks with analyze-once and `--parallel`, and its fallback renaming
  (suffix, model prefix, numbering) makes names depend on generation order.
- Lowercasing constant values under case-insensitive mode: it changes the value a constant carries.
- Most flags. `--skip-enum-const`, `--skip-enum-export`, `--with-enum-export-slice` and `--skip-enum-conflict` have no
  issue asking for them. `x-go-enum-name` is covered by the `...EnumValues()` funcs from #2292.

## Appendix C: D32 — enums no declaration covers

With an expanded spec (`--with-expand`, and the expand run of `TestMoreModelValidations` on
`testdata/bugs/1479/fixture-1479-part.yaml`), the properties of an inline `allOf` nested in a property
(`ContainerCreateConfig.allOf[1].HostConfig.allOf[0].Isolation`) have an enum, and the validators call
`validateIsolationEnum`, which nothing declares: the model does not compile. `RichMode` resolves only because a
top-level property of the same name declares `validateRichModeEnum`, so the nested value is checked against the
other enum. Pre-existing; the fallback keeps it as is in step 1.
