> [!NOTE]
> Last revision: 2026-12-29 (sweep after round 4) — round 4 merged in PR #3711 (merge `06ad896d5`, not squashed): D64,
> D65, D72–D74, D76, D77, D79, D80 marked fixed, with their commits on master. D75, D83 and D27/#3656 are committed on the
> lab `lab/implicit-intermediate` (not pushed), plan [implicit-intermediate.md](implicit-intermediate.md). #3668 and #3669
> are closed (PRs #3688, #3672).
> 2026-12-29 (late night) — D81, D82 fixed by PR #3713, merged (`a4b36c3c9`); added D79, D80: regressions of `fix/polymorphic-round4` under
> `--strict-additional-properties`, found by the gatekeeper branch check ([gatekeeper.md](gatekeeper.md), appendix D).
> 2026-12-29 (night) — D19 (#3651) and D22 (#3652) fixed by PR #3707, merged 2026-12-29; added
> D78. 2026-12-29 (evening) — added D75–D77, found by the gatekeeper probe r3 on 1ceb8fed1
> ([gatekeeper.md](gatekeeper.md)). 2026-12-29 (afternoon) — additionalProperties × strict sweep on
> `fix/polymorphic-round4`: added D72–D74,
> D64 confirmed and widened. 2026-12-29 — sweep after PR #3706 (merged as 1ceb8fed1): every open v0.x defect rechecked on
> 1ceb8fed1. D7, D48, D58, D59, D62, D63, D67, D70, D71 fixed; D25/D30 and D28 were fixed earlier, marked now.
> 2026-12-28 (night) — added D68, D69, found by the gatekeeper probe ([gatekeeper.md](gatekeeper.md)).
> 2026-12-28 (evening) — **new defects stay in this file: no more GitHub issues** (Fred: agents pick
> them at random and create more). Added D60–D62; D52, D54–D57, D61, D60 fixed by PR #3704 (merged).
> 2026-12-28 (morning) — D38, D49, D50 merged; added D52–D57, found while reviewing #3685–#3688.
> 2026-12-28 — D32 and D43 fixed by PR #3673 (merged); added D44–D49, found while testing it.
> 2026-12-27 — every open defect is a GitHub issue; entries regrouped by track, each with its issue.
> D18 fixed by #3638. Earlier: 2026-12-27 added D33; 2026-12-24 D31, D32; 2026-12-23 D30; 2026-12-22 D26 done, D28,
> D29; 2026-12-20 D26, D27; 2026-12-14 D25; 2026-12-13 sweep: fixed defects moved to
> [archives/go-swagger-defects-fixed.md](archives/go-swagger-defects-fixed.md)

# go-swagger defects

## Summary

Codegen defects found since the doc-issues round (2026-12-06). On 2026-12-27 every open one was rechecked on master
e5e131b51 and disclosed as a GitHub issue with a reduced spec. Since 2026-12-28 we no longer
create issues: **record each new defect here, with a reduced spec**. Defects that already have an issue keep it.

| Track | Defects → issues |
|---|---|
| 📝 v0.x | D9 → #3650 · D33 → #3649 · D66, D68, D69, D84 (no issue) |
| 🧪 lab `lab/implicit-intermediate` | D75, D83 (no issue) · D27 → #3656: committed, not pushed |
| ✅ merged | D64, D65, D72–D74, D76, D77, D79, D80, by PR #3711 · D19 → #3651, D22 → #3652, by PR #3707 · D78, by PR #3710 · D81, D82, by PR #3713 · D32 → #3648 · D43 → #3671, by PR #3673 · D44–D47 → #3674–#3677, by PR #3678 · D38 → #3653 · D49 → #3680, by PR #3681 · D50 → #3682, by PR #3685 · D51 → #3683, by PR #3686 · D52 → #3690, D54–D57 → #3692–#3695, D60, D61, by PR #3704 · D25/D30 → #3646, by PR #3687 · #3668, by PR #3688 · D28 → #3640, by PR #3684 · D7/D31a → #3642, D48 → #3679, D37 → #3657, review-D33 → #3639, D63, D70, D71, by PR #3706 · D31b → #3647, by PR #3684 |
| ⏸️ `generate cli` rethink | D14 → #3658 (D20 → #3659–#3661 closed by contributor PR #3664) |
| ⛔ v2 | D8 → #1561 |
| ⏸️ future/maybe | D29 → #3655 |
| ✅ fixed | D18 by #3638 · D58, D59, D62, D67 (rechecked fixed on 1ceb8fed1) · D26 (done for v0.39.0) · D1–D6, D10–D13, D15–D17, D21, D23, D24 ([archived](archives/go-swagger-defects-fixed.md)) |

Runtime defects are out of scope: they live in go-openapi/runtime `.claude/plans/references/router-panics.md`.

## Context

- Each defect has a fixed ID (`D7`). Never renumber or reuse one. **The next free ID is D85**, shared with
  [polymorphism-allof-review.md](polymorphism-allof-review.md). Older notes say "item 7".
- ID collision: the polymorphism review numbered its own defects D33–D42 without checking this file, so its "D33" is
  not the D33 below. Its IDs map to: D33 → #3639, D34 → #2269, D35, D39, D40 → fixed by #3638, D36 → #3640,
  D37 → #3657, D38 → #3653, D41 → #3654, D42 → #3643.
- Disclosure inventory, reduced specs and issue drafts: [references/defects-disclosure.md](references/defects-disclosure.md).
- Sources: [archives/doc-issues.md](archives/doc-issues.md) Appendix B,
  [archives/migrate-v0.37.md](archives/migrate-v0.37.md) Appendix C, triage notes in
  [archives/doc-issues-triage.md](archives/doc-issues-triage.md), [release-v0380.md](release-v0380.md).
- Fixes go through the usual checks: regen diff against a baseline binary, a test that fails before the fix, and a
  build of generated code.

## Trajectory

1. 📝 v0.x issues: crashes, code that does not build, silent wrong output. Pick from the v0.x row; ask Fred first.
2. ⏸️ `generate cli` issues wait for the cli rethink ([cli-polymorphism.md](cli-polymorphism.md)).
3. ⛔ v2 issues go with the data model and pointer rethinks.
4. ⛔ Disclosure stopped on 2026-12-28: new defects stay in this file.

### Merge stream (Fred, 2026-12-28)

> Merges are paused. One branch lands at a time; the next one rebases on it and reruns its checks. Every PR adds an
> entry to `generate_test.go`: expect trivial conflicts there.

1. ✅ Deep-copy batch: D52 (#3690), D54–D57 (#3692–#3695), D60, D61. Merged by PR #3704 (2026-12-28).
2. ✅ Contributor PR #3701 (D52, #3690), closed unmerged: the batch fixes the same bug in `shortCircuitNamedRef`, another way. After
   step 1, run its fixture `testdata/bugs/3690` on master; Fred closes it as superseded or keeps its tests.
   Partly run on master 36f9180af: its deep-copy fixture passes. `TestGenerateModel_NamedRefAlias3690` fails on
   `assert.Empty(alias.ExtraSchemas)`, an internal leftover entry. Its validation fixture is not run yet.
3. ✅ Merged 2026-12-28 as `1ceb8fed1`. One branch, one PR, merge commit (Fred, 2026-12-28): PR #3706, `fix/polymorphic-round3` (worktree
   `.worktrees/polymorphic-round3`, from 36f9180af). Commits: D48 (#3679), D7 maps (#3642), review-D33 (#3639), D63 plus
   the x-go-name naming of `PolyCases`, D70 with D71 and D37 (#3657). Work continues on the same branch after the merge. The single-fix branches
   `lab/allof-polymorphic-array`, `test/hoisted-items-3642`, `lab/base-name-payload` are superseded.
4. ⏸️ Contributor PR #3700 (D53, #3691): reviewed 2026-12-28. #3691 no longer reproduces on master; the PR loses the
   validation of maps of untyped tuples and breaks nested maps of them. Not to merge as it stands; nothing posted.
   Parked until the tuple round (Fred, 2026-12-29), with D66.
5. ✅ Round 4: PR #3711, `fix/polymorphic-round4`, merged 2026-12-29 as `06ad896d5` (merge commit, rebased on
   `27e337ad1` first): D65, D72, D64, D74, D73, D80, D79, D76, D77, plus the `UndeclaredKeys` refactor `17a22d778`.
6. ✅ D62 and D59: both fixed on 1ceb8fed1 (rechecked 2026-12-29).
7. ⏳ Lab `lab/implicit-intermediate` (from `06ad896d5`): D83 `1c10f5851`, D75 `2223682a5`, D27/#3656 `aa7e15ffc`.
   Not pushed; matrix and gatekeeper run to come.

Fred's PR #3636 (gentest contract) touches no codegen and can go at any time.

## Actions

### v0.x

- ✅ Fixed by `426718adb` (PR #3711, merged 2026-12-29; fixture `testdata/bugs/strict-polymorphic`, passes on `a4b36c3c9`): **D79 — `--strict-additional-properties` rejects a property declared by an inline allOf member next to a base type**
  (found 2026-12-29 by the gatekeeper branch check, no issue). **Regression of `fix/polymorphic-round4` (4dd0263e8)**:
  master 1ceb8fed1 accepts the value. Valid spec. `{"carrier":{"kind":"Party","note":"n"}}` fails with
  `json: unknown field "note"`, and the value decodes empty. Cause and fix: see D80 below.
  Fixture `testdata/bugs/3657` (D71's fixture), types `Shipment` and `Order`; its test runs without strict.

  ```yaml
  Party: {type: object, discriminator: kind, required: [kind], properties: {kind: {type: string}}}
  Shipment:
    type: object
    properties:
      carrier: {allOf: [{$ref: '#/definitions/Party'}, {type: object, properties: {note: {type: string}}}]}
  ```
- ✅ Fixed by `0b0627a1e` (strict), `18d002303` (marshal) and `ca2a9101b` (written once) (PR #3711, merged
  2026-12-29; fixtures `testdata/bugs/strict-polymorphic` and, for marshal, `testdata/bugs/undeclared-discriminator`;
  both pass on `a4b36c3c9`): **D80 — `--strict-additional-properties` rejects a discriminator that is not a declared property** (found 2026-12-29
  by the gatekeeper branch check, no issue). **Regression of `fix/polymorphic-round4` (4dd0263e8)**: master accepts.
  Invalid spec (`discriminator "__type" ... is not defined as a property`), reached with `--skip-validation`, as in
  `testdata/bugs/3133`: `json.Unmarshal` into `PermissionExpressionEqual` fails with `json: unknown field "__type"`.
  The strict check must always accept the discriminator key. Related, on master too: such a subtype marshals without
  its discriminator (`Constant` in the branch's `testdata/bugs/strict-polymorphic` gives `{"value":1}` for
  `{"__type":"Constant","value":1}`), so the value does not decode back through its base type.
  Cause of D79 (traced 2026-12-29): since the polymorphic strict check (`f2874cc3b`) the base and its subtypes reject undeclared keys, and the
  composed type passed the whole object to `Unmarshal<Base>`. Fix: under strict the base member gets `SiblingKeys`
  (keys only its siblings declare) and the composed type drops its reject list (it rejected a subtype's keys too).
  D80: `collectDeclaredKeys` now declares `discriminator`. The marshal-without-discriminator part is not fixed: it is
  on master too. Fixed anyway in `18d002303`: `DiscriminatorUndeclared` makes MarshalJSON write the discriminator
  value (subtype and base impl struct); it removed the 7 objmap round-trip regressions the gatekeeper saw.
  Follow-up `ca2a9101b`: the base map skips the discriminator (duplicate key under objmap), and a subtype extended
  without a discriminator writes nothing (else its grandchild marshals with the parent's value: D75 shape). The lab
  replaces that second part: D75 makes such a subtype an intermediate (`extendedWithoutDiscriminator` removed), and
  D27 writes one value per discriminator field (`UndeclaredDiscriminators`).

  ```yaml
  Expression: {type: object, discriminator: __type}
  Constant: {allOf: [{$ref: '#/definitions/Expression'}, {properties: {value: {type: integer}}}]}
  ```

- ✅ Fixed upstream by `ecf5780` (`go-openapi/analysis`, PR go-openapi/analysis#292, released in v1.1.2), and here by `559212d4a` (PR #3713, merged 2026-12-29): **D81 — two parameters in the same location with the same Go name: one is lost, without a warning** (found
  2026-12-29 with D78, no issue). Valid spec: query parameters `my-key` and `my_key` give one `MyKey`, bound to `my_key`.
  Same with `formData`; in `path`, validation fails with `path param "{my-key}" has no parameter definition`. Cause:
  `go-openapi/analysis` v1.1.0, `paramsAsMap` keys the parameters by location and Go name (`mapKeyFromParam`), so
  `ParamsFor` returns one of them. Fix it upstream: key by location and spec name. The generator then numbers the second
  one (D78's rule already covers it).

  ```yaml
  parameters: [{name: my-key, in: query, type: string}, {name: my_key, in: query, type: string}]
  ```
  Real case: `testdata/cli/swagger.yml`, `/test2766`, query `+1` and `-1`: `PlusOne` is missing from the generated code.
  Headers are keyed by canonical name (Fred, 2026-12-29). `go-openapi/validate` `9a9f35f` (PR go-openapi/validate#343,
  released in v1.2.2) rejects header names that differ only by case, in the parameters of an
  operation or of a path item and in the headers of a response (`DuplicateHeaderNameError`), and duplicate parameters of
  a path item (`DuplicatePathItemParamNameError`).
- 📝 **D84 — a base type composed with an inline member whose `additionalProperties` has a schema loses that member**
  (found 2026-12-29 with D83, no issue). Valid spec; builds, but drops data. `buildAdditionalProperties` hoists the
  member to a named type (`RootAO1P1`, rendered); `makeRootHierarchy` copies properties into a named member only when
  it is a `$ref`, and an interface cannot embed a struct, so the impl has neither the member's properties nor its map
  (`type root struct {}`). Same member with `additionalProperties: true` or none: fine. Fix: keep the member flat
  (no hoist under a base type), or copy the hoisted type's properties and map. Spec: scratchpad `lab-ii/specs/rootmap.yaml`.

  ```yaml
  Root: {discriminator: type, required: [type], allOf: [{type: object, properties: {type: {type: string}}},
    {type: object, additionalProperties: {type: string}, properties: {hash: {type: string}}}]}
  ```
- 🧪 Fixed on the lab `lab/implicit-intermediate`, commit `1c10f5851` (not pushed; fixture `testdata/bugs/hierarchy-maps`): **D83 — maps at several levels of a hierarchy do not compile under an intermediate type** (found 2026-12-29 by
  the regen of lab `lab/implicit-intermediate`, no issue). Valid spec; master fails with an explicit intermediate whose
  own allOf member declares `additionalProperties`. Two faults: (1) the interface of the intermediate declares a getter
  `AO1AdditionalProperties()` while its impl has a field of that name (`*base does not implement Base`), and the impl
  holds two maps (`ObjectAdditionalProperties`, `AO1AdditionalProperties`); (2) a leaf with its own map member gets the
  inherited map under the same name, `AO1AdditionalProperties redeclared` (`parentDefinition` keeps the parent's
  `keys.Field`). Fix: no interface getter for the map of a flat member (`schemapolymorphic.gotmpl`); a map inherited from
  an inline member of the parent is named after the parent (`BaseAdditionalProperties`, `parentDefinition` +
  `memberMap`). Each struct still keeps the empty map of its root next to its own, as master does at one level (the
  "one map per type" rule needs flag surgery in `buildAdditionalProperties`: not done). Fixture `hierarchy-maps`. Blocked D75: with it, `bitbucket.json` stops building
  (`account`, `base_commit`, `page` become intermediates). The `intermediate-map` fixture has a map at the root only.

  ```yaml
  Object: {type: object, discriminator: type, required: [type], additionalProperties: true, properties: {type: {type: string}}}
  Base: {discriminator: type, allOf: [{$ref: '#/definitions/Object'}, {type: object, additionalProperties: true, properties: {hash: {type: string}}}]}
  Commit: {allOf: [{$ref: '#/definitions/Base'}, {type: object, additionalProperties: true, properties: {repo: {type: string}}}]}
  ```
- ✅ Fixed by `559212d4a` (PR #3713, merged 2026-12-29), with the bump of analysis and validate: **D82 — local variables of the server parameters clash when two parameters in one location have the same Go name**
  (found 2026-12-29 while testing D81's fix, no issue). Hidden by D81 until `go-openapi/analysis` v1.1.2.
  `restapi/operations/post_i_parameters.go: no new variables on left side of :=` (`qMyKey`, `rMyKey`, `fdMyKey`). Cause:
  `server/parameter.gotmpl` builds them from `pascalize .Name`; use `.ID`. The client builds. Fix it before, or with, the
  bump of `analysis`, and add same-location parameters (query, form, path) to `testdata/bugs/namesakes`.
- ✅ Fixed by `2b5b72fca` (PR #3710, merged 2026-12-29), with response headers, parameters in different
  locations, and an array parameter `id` in both path and query (URL builder): **D78 — two properties of a model with the same Go name do not compile, without a warning** (found 2026-12-29 while
  fixing D22, no issue). Valid spec. `MyProp redeclared` in `models/item.go`. `memberNames.resolve`
  (`reserved_names.go`) compares a member with the generated methods, not with the other members. Parameters
  `my-key` and `my_key` of one operation, and response headers `X-My-Key` and `X_My_Key`, were in the same spec: no
  error seen on them, but not checked in isolation. Workaround: `x-go-name`.

  ```yaml
  Item: {type: object, properties: {my-prop: {type: string}, my_prop: {type: string}}}
  ```
- 🧪 Fixed on the lab `lab/implicit-intermediate`, commit `2223682a5` (not pushed; fixture `testdata/bugs/implicit-intermediate`): **D75 — a subtype of a subtype loses its type when the middle type does not repeat the discriminator** (found
  2026-12-29 by the gatekeeper probe, no issue). Valid spec. `Unmarshal<Base>` switches on the direct children only:
  `{"kind":"Dog"}` fails with `invalid kind value: "Dog"`. `Dog` embeds the `Mammal` struct and inherits its
  `Kind()`, which returns `"Mammal"`: a `Dog` stored as an `Expr` marshals as `{"kind":"Mammal","bark":"w"}` and
  decodes back as a `*Mammal`, so `bark` is lost without an error. Seen in `testdata/bugs/541` (Pet → Cat → Lion),
  `bugs/743` (Foo → Id → Awol), `bugs/3133` (through an intermediate without properties). `bugs/deep-copy-intermediate`
  works because its `Mammal` repeats `discriminator: kind`. Decided (Fred, 2026-12-29): the middle type is an
  intermediate type; `inheritDiscriminators` writes the inherited discriminator into it before the analysis. Its Go
  shape changes from a struct to an interface (release note). Related: D27.

  ```yaml
  Expr: {type: object, discriminator: kind, required: [kind], properties: {kind: {type: string}}}
  Mammal: {allOf: [{$ref: '#/definitions/Expr'}, {type: object, properties: {legs: {type: integer}}}]}
  Dog: {allOf: [{$ref: '#/definitions/Mammal'}, {type: object, properties: {bark: {type: string}}}]}
  ```
- ✅ Fixed by `4c7f52842` (PR #3711, merged 2026-12-29; fixture `3640` deep copy + `deep_copy_test.go`): **D76 — `--with-deep-copy` does not build for a subtype with `additionalProperties`** (found 2026-12-29 by the
  gatekeeper probe, no issue). Valid spec. `Click.DeepCopyInto` copies `m.ClickField`; the map field is `Click`
  (`json:"-"`): `m.ClickField undefined (type *Click has no field or method ClickField)`. The template applies the
  subtype's private `<name>Field` naming to the additional-properties map. Fixture `testdata/bugs/3640` (`Click`,
  `Dog`), whose test runs without deep copy.

  ```yaml
  Event: {type: object, discriminator: eventType, required: [eventType], properties: {eventType: {type: string}}}
  Click:
    additionalProperties: {type: string}
    allOf: [{$ref: '#/definitions/Event'}, {type: object, properties: {x: {type: integer}}}]
  ```
- ✅ Fixed by `4c7f52842` (PR #3711, merged 2026-12-29; fixture `3674` deep copy): **D77 — `--with-deep-copy` does not build for a subtype that inherits an inline allOf property** (found
  2026-12-29 by the gatekeeper probe, no issue). Valid spec. `Derived.DeepCopyInto` copies `m.hostField.tagsField`:
  inside the anonymous struct of `hostField` the fields are exported (`Tags`). The template applies the private
  `<name>Field` naming one level too deep. A plain inline object property builds. Fixture `testdata/bugs/3674`
  (D44's fixture), whose test runs without deep copy.

  ```yaml
  Base:
    type: object
    discriminator: kind
    required: [kind]
    properties:
      kind: {type: string}
      host: {allOf: [{type: object, properties: {tags: {type: array, items: {type: string}}}}]}
  Derived: {allOf: [{$ref: '#/definitions/Base'}, {type: object, properties: {x: {type: integer}}}]}
  ```

- 🧪 Fixed on the lab `lab/implicit-intermediate`, commit `aa7e15ffc` (not pushed; fixtures `testdata/bugs/3656`, `fixture-3656-maps.yaml`,
  `undeclared-discriminator`): **D27 — #3656: a subtype with its own, different discriminator does not build** (found
  2026-12-20). It was on the v2 side of the line in [polymorphic-roles.md](polymorphic-roles.md); Fred moved it to v0.x
  on 2026-12-29. Each factory switches on the field of its level, and a type carries its value in every field of its
  chain (`DiscriminatorFields`, `IsDiscriminator`). The commit has `Fixes #3656`.
- 📝 (rechecked 1ceb8fed1: `init()` panics) **D68 — an enum of arrays, tuples or objects with a value of the wrong type panics when the package loads**
  (found 2026-12-28 by the gatekeeper probe, no issue). Generation succeeds, the code builds, and importing the models
  package panics in `init()`: `json: cannot unmarshal string into .0.0 of type int64`. The generated `init()` decodes
  the enum values with `json.Unmarshal` and panics on error. Scalar enums are checked at generation (`enum value "a" at
  index 0: does not match type "integer"`); composite ones are not. `swagger validate` passes: it does not check enum
  values against their schema. Fix: check composite enum values at generation, as for scalars, by decoding each one
  into the schema. Seen in `testdata/codegen/todolist.enums.yml` (`SliceAndAdditionalItemsThing`), where
  `TestEnum_SliceAndAdditionalItemsThing` passes on source assertions.

  ```yaml
  Pair: {type: array, items: [{type: string}, {type: integer}], enum: [["a", "b"]]}
  Arr: {type: array, items: {type: integer}, enum: [["a"]]}
  Obj: {type: object, properties: {n: {type: integer}}, enum: [{n: "a"}]}
  ```
- 📝 (rechecked 1ceb8fed1: stack overflow) **D69 — `Validate` of an array with `properties` and no `items` calls itself** (found 2026-12-28 by the gatekeeper
  probe, no issue). `type Zones []any`; `Validate` starts with `if err := m.Validate(formats)`: any call overflows the
  stack. Invalid spec (`items in definitions.Zones is required`), reached only with `--skip-validation`, as D25/D30.
  Fix: return an error when `type: array` has no `items`, or render no self-call. Fixture
  `testdata/bugs/1171/swagger.yaml`; no test uses it, and the codegen nonreg suite only builds it.

  ```yaml
  Zones: {type: array, properties: {name: {type: string}}}
  ```
- ✅ Fixed by PR #3704: **D52 — #3690: a `$ref` to a `$ref` definition loses its validations, or does not build, depending on the names**
  (found 2026-12-28, also in v0.38.0). `makeNewType`, called by `shortCircuitNamedRef` with an empty schema, overwrites
  the alias in `Definitions`: models whose name sorts after the alias see an untyped value. Silent; the most serious of
  this batch. Fixing it exposes D55 for every order of names.
- ✅ **D53 — #3691: a map of inline tuples does not generate**: already fixed on master, probably by PR #3698 (checked
  on 36f9180af, 2026-12-28). The issue is still open (2026-12-29), and so is PR #3700 for it. To do: remove its exclusion in `deepCopyMatrix`
  (`generator/deep_copy_test.go`); the matrix passes without it.
- 📝 (rechecked 1ceb8fed1: `rendered Go that does not format`) **D66 — a map of arrays of inline tuples does not generate** (found 2026-12-28, no issue): `type Arr map[string][]`.
  A map of arrays of maps of tuples fails too; PR #3700 fixes only that second shape.

  ```yaml
  Arr: {type: object, additionalProperties: {type: array, items: {type: array, items: [{type: string}, {type: integer}]}}}
  ```
- ✅ Fixed on 1ceb8fed1 (rechecked 2026-12-29: builds and round-trips; PR not traced, probably #3706):
  **D67 — an inline tuple with an inline `allOf` element does not build** (found 2026-12-28, no issue):
  `cannot use &dataP1 (value of type *struct{...}) as struct{...} value`. PR #3700 fixes it for maps only.

  ```yaml
  Obj: {type: object, properties: {a: {type: string}}}
  Holder: {type: object, properties: {p: {type: array, items: [{type: string}, {allOf: [{$ref: '#/definitions/Obj'}, {type: object, properties: {c: {type: string}}}]}]}}}
  ```
- ✅ Fixed by PR #3704: `--with-deep-copy`: **D54 — #3692** (a `$ref` to an untyped definition is shared), **D55 — #3693** (alias of a
  primitive), **D56 — #3694** (alias of a base type), **D57 — #3695** (inline tuple with a polymorphic element).
  The last three do not build. Fix them together, against a matrix of kinds and positions.
- ✅ Fixed by PR #3704: **D61 — an object with properties and `additionalProperties: {$ref}` to a named array or
  map does not generate or build** (found 2026-12-28, no issue). Array: `items schema not defined for additional
  property in "MoreTags"`. Map: `declared and not used: k`.

  ```yaml
  Tags: {type: array, minItems: 2, items: {type: string}}
  MoreTags:
    type: object
    properties: {n: {type: string}}
    additionalProperties: {$ref: '#/definitions/Tags'}
  ```
- ✅ Fixed by PR #3706 (`ad30608f6`): **D63 — `--with-deep-copy` does not build for a hierarchy with an intermediate type** (found 2026-12-28, no issue).
  `DeepCopy<Base>` switches on `case *Mammal`, a pointer to an interface: `impossible type switch case: *Mammal`. Any
  intermediate type repeating the discriminator, e.g. the spec of #3639 with `--with-deep-copy`. Also: the intermediate's
  own array properties are copied as `out.Legs` instead of `out.legsField`. Fix on `lab/base-name-payload`, second commit,
  fixture `testdata/bugs/deep-copy-intermediate`.
- ✅ Fixed by `0196a8902` (PR #3711, merged 2026-12-29; fixture `testdata/bugs/intermediate-map`): **D64 — a leaf under an intermediate type drops the `additionalProperties` of the base type** (found 2026-12-28, no
  issue). Silent. `Dog` (allOf `Animal`) keeps `"color"`; `Cat` (allOf `Mammal`, allOf `Animal`) loses it, and so does a
  value of `Mammal` itself once #3639 is fixed: the intermediate's `GenSchema` has no `AdditionalProperties` of its own.

  ```yaml
  Animal: {type: object, discriminator: kind, required: [kind], properties: {kind: {type: string}}, additionalProperties: {type: string}}
  Mammal: {discriminator: kind, allOf: [{$ref: '#/definitions/Animal'}, {properties: {legs: {type: integer}}}]}
  Cat: {allOf: [{$ref: '#/definitions/Mammal'}, {properties: {lives: {type: integer}}}]}
  ```

  2026-12-29 sweep: for `true` and a schema, an intermediate value and a leaf under it drop the extra keys, in default,
  objmap and strict. Cause: `parentDefinition` (`model.go`) replaces the members of an intermediate with its
  `ChainProperties` and sets `AllOf = nil`: the map of the root goes with the members, so `extraKeysOf` (now
  `undeclaredKeysOf`) finds no owner. Maps at several levels of the chain: D83.
- ✅ Fixed by `44f43841f` (PR #3711, merged 2026-12-29; fixture `testdata/bugs/objmap-true`): **D72 — `--with-object-as-map` with `additionalProperties: true` rejects every value that is not an object**
  (found 2026-12-29, sweep, no issue). `{"a":"x","extra":"e"}` fails: `json: cannot unmarshal string into Go value of
  type map[string]interface {}`, at every position (definition, property, items, map values, allOf, base, subtype).
  Cause: `buildAdditionalProperties` types the values of `true` as `type: object`, which objmap turns into a map.
  The values of `true` are any JSON value.
- ✅ Fixed by `cdecb8cdb` (PR #3711, merged 2026-12-29; fixture `testdata/bugs/allof-map`): **D73 — an allOf with `additionalProperties` next to it loses its members** (found 2026-12-29, sweep, no issue).
  Silent. `T: {allOf: [{$ref: R}, {properties: {a}}], additionalProperties: {type: string}}`: `UnmarshalJSON` comes from
  `serializers/additionalproperties.gotmpl`, not the allOf one. It never copies stage 1 into the struct (`R` and `A`
  stay empty) and removes no declared key, so `r` and `a` land in the map: the JSON round-trips, the Go value is wrong.
  With strict, `R`'s strict decoder rejects `"a"`. `additionalProperties` on an inline or a `$ref` member works.
- ✅ Fixed by `f2874cc3b` (PR #3711, merged 2026-12-29; fixture `testdata/bugs/strict-polymorphic`): **D74 — `--strict-additional-properties` does not reject unknown keys in a polymorphic hierarchy** (found
  2026-12-29, sweep, no issue). Silent. With `false` or no `additionalProperties`, a base value, a leaf, an
  intermediate, a leaf under it, a subtype with its own `false`, and a base held by a property all drop the unknown
  key instead of returning `json: unknown field`. `serializers/sub-type.gotmpl` and the base's unexported struct have
  no strict path; the plain allOf has one (`StrictAllOf`, `DeclaredKeys`, PR #3667).

  D64, D73 and D74 share one question: who owns the keys that no type of a composition declares, a map, an error
  (strict) or nobody (dropped)? Before round 4, two models answered it: `ExtraKeys` (subtypes, maps only) and `StrictAllOf` with
  `DeclaredKeys` (plain allOf, strict only). Both start from `collectDeclaredKeys`. Answered by `17a22d778` (PR
  #3711): one model, `GenSchema.UndeclaredKeys`, with the declared keys and either `Reject` or the map field.
- ✅ Fixed by `80d035f2e` (PR #3711, merged 2026-12-29; fixture `testdata/bugs/map-field-name`): **D65 — a base type with `additionalProperties` and a property named like the type does not build** (found
  2026-12-28, no issue). The map field takes the type's name (`Shape`), the discriminator `shape` gives a `Shape()`
  method: `field and method with the same name Shape`, in the base type and its subtypes.
  Wider than polymorphism: any property whose Go name is the type's (plain object, `x-go-name`, anonymous or `$ref`
  values, a base property, a subtype property named like its base) fails the same way, in default, objmap and strict.
  Fix (Fred: option B, 2026-12-29): `GenSchema.MapField` holds the field name; `mapFieldName` (`reserved_names.go`)
  renames the map `<Type>AdditionalProperties` with a `codegen.name-conflict` warning when a property, a method or,
  for a base type, a subtype property takes the name. Value expressions and templates read `MapField`. Fixture
  `testdata/bugs/map-field-name` (default, strict, deep copy).
- ✅ Fixed on 1ceb8fed1 (rechecked 2026-12-29: `p` decodes to `*Dog` and round-trips; PR not traced, probably #3704):
  **D62 — an alias of a polymorphic base type is not decoded as polymorphic** (found 2026-12-28, no issue).
  `polymorphism.go` and `discriminators.go` look a `$ref` up by name and do not follow aliases. A property compiles, then
  fails: `cannot unmarshal object into Go value of type models.Pet`. A tuple element does not build when the alias sorts
  after its holder; with D52 fixed, it never builds. An array definition of the alias gets no `DeepCopy`.

  ```yaml
  Pet: {type: object, discriminator: kind, required: [kind], properties: {kind: {type: string}}}
  AliasOfPet: {$ref: '#/definitions/Pet'}
  Holder: {type: object, properties: {p: {$ref: '#/definitions/AliasOfPet'}}}
  ```
- ✅ Fixed by PR #3704: **D60 — `--with-deep-copy` shares the data of types defined from `strfmt.Base64` or
  `strfmt.Binary`, and of nullable arrays and maps** (found 2026-12-28 by the matrix, no issue).
- ✅ Fixed by PR #3685 (follow-up #3696, v0.40.0): **D50 — #3682: an inline tuple with 11 elements or more is read and written in the wrong order** (found
  2026-12-28). Its properties `P0`, `P1`, ... are sorted by name: `P0, P1, P10, P11, P2`. `UnmarshalJSON` and
  `MarshalJSON` follow that order.
- ✅ Fixed by PR #3686: **D51 — #3683: `--with-deep-copy` does not build for an `allOf` with a `$ref` to a definition that is itself a
  `$ref`** (found 2026-12-28): `cannot use &out.Aliased (value of type *Aliased) as *Named value`.
- ✅ Fixed by PR #3681: **D38 — #3653**. Without a `yaml` tag, the
  `additionalProperties` field (`json:"-"`) is still written in YAML under its lowercase Go name.
- ✅ Fixed by PR #3706: **D48 — #3679: an array of a polymorphic type inside an inline `allOf` does not build** (found 2026-12-28).
  The anonymous struct has a private `petsField`; the validators read `m.Stock.Pets()` and, on master, `m.petsField`.
  A private field in an anonymous struct cannot have an accessor, nor be marshalled: it must be public there.
  Fix: hoist the property into a named type, as plain inline objects are (option B in
  [allof-polymorphic-array.md](allof-polymorphic-array.md)). Lab on `lab/allof-polymorphic-array`.
- ✅ Fixed by PR #3706 (D70 hoist; rechecked on 1ceb8fed1 under Go 1.26): **D58 — an anonymous `allOf` property loses data when one `$ref` member has its own `UnmarshalJSON`** (found
  2026-12-28, no issue). The method is promoted to the anonymous struct and decodes all of it: the other members'
  fields stay empty. Silent. Here `StockNamed` holds a polymorphic array, so it has `UnmarshalJSON`; `label` and `note`
  are lost.

  ```yaml
  Plain: {type: object, properties: {label: {type: string}}}
  StockNamed: {type: object, properties: {many: {type: array, items: {$ref: '#/definitions/Pet'}}}}
  Shop:
    type: object
    properties:
      refMixed:
        allOf:
          - $ref: '#/definitions/Plain'
          - $ref: '#/definitions/StockNamed'
          - {type: object, properties: {note: {type: string}}}
  ```
- ✅ Fixed by PR #3706 (D70: `refOnly` is lifted to `*Named`, `refTwo` hoisted; both validate, rechecked on
  1ceb8fed1): **D59 — the `$ref` members of an anonymous `allOf` property are not validated** (found 2026-12-28, no issue).
  `Shop.validateRefOnly` returns nil: `Named.Validate` is never called. Inline members are validated. Silent. A fix in
  the validator template keeps the Go types; hoisting the property would change them.

  ```yaml
  Named: {type: object, properties: {code: {type: string, minLength: 2}}}
  Shop:
    type: object
    properties:
      refOnly: {allOf: [{$ref: '#/definitions/Named'}]}
  ```
- ✅ Fixed by PR #3681: **D49 — #3680: the errors of a tuple held by a property name its elements `P0`** (found 2026-12-28).
  `pair.P0.name` for a property, `0.name` for a tuple definition.
- ✅ Fixed by PR #3678: **D44 — #3674: a polymorphic type with a validated inline `allOf` property does not build** (found 2026-12-28). The
  nested validation is rendered inline and reads `m.Host.Name`, but `Host` is an accessor: `m.Host().Name`.
- ✅ Fixed by PR #3678: **D45 — #3675: a required property without a type inside an inline `allOf` does not build** (found 2026-12-28).
  `mapvalidator` and `mapcontextvalidator` check `{{ .ReceiverName }}.{{ .GoName }} == nil`, not `.ValueExpression`.
- ✅ Fixed by PR #3678: **D46 — #3676: a required inline `allOf` property makes all its nested properties required** (found 2026-12-28).
  `NewStructBranch` inherits `Required` from its parent and never resets it. The fix changes field types (`*string` →
  `string`) where the shape occurs.
- ✅ Fixed by PR #3678: **D47 — #3677: validation errors repeat the path of inline objects** (found 2026-12-28): `deep.deep.inner.deep.inner.name`.
  `buildProperties` gives the hoisted type the path of its parent, and the parent adds it again with `ValidateName`.
- ✅ Fixed by PR #3673: **D43 — #3671: a server rejects every value of an array parameter with an `enum`** (found 2026-12-27 with the custom
  formats). `validate.EnumCase` compares `[]string` to `[]any`. Query, header and inline body; models are fine, they decode the
  `enum` into the Go type.
- ✅ Fixed by PR #3706 (maps) and #3684 (arrays): **D7 / D31 part 1 — #3642: a base type's hoisted inline item type is sometimes not declared** (found 2026-12-08,
  again 2026-12-24). `testdata/bugs/1487/fixture-polymorphism.yaml` declares `MyBaseTypeMyObjectResellersItems0` in
  only some runs; otherwise `my_base_type.go` uses it undefined. Cause (review M1): `buildArray` writes the hoisted
  `$ref` through a pointer shared with the loaded spec, and models are built in map order, so whichever of base or
  subtype builds first gets the declaration. Prototype in
  [references/polymorphism-allof-review/d7-d31-prototype.diff](references/polymorphism-allof-review/d7-d31-prototype.diff).
  Reduced spec in the issue: 1–3 runs of 10 fail on master.
  2026-12-28: arrays fixed by fdf91cb7d (#3684); **maps were not**: a base type with `additionalProperties` of inline
  objects (`PetBowlsAnon`) failed 10 runs in 10 on 36f9180af. Same shared-pointer write, in `newMapStack`. Fix and
  fixture `testdata/bugs/3642` merged with PR #3706.
- ✅ Fixed by `11b0b6f24` (PR #3706, merged; the all-of serializer now calls `Unmarshal<Base>(reader, consumer)`): **D71 — an inline allOf property composing a base type with an inline object loses the base part** (found
  2026-12-29, PR #3702 fixture `Shipment.carrier: allOf: [$ref Party, {properties: {note}}]`, `Party` with a
  discriminator). Master renders `struct{ Party; Note string }`: it builds, decodes without error, and marshals
  `{"Party":null,"note":"n"}`. With the D70 hoist (`ecc287bf7`), `ShipmentCarrier` does not build: the allOf serializer
  calls `UnmarshalParty(&ao0)`. In JSON Schema terms the property is an inline subtype of `Party`: no v0.x model for it.
- ✅ Fixed by `11b0b6f24` (PR #3706, merged): **D70 — an anonymous struct field that embeds a type with `UnmarshalJSON` skips it on Go ≤ 1.26** (found
  2026-12-28, PR #3706 CI, windows oldstable). An inline `allOf` property with one `$ref` member renders as
  `NamedMember struct{ StockNamed }`. `encoding/json` before Go 1.27 takes the address only of a named type, so it never
  calls the promoted `(*StockNamed).UnmarshalJSON` and decodes field by field: `map[string]Pet` fails ("cannot unmarshal
  object into Go struct field .namedMember.StockNamed.byName of type models.Pet"). Go 1.27 calls it. Marshal is not
  affected (value receiver). Reduced Go program: scratch `json126/main.go`; 1.25.9 and 1.26.12 fail, 1.27.5 passes.
  Pre-existing on master; any `$ref` member type with a custom `UnmarshalJSON` (polymorphic holder, subtype,
  additionalProperties, strict) is hit. The #3679 fixture `Shop.namedMember` exposes it.
  Measured (probe, 2026-12-28): on Go 1.26 additionalProperties lose keys and polymorphic holders lose data; a subtype or
  a nested allOf fails only in strict mode; two `$ref` members fail on every Go version; a tuple is not affected (already
  a plain `Pair` field); `allOf: [$ref Pet]` (base type) rendered `struct{ Pet }` and failed on every version.
  Rule (Fred, 2026-12-28: "codegen limitations on anonymous declarations must be decided by hoisting to a type"): a single
  `$ref` object or base type property is lifted to the `$ref` (`liftSingleRefAllOfChildren`); any other inline allOf
  property embedding a `$ref` member is hoisted (`embedsRefMember`). Fixture `testdata/bugs/allof-ref-member`, default
  and strict, with an `Alt` rename and the #3657 spec. Also fixes D37: the commit has `Fixes #3657`.
- ✅ Fixed by `aff7078ea` (PR #3684; #3647 closed 2026-12-29): **D31 part 2 — #3647: two inline
  item types get the same hoisted name** (found 2026-12-24). `uniqueTypeName` adds `Alt`, `Alt2`, ... and a
  `codegen.name-conflict` warning; Fred keeps the `Alt` suffix (2026-12-28). `makeNewType`
  overwrites a hoisted name taken by another schema (`blueprintInputs[]` and `blueprint.inputs[]` in
  `testdata/bugs/1277/fixture-cloudbreak-1277.json`); the property order picks the winner, and the loser's properties
  are lost. Needs D7's fix first (same prototype). Part 3 (`testdata/bugs/1429/swagger.yaml`, `--with-expand`) is an
  invalid spec: ⛔ not filed.
- ✅ Fixed by PR #3687: **D25 / D30 — #3646: panic in `NewSliceBranch` on `items` with `type: object`** (found 2026-12-14, again
  2026-12-23). Invalid spec, reached only with `--skip-validation` (`testdata/bugs/1238/swagger.yaml`). `buildItems`
  checks only `Items != nil`; fix: return an error when `Type` is set and is not `array` (3 lines, prototyped in
  [references/polymorphism-allof-review/d30-prototype.diff](references/polymorphism-allof-review/d30-prototype.diff)).
- ✅ Fixed by PR #3673: **D32 — #3648: enum of a property inside an inline allOf calls an undeclared validator** (found 2026-12-24).
  Also without `--with-expand` (rechecked 2026-12-27). `schemavalidator.gotmpl` declares enum helpers only for the
  type's own properties and allOf members, named by property only, so a nested one is undeclared or collides with
  another property of the same name. Details: [enum-data-model.md](enum-data-model.md) appendix C.
- 📝 **D33 — #3649: `x-go-type` with a type of `strfmt` never generates** (found 2026-12-27 on master b73dde614,
  preparing the format registry). `package aliased as "strfmtext" points to different packages`. Workaround: use the
  `format`.
- 📝 **D9 — #3650: a required `$ref` to an `x-go-type` with `hints.kind: interface` calls `Validate`** (was ⛔ v2).
  Workaround verified 2026-12-27: `noValidation: true` (documented in `external-types.md`).
- ✅ Fixed by `c272293c7` (PR #3707, merged 2026-12-29), with `GET /users/id` next to `GET /users/{id}`: **D19 — #3651: an operation without operationId is replaced by one whose operationId equals its generated name**
  (found 2026-12-11). `gatherOperations` renames the second to the same name, and it replaces the first; no warning.
- ✅ Fixed by `5a03b94c2` (PR #3707, merged 2026-12-29), server and client: **D22 — #3652: two security schemes with the same Go name** (found 2026-12-13). `my-key` and `my_key` both give
  `MyKeyAuth`. Same with the fields of `generate client --with-auth`.
- ✅ Fixed by PR #3684: **D28 — #3640: a subtype drops an `additionalProperties` member of its `allOf`** (found 2026-12-22, with #1450).
  Filed as variant B of #3640, which covers `additionalProperties` anywhere in a polymorphic hierarchy (replaces #2220).

### `generate cli` (waits for the cli rethink)

`generate cli` needs a rethink as a whole (Fred, 2026-12-11). Resume from [cli-polymorphism.md](cli-polymorphism.md).

- ⏸️ **D14 — #3658: `generate cli` does not build with a discriminated type** (found 2026-12-08). The cli templates
  treat the `models.Pet` interface as a struct. Repro also in `hack/codegen-playground/presets/polymorphism.yaml`;
  `TestPresetsBuild` lists it as known broken.
- ✅ Issues closed by contributor PR #3664 (merged 2026-12-27; the 69-spec cli sweep not rerun): **D20 — `generate cli`
  does not build on 11 of 69 specs without a discriminator** (found 2026-12-11). Causes
  filed 2026-12-27, each with a reduced spec:
  - #3659: the default of an array parameter renders `[]any{…}` (1753, 2096);
  - #3660: flag registration function names clash (`getMail` + `labels` vs `getMailLabels`; 733);
  - #3661: operations tagged `formats` use the client package name instead of its alias (2306, 26 errors).

  ✅ All three fixed by PR #3664, merged 2026-12-27. Closed since: #3668 (tags named after an imported package) by PR #3688,
  #3669 (same parameter name in `path` and `query`) by PR #3672.

  Not reproduced on 2026-12-27 with the files tried (`909/fixture-909-1.yaml`, `217/map.yml`,
  `1437/fixture-1437-2.yaml` build): an array of strfmt values assigned as a pointer (909), calls to
  `registerModelXFlags` never generated (217, strict-additional-properties), a composite literal of an interface type
  (1437, 2919/client.yml). 🔍 Recheck with the cli rethink; the 2026-12-11 sweep did not record the exact files.

### v2

- ⛔ **D8 — #1561: nullable primitives in maps and slices.** Deferred to the v2 pointer rethink
  ([codegen-quirks.md](codegen-quirks.md), [nullability-pointer-rendering.md](archives/nullability-pointer-rendering.md)).
- Nothing left here: D27 (#3656) moved to the lab, see v0.x.

### future/maybe

- ⏸️ **D29 — #3655: full flatten generates an unused model for a shared response's inline schema** (found 2026-12-22,
  with #3126). `expand` copies `#/responses/X` into each op, so `nameInlinedSchemas` names the body per op and once
  more as `responsesXSchema`. Workaround verified 2026-12-27: add `--with-flatten=remove-unused`.

### Known limits, no defect ID

- ⏸️ **Objects without properties** (probed by Fred 2026-12-22, documented in `mapping.md#object-as-map`, no fix in
  v0.x: the allOf logic would need a rewrite). `{type: object, additionalProperties: false}` stays `any`, no
  `Validate`, accepts any JSON. `allOf` of members without properties: `any` members accept non-objects; map members
  duplicate keys on `MarshalJSON` (`{"a":1,"a":1}`): that part is #1880.

### Fixed

- ✅ **D18 — an array of a discriminated base type rendered as an interface with methods** (found 2026-12-11). Fixed by
  #3638: a named array of a base type renders as `type Pets []Pet` with an `UnmarshalJSON`.
- ✅ **D26** — done 2026-12-22 with #1450, for v0.39.0: `liftSpecialAllOf` returns early when a member is a
  discriminated base type, so a subtype stays a struct.

## Appendix: feature requests (not defects)

- ✅ #2132: `swagger serve --watch` (d1cb2b12e, release-v038).
- #2780: reuse handlers across generated servers. A maintainer called it a valid use case.
