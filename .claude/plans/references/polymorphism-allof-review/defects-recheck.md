# Codegen defects recheck on master 8790e6a2e (2026-12-26)

Binary: `review/swagger-master`. Every reproduction generated into a fresh `mktemp -d` dir with its own `go.mod`,
then `GOWORK=off GOFLAGS=-mod=mod go build -gcflags=-e ./...` (all errors, not the first 10).
Scripts: `gen.sh` (one generation), `sweep.sh` / `sweep2.sh` / `sweep3.sh` (model / server|client / server
`--with-expand` over `speclist.txt`, 369 testdata specs; 2 JSON specs written `"definitions" :` were missed, 1277 is one
of them and was run by hand). Reduced specs are in `specs/`. Prototype diffs are in `*.diff`.

## Summary table

| ID | Status on master | Proposal | Fix size | Reason |
|---|---|---|---|---|
| D7 (= D31 part 1) | reproduces: 3/10 server runs declare the type; also `generate model`, 2/5 | **V0X-FIX, nondeterminism** | ~10 lines, prototyped | `buildArray` writes the hoisted `$ref` through a pointer shared with the spec; whichever of base/subtype builds first gets the declaration; map order decides |
| D31 part 2 (1277, expand) | reproduces: 8 distinct outputs in 8 runs | **V0X-FIX, nondeterminism + wrong output** | ~12 lines on top of D7, prototyped | hoisted names collide (`blueprintInputs[]` vs `blueprint.inputs[]`); `makeNewType` overwrites silently; property map order picks the winner. Not expand-specific: a valid inline spec hits it |
| D31 part 3 (1429, expand) | reproduces: 3 outputs in 8 runs | V0X-DOC (invalid spec) | none | 6 body params on one op, all hoisted as `GetAllBody`; validation rejects the spec |
| D18 / A1 | reproduces: 7 models do not compile | **V0X-FIX, no-compile** | 4 lines, prototyped | `buildArray` lifts `IsBaseType` from items to the array; the top-level definition then renders as the polymorphic interface |
| A2 | reproduces: 2 models, 3 errors each | **V0X-FIX, no-compile** | ~20 template lines, prototyped | tuple elements of a base type declared as private field + accessor, read as an exported field |
| A3 | reproduces: 5 errors | V0X-FIX, no-compile (low) | est. 5–15 lines, not prototyped | validator addresses `m.p7Field[i]` on a map receiver |
| A4 (#2413) | reproduces: 8 errors | V2 | – | allOf on a base type; Fred's decision stands |
| D27 | reproduces: 2 errors (spec must declare `name` required, else validation rejects it) | V2 (with A4) | – | a type both subtype and base: allOf members not lifted into the interface; same family as A4 |
| D28 | reproduces (round trip): AO1 never filled nor written | V2, or V0X-FIX low | est. 25–40 template lines | subtype serializer ignores an allOf `additionalProperties` member; the non-polymorphic allOf path it should copy is itself wrong (duplicate keys) |
| D30 (= D25) | reproduces: panic `model.go:582` | **V0X-FIX, crash** | 3 lines, prototyped | `items` on `type: object` reaches `buildArray`; `ElemType` nil |
| D32 | reproduces: 1 error, plus wrong enum on `RichMode` | V0X-FIX, no-compile (medium) | est. 30–50 lines, not prototyped | enum helpers declared one level deep, named by property only |
| B1 | unchanged | V2 | – | invariant: element type independent of sibling properties |
| B2 | changed: `format: binary` alias is now `strfmt.Binary` (fine); remains only for `type: file` + `x-nullable` in a definition (invalid spec) | V2, or 1-token template fix | 1 line, prototyped | `schemaType` pointer predicate lacks `(not .IsStream)` |
| B3 | unchanged (two-flag predicate, `types.go:1172`) | V2 | – | design |
| B4 | unchanged: 45 refs (22/8/5/4/4/2) | V2 | – | design |
| C1 | not reachable in the corpus (models, server, client: 0 hits in 3 881 + 20 081 + 12 535 files) | delete entry, or drop the dead ` = ` from `schemaType` | 1 line | `IsSuperAlias` is set only on a named definition context; every branch context has `Named=false` |

All prototypes together: `final-proto.diff`, 6 files, +44/−10. Regen sweeps vs master:

- `generate model`, 369 specs: only the two 1487 fixtures change (11 files).
- `generate server`, 369 specs: only the two 1487 fixtures change (11 files); master itself differs run to run on
  1487-polymorphism.
- `generate server --with-expand`, 369 specs: 1487 fixtures, docker canaries v1.41 (×2) and v19.03.13 (a second
  `ContainerInspectOKBodyMountsItems01` is now declared: a real D31b collision), 1429 (invalid, nondeterministic on master
  too). Master gave 2 distinct outputs in 5 runs on docker-v19.03.13; the prototype gave 1 in 5.
- Both 1487 fixtures now build as full servers (0 errors, 3 runs each).
- `go test ./generator/...` on the prototype: 3 failures, all expected: `TestMoreModelValidations` 1487-polymorphism and
  1487-basetypes (they pin the A2 accessor form: `P2()`, `SetP2`, `var dataP2 MyBaseType`, `var toadd TrivialBase`)
  and `TestAdditionalProperties_Simple` (it asserts `&schema == fsm.Type`, i.e. it pins the write-through mutation of
  the definition the fix removes).

## D7 / D31 — nondeterministic output

### Status

- `testdata/bugs/1487/fixture-polymorphism.yaml`, `generate server --skip-validation`, 10 runs: 3 declare
  `MyBaseTypeMyObjectResellersItems0` in `my_base_type.go`, 7 do not (2 distinct outputs).
- `generate model` is also affected (2 of 5), contrary to what `GenerateDefinition` suggests: `generate model` goes
  through `GenerateModels` → `appGenerator.makeCodegenApp`, which ranges the model map.
- Reduced spec `specs/d7-pet.yaml` (Pet with discriminator and `tags: array of inline object`, Cat allOf Pet):
  `undefined: PetTagsItems0` in 1 run of 3. Any user spec with a base type owning an array of inline objects can hit it.
- 1277 `--with-expand`, server: 8 distinct outputs in 8 runs (13–14 files differ).
- 1429 `--with-expand`: rejected by validation (`operation "getAll" has more than 1 body param`); with
  `--skip-validation`, 3 distinct outputs in 8 runs, only `restapi/operations/get_all.go`.

### Cause (verified)

Part 1 (D7, 1487-polymorphism, Pet/Cat):

1. `model.go:1373` `buildArray`: `sg.Schema.Items.Schema = spec.RefProperty("#/definitions/" + pg.Name)`.
   `sg.Schema` is a value copy, but `Items` is a `*SchemaOrArray` shared with the definition in the loaded spec. The
   first build of the base type rewrites the spec: `myObjectResellers.items` becomes a `$ref` to the hoisted name.
   The same write-through exists at `model.go:1170` (additionalProperties), `:1360` (enum items), `:1568`
   (additionalItems) and `model_mapstack.go:41`.
2. `model.go:371` `makeGenDefinitionHierarchy` builds the base type again for each subtype, and keeps only
   `gs.GenSchema`: the `ExtraSchemas` of that build (the hoisted struct) are dropped.
3. `support.go:329` `for mn, m := range a.Models` builds the models in map order.

If the base type is built first, it hoists the struct and declares it in its own file. If a subtype is built first,
its hierarchy build hoists the struct, rewrites the spec and throws the declaration away; the later direct build of
the base sees a `$ref` and declares nothing. With one base and two subtypes, base-first is 1 in 3: matches 3/10, 3/12,
1/8 observed.

Part 2 (1277): a name collision, not polymorphism. `ClusterResponse` has `blueprintInputs` (array of `BlueprintInput`)
and `blueprint` (→ `BlueprintResponse`, with `inputs`: array of `BlueprintParameter`). After expansion both item
schemas are inline; both hoist as `ClusterResponseBlueprintInputsItems0`. `makeNewType` (`model.go:1300`) overwrites
`sp.Definitions[name]` and the `ExtraSchemas` map entry with no check; `buildProperties` (`model.go:792`) ranges the
properties map, so the last writer wins at random. One property silently gets the other's type: compiles, drops fields.
Reduced spec `specs/d31-collide.yaml` (no expand, valid spec): 2/8 `PropertyValue`, 6/8 `ReferenceConfiguration`.
The docker canaries hit the same collision (`ContainerInspectOKBodyMountsItems0`).

Part 3 (1429): invalid spec; six body params all hoisted as `GetAllBody`, params iterated from a map
(`operation.go:306/316`).

### Fix (prototyped, `final-proto.diff`)

- Never write through a shared pointer: replace `sg.Schema.Items.Schema = X` by
  `sg.Schema.Items = &spec.SchemaOrArray{Schema: X}`, same for additionalProperties, additionalItems and
  `model_mapstack.go:41` (5 sites, 1 line each). Each build now hoists and declares its own struct; the hierarchy build
  still drops its copy, which is now harmless.
- Range `a.Models` in sorted order (`support.go`, 2 lines).
- D31b: in `makeNewType`, if `sp.Definitions[name]` holds a different schema (`reflect.DeepEqual`), and the name is not
  the context's own name (`shortCircuitNamedRef` re-registers the definition itself: without that guard
  `testdata/bugs/2604` renamed `ComposedIface` to `ComposedIface1`), suffix the name with 1, 2…; range properties sorted
  in `buildProperties`. ~12 lines. DeepEqual only works once the write-through is gone (the docker canary proved it:
  the mapstack mutation made the stored schema differ from itself).

Results: Pet/Cat 6/6 identical, declared in `pet.go`, builds. 1487-polymorphism 8/8 identical. 1277 6/6 identical,
both item types declared, builds. Output changes: 1487 fixtures; docker canaries under `--with-expand` (the second
colliding type is now declared, as `…Items01`). Risk: low for part 1. Part 2 renames the loser of a collision, which
changes a type name in code that compiled before (but carried the wrong fields). The `01` suffix is ugly; pick a
better scheme (e.g. `…Items0Alt`, or prefix with the parent property) before committing.

### Classification

V0X-FIX, nondeterminism (priority 2). Part 3: V0X-DOC, invalid spec.

## D18 / A1 — array of a base type renders as an interface

### Status

Reproduces. 1487-polymorphism: `array_of_base_types.go` (9 errors), `small_array_of_base_types.go` (10).
1487-basetypes: `trivial_in_items`, the four slice aliases (9–10 errors each). Reduced: `specs/a1-pets.yaml`
(`Pets: array of Pet`) → `invalid receiver type Pets (pointer or interface type)`.

### Cause (verified)

`model.go:1394` `buildArray`: `sg.GenSchema.IsBaseType = elProp.GenSchema.IsBaseType` (also `:590` in
`NewSliceBranch`). That lift is wanted for properties (the parent's `UnmarshalJSON` uses `Unmarshal<Base>Slice`), but
on a top-level definition `schema.gotmpl:1` (`if and .IsBaseType .IsExported`) renders the polymorphic interface, and
the validator then indexes it. The map path never lifts, which is why `type TrivialMapAlias map[string]TrivialBase`
works.

### Fix (prototyped, `a1-proto.diff`, 4 lines)

In `makeGenDefinitionHierarchy`, when the definition is not itself a discriminator and is a non-tuple array, reset
`pg.GenSchema.IsBaseType = false`. Output: `type ArrayOfBaseTypes []MyBaseType` with `Validate`/`ContextValidate` like
the map alias. All 7 models compile; regen sweep changes only these 7 files; generator tests pass.

Remaining gap (compiles, wrong at run time, also true of the map alias on master): neither the named array nor the
named map has an `UnmarshalJSON`, so `json.Unmarshal` into `Pets` or `PetMap` fails with
`cannot unmarshal object into Pets.0 of type models.Pet`. Bounded follow-up: emit `UnmarshalJSON` calling
`Unmarshal<Base>Slice` / a map loop for a named array or map whose items are a base type (~15 template lines).

### Classification

V0X-FIX, no-compile (priority 3). Highest value of group A: 7 models.

## A2 — tuple element of a base type

### Status

Reproduces: `tuple_of_base_types.go` and `trivial_in_tuple.go`, 3 errors each (`cannot assign to m.P2`,
`m.P2.Validate undefined (type func() MyBaseType …)`).

### Cause (verified)

`schemabody.gotmpl:48` picks `privtuplefield` when the property `.IsBaseType`, and `schema.gotmpl:14` emits the
`P2()`/`SetP2()` accessors; `serializers/tuple.gotmpl` and the validator use the exported field `m.P2`. The tuple
serializer also decodes a base type into an interface variable (`var dataP2 MyBaseType; dec.Decode(&dataP2)`), which
fails at run time, and the same for `additionalItems` (`var toadd TrivialBase`).

### Fix (prototyped, in `final-proto.diff`, ~20 template lines)

A tuple is never a subtype, so keep an exported field: add `(not $.IsTuple)` to the two `IsBaseType` conditions; in
`tuple.gotmpl` decode a base-type element or additional item with `Unmarshal<Base>(bytes.NewReader(raw),
runtime.JSONConsumer())`, and drop the `&` for a base type. Both models compile; a round trip of
`[12,{"trivialType":"trivialBase"},{"trivialType":"trivialBase"}]` unmarshals and validates. Output changes: only the
1487 tuple models. Two golden assertions in `TestMoreModelValidations` pin the old form and must be updated.

### Classification

V0X-FIX, no-compile (priority 3).

## A3 — map alias of an array of base types

Reproduces (`specs/a3.yaml`): `m.p7Field undefined (type P7 has no field or method p7Field)`, 5 errors. Unchanged by
the A1 fix. Cause (guessed from the output, not traced): the `ValueExpr` rewrite in `NewSliceBranch` (`model.go:582`,
`sg.GenSchema.ElemType.IsBaseType` → `m.<name>Field`) fires for the array nested in `additionalProperties`; the map
branch should have set the value expression to `m[k]` first. Fix sketch: skip the rewrite when the slice lives in a
map value (`sg.IsAdditionalProperties`/map context) — est. 5–15 lines. Not prototyped. V0X-FIX, no-compile, low (no
fixture or report besides the quirks list).

## A4 — base type composed with allOf (#2413)

Reproduces (`specs/a4.yaml`): 8 errors (`cannot use type ParentType outside a type constraint: interface contains type
constraints` — the struct `Base` embedded in the interface). V2, as decided.

## D27 — subtype with its own discriminator

Reproduces, but the described spec is invalid as written: validation requires the discriminator `name` to be a declared,
required property. With `name` added (`specs/d27.yaml`): 2 errors, `*Sub does not implement Base (type *Sub is
pointer to interface…)` and `*sub does not implement Sub (*sub.Extra is a field, not a method)`. Cause: `Sub` is both
in `di.Discriminators` and `di.Discriminated` (`makeGenDefinitionHierarchy`), renders as an interface whose methods
come only from `.Properties`, while its own fields sit in an allOf member: the A4 family. V2 with A4.

## D28 — subtype drops an `additionalProperties` allOf member

Reproduces (`specs/d28.yaml`, round-trip test): `UnmarshalBase({"kind":"Sub","foo":1})` leaves `AO1` nil; marshalling
with `AO1={"bar":2}` writes `{"kind":"Sub"}`. Compiles.

Two complications the defect note does not mention:

- The non-polymorphic allOf path is not a model to copy: `Obj: allOf [Plain, {additionalProperties: {}}]` fills `AO1`
  with all keys, known ones included, and marshals `{"kind":"x","foo":1,"kind":"x"}` (the duplicate-key limit already
  parked under "objects without properties"). `serializers/all-of.gotmpl` has `// TODO: AdditionalProperties`.
- The subtype's own additionalProperties path is broken too: `Sub: {allOf: [Base], properties: {extra}, additionalProperties: {}}`
  fails generation (`template "model" rendered Go that does not format`; the `mapOrSliceGetter` template emits an
  interface method `Sub() map[string]any` inside a struct file). This is the `TODO(fred) … issue #2220` in
  `schema.gotmpl:11`.

Fix sketch: in `sub-type.gotmpl`, for an anonymous allOf member with additionalProperties, read the raw object into a
map, delete every known property name (base and members), assign to the member field; in `MarshalJSON` append it as
`b3`. Est. 25–40 template lines, plus fixing the #2220 getter. Proposal: V2 (allOf rewrite), or V0X-FIX low if
#2220 is fixed first. Wrong output, no crash, no compile failure.

## D30 (duplicate of D25) — panic in `NewSliceBranch`

Reproduces with `generate model` and `generate server`, `testdata/bugs/1238/swagger.yaml --skip-validation`:
`panic: runtime error: invalid memory address or nil pointer dereference` at `model.go:582`, from `buildArray`
(`model.go:1379`) via `buildItems` (`:1478`). Shape: `RRSets: {type: object, items: {$ref: RRSet}}`.

Cause (verified): `buildItems` trusts `Items != nil` and calls `buildArray` on an object; `sg.GenSchema.ElemType` is
nil because the type resolver did not treat the schema as an array.

Fix (prototyped, 3 lines): in `buildItems`, return an error when `Type` is set and does not contain `array`:
`RRSets: items are only allowed on an array, not on type [object]`. Sweep: no other spec changes. V0X-FIX, crash
(priority 1). D25 in the defects list is the same defect; merge them.

## D32 — expanded spec: nested allOf property enum

Reproduces (`--with-expand`): `m.validateIsolationEnum undefined`; `validateRichModeEnum` is called for
`HostConfig.RichMode` but declared for the top-level `RichMode` (wrong enum, compiles).

Cause (verified): `buildProperties` hoists an anonymous object property only when `len(v.Properties) > 0`
(`model.go:821`); `HostConfig` is an inline allOf, so it stays an anonymous struct validated inline in the parent.
`enum.go` `planProperty` names the helper `"validate" + prop.GoName + "Enum"` (no parent path), and
`schemavalidator.gotmpl:1046–1103` declares helpers for `.Properties` and `.AllOf[].Properties` only, one level deep.

Two fixes tried or sized:

- Hoisting inline allOf properties (`d32-hoist-proto.diff`, 1 line) compiles 1479, but changes the API of other specs:
  even restricted to allOf members without `$ref`, 6 fixtures change (`Prop7 struct{…}` → `*BreakNestedObjectAO1Prop7`,
  value → pointer). Not acceptable in v0.x.
- Recommended: qualify the enum helper name of properties nested in an anonymous allOf property (parent GoName prefix,
  as constants already do through `constParent`), and recurse the declaration walk in `schemavalidator.gotmpl` into a
  property's anonymous `AllOf` members. Est. 30–50 lines; output changes only where the shape occurs (today broken).
  Not prototyped.

V0X-FIX, no-compile (priority 3, after A1/A2).

## B1 — pure-map vs hybrid

Unchanged (`specs/b1c1.yaml`): `type PureMap map[string]Href` vs `Hybrid map[string]*Href`, in minimal and full
flatten. Any fix changes the type of every hybrid or pure map of a `$ref` in user code. V2. Invariant: the Go type of
an element depends only on the element's schema.

## B2 — nullable file alias is a pointer to an interface

Changed. Since #1863, `format: binary` maps to `strfmt.Binary` (`[]byte`): `*AliasedNullableFile` is no longer a
pointer to an interface. What remains: `type: file` + `x-nullable` in a definition →
`ThisNullableAlternateAliasedFile *AliasedTypeNullableFile` (`io.ReadCloser`). `type: file` is invalid in a definition
(fixture-itching fails validation). Adding `(not .IsStream)` to the pointer predicate in `schematype.gotmpl` (both
`schemaType` and `typeSchemaType`) removes it; sweep: only that line changes. Not verified: whether an external type
hinted `kind: stream` with `x-nullable` reaches the same form. V2, or a 1-line V0X-FIX if wanted; update the pinned
assertion at `moreschemavalidation_fixtures_test.go:3017`.

## B3, B4

Unchanged. B3: `schematype.gotmpl:21,41` still use `(not .IsInterface) (not .HasDiscriminator)`; `types.go:1172`
returns `"nil"`. B4: `IsMapNullOverride` 45 references (schemavalidator 22, model.go 8, types.go 5, mapstack 4,
server/parameter 4, operation.go 2). V2: design invariants, no bounded fix.

## C1 — `IsSuperAlias` in a type position

Not reproduced, and established unreachable for the corpus:

- `IsSuperAlias` is set only in `shortCircuitNamedRef` (`model.go:1682`), which returns early unless `sg.Named` and the
  schema is a `$ref`. Every branch context comes from `shallowClone`, which sets `Named = false`; the hoisted contexts
  (`makeNewType`, `Named = true`) carry anonymous schemas, never a `$ref`.
- Instrumented `schemaType` to print a marker when `.IsSuperAlias` is set: 0 hits in 3 881 model files, 20 081 server
  files and 12 535 client files over 369 specs.

Proposal: delete the entry, and optionally drop `{{- if .IsSuperAlias }} = {{ end }}` from `schemaType` (keep it in
`typeSchemaType`, which renders `type A = B`).

## New observations (not in the defect lists)

- **N1 — an instance of the base type itself marshals as `{}`.** The private `pet` struct has only unexported fields
  and no `MarshalJSON`: `{"petType":"Pet","name":"x"}` in `Owner.pets` round-trips to `{}`. Seen in
  `specs/a1-pets.yaml` (`TestOwnerRoundTrip`) and in the tuple round trip. Wrong output; template-local fix (emit
  `MarshalJSON` for the base implementation struct) looks bounded, not sized.
- **N2 — named array or map of a base type has no `UnmarshalJSON`** (see A1). The map alias on master has the same gap.
- **N3 — a subtype with its own `additionalProperties` fails generation** (#2220 TODO, see D28).
- **N4 — `testdata/bugs/1767/flatten.yaml` does not compile in minimal flatten** (`invalid recursive type: Identifier
  refers to itself`, `m.Assigner undefined`). Not analysed.

## What I could not verify

- A3 cause is read from the generated code, not traced in the generator.
- D28 and D32 fixes are estimates, not prototyped.
- B2 through an external `kind: stream` type was not tried.
- The D31b suffix scheme is a placeholder; I did not check how the name collides with `--stop-on-name-conflict`
  diagnostics or with a user definition that already uses the suffixed name (the loop skips taken names with a
  different schema, so it should not clash).
- Sweeps cover `testdata` only (369 specs, minus 2 JSON files the list missed); no external corpus.
- `go test` ran on `./generator/...` only, not the whole module.
