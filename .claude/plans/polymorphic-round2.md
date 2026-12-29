> [!NOTE]
> Last revision: 2026-12-28 — PR #3684 merged (adc8ff0c2). PR #3698 open (branch `fix/mapstack-hoisted-items`, on e2118d172): the
> `mapStack.Build` fix for maps of arrays whose items become a new type (regression from fdf91cb7d, now on master), one
> level and nested; test `TestModelBuild_MapOfArrays` over `testdata/codegen/map-of-arrays.yaml` (inline/$ref ×
> polymorphic/plain × one/two levels × property/definition); regen-diff 490 specs × 3 modes: no output change.
> Open defect: an inline discriminated schema (rare: inspect separately, per Fred) renders as an interface with pointer-receiver methods (5 build errors per
> type) and an unmarshal func reading the key "" (empty DiscriminatorField); master too.
> #3642 looks fixed on master by fdf91cb7d (no write of the hoisted $ref into the spec): 50/50 runs build, identical
> output; 762779f13 failed 1 run in 10. Issue still open.
> (lab branch `lab/polymorphic-round2` in `.worktrees/polymorphic-round2`, from master 25a7be15b).

# Polymorphic types, round 2

## Summary

Three v0.x issues opened during the polymorphic-roles triage, now that #3638 (roles, `PolyKind`, `polymorphicDecoder`)
and #3667 (allOf member kinds, one owner per JSON key) are merged:

- #3641: a tuple element of a polymorphic type does not build;
- #3640: polymorphic types drop their `additionalProperties`.

The three issues reproduce on master 25a7be15b. Each has a cause we can name, and each fix reuses what is already built.
Reproducers: `scratchpad/poly2.*/{n2a,n2b,n2c,n3,n5,n5x}` (specs from `references/polymorphic-roles/new-issues/`).

## Context

### #3643: moved out

Not specific to discriminators: templates use `.Name` (the `x-go-name`) where they need the JSON name. Fred
(2026-12-27): v0.x fix, own lab branch. See `json-facing-names.md`. Notes below kept for reference.

`makeGenSchema` sets `GenSchema.Name = sg.GoName()` (`model.go:1870`), and `goName` returns `x-go-name` when set.
`OriginalName` keeps the JSON name. `PrintTags` (ordinary struct fields) uses `OriginalName`, so plain structs are right.
`schemabody.gotmpl` uses `jsonFieldTag .Name` at 7 sites, and many templates compare `$.DiscriminatorField` (a JSON name)
with `.Name`.

Wider than reported: any base-type property with `x-go-name` is written under its Go name (`n5x`: `name` with
`x-go-name: PetName` comes out as `"PetName":"Rex"`). The subtype's own properties are right.

### #3641: accessor on one side, field on the other

The tuple struct declares the polymorphic element as `p1Field Pet` with `P1()`/`SetP1()` accessors, the way a subtype
holds base-type properties. `serializers/tuple.gotmpl` assigns `m.P1 = &dataP1` (and decodes into the interface with
`json.Decode`, which cannot work); validators call `m.P1.Validate`. `additionalItems` of the same tuple decode with
`polymorphicDecoder` since #3638.

### #3640: no owner for unknown keys in a hierarchy

- Base `additionalProperties` (n2a): `Component` declares `ObjectAdditionalProperties map[string]any` but its
  `UnmarshalJSON`/`MarshalJSON` never fill or write it. `object.go` carries "AdditionalProperties in base type should be
  handled just like regular properties"; `schema.gotmpl` has `TODO(fred): handle AdditionalProperties in base type`.
- Inline member (n2b): `AO1AdditionalProperties` is declared, never filled.
- On the subtype next to `allOf` (n2c): the getter template emits a bare interface method
  `ComponentAdditionalProperties() map[string]any` at file level, and field names disagree (`...Field` vs plain): the
  output does not parse.

## Trajectory

1. ⛔ #3643: moved to `json-facing-names.md` (own lab).
2. ✅ #3641: a polymorphic tuple element becomes a public interface field, decoded with `polymorphicDecoder`.
3. ✅ #3640: a subtype keeps the keys that no member of the hierarchy declares, in one map (24171d2f7).

Checkpoint after each step: regen-diff against `swagger-master2` (all specs, plus expand/object-as-map/strict for the
polymorphic ones), build every changed output, round-trip program per issue. Stop and reassess if a step changes output
outside its target forms.

## Actions

### Step 2: #3641 ✅ (lab, 60ff4e0d0)

Done, see Achievements.

### Findings during step 2

1. ✅ **Regen-diff spec selection missed 218 of 490 specs** (`swagger: '2.0'`, single quotes): the allOf lab (#3667) was
   checked on 272 specs only. Rerun pre-#3667 (08c1f506d) vs master (25a7be15b) on the 218: 24 specs change; 3 outputs
   improve; one gets worse: `1487/fixture-polymorphism` under `--with-expand`, 364 → 367 errors,
   `declared and not used: ao0JSON` (a polymorphic allOf member got a key filter it never reads). Fixed in this lab
   (`allOfKeys.whole`): 361 errors now.
2. ✅ **Non-deterministic generation** (hit several times in earlier labs): `1487/fixture-polymorphism.yaml` defined
   `MyBaseTypeMyObjectResellersItems0` in 2 runs out of 6. Cause: `buildArray` hoists anonymous items, then writes
   `sg.Schema.Items.Schema = $ref`; `Items` is a pointer shared with the spec, so the first definition to build the base
   type (often a subtype, in map order) hid the items from the base type itself, which then never rendered the type.
   Same pattern on `AdditionalProperties.Schema`, `AdditionalItems.Schema` and enum items. Fixed: copy the pointer
   first (`withItems`, `withAdditional`). Checks: every testdata spec generated 4 times, identical; the allOf /
   discriminator specs twice in expand, object-as-map and strict, identical (master: this spec differs in default and
   strict); lab vs master, default mode: only the 3 tuple specs differ. Test `TestModelBuild_DoesNotHideAnonymousItems`
   builds the subtype first (red without the fix).
3. ✅ **#3676 (required leaks into an inline allOf), found while starting #3640.** `NewStructBranch` clones the owner
   context, `Required` included, and only ever set it to true: under a required property that holds an inline allOf,
   every property of the members came out required (`Deep.host.inner` one level deeper, too). Fix:
   `pg.Required = slices.Contains(sg.Schema.Required, name)`. Test `TestAllOfMemberPropertiesRequired`, fixture
   `testdata/bugs/3676`. Regen-diff: no output change. Same family as #3640 (state a child context keeps from its
   owner), different code.
4. ✅ **Hoisted type names collide (master too).** `makeNewType` wrote `Definitions[name]` with no check: two anonymous
   schemas hoisted to the same name (cloudbreak `blueprint.inputs[]` / `blueprintInputs[]`), or a hoisted name equal to
   a user definition (`HolderBarsItems0`), lost one type, non-deterministically. Fix: `uniqueTypeName` suffixes `Alt`,
   `Alt2`... with a `codegen.name-conflict` warning; properties and models are built in sorted order so the suffixes
   are stable; `buildAllOf` clones the shared `AllOf` slice. The self-replacing alias (`2604`, `ComposedIface`) calls
   `makeNewType` directly. Test `TestModelBuild_HoistedTypeNames`, fixture `testdata/codegen/hoisted-name-collision.yaml`.
   Regen-diff, 490 specs × 4 modes: only cloudbreak and docker under expand change (docker 92 → 36 errors); 3 runs
   identical.
   - 🔍 Left: an anonymous schema equal to a definition keeps its name and is declared twice (docker under expand:
     `Container.Config` hoists `ContainerConfig`, 36 errors, on master too). Fix would reuse the definition's type
     instead of rendering it again.

5. ♥️ **v2**: polymorphic properties of plain structs use private fields + accessors (`Holder.Pet()`), which only
   subtypes need (they implement the base interface). Not changed in v0.x (API).

### Step 3: #3640 ✅ (lab, 24171d2f7)

1. ✅ `GenExtraKeys` on the subtype (`extraKeysOf`, end of `makeSubTypeHierarchy`): field, value schema, declared keys
   (`collectDeclaredKeys` over the definition). `sub-type.gotmpl` fills it after `*m = result` and writes it as `b3`.
2. ✅ Owner: the subtype's map, else its first inline member's, else the base's. A hoisted inline member that keeps
   keys (`CapturesKeys`, from #3667) decodes itself and owns them, unless the subtype has a map: it then gets
   `OwnKeysOnly`.
3. ✅ Named non-base members decode alone (with `allOfMemberKeys` when they capture keys) and are no longer embedded
   in `data`: embedded, their `UnmarshalJSON` was promoted and decoded the whole `data` struct (typed variant B lost
   `kind` into a map of integers, pre-existing).
4. ✅ Variant C: no bare `mapOrSliceGetter` at file level; the subtype's own map is an exported field.
5. ✅ A non-subtype rendered by `sub-type.gotmpl` (`Graph`, 1409: plain struct with polymorphic properties) keeps the
   old `IsAdditionalProperties` path.
6. 🏁 Fixture `testdata/bugs/3640` (A, typed B, C, base + subtype maps, subtype + hoisted member maps, three levels,
   holder); fails on the lab head (variant C does not format).
7. Regen-diff vs lab head: 33 outputs change (154 subtypes keep extra keys, mostly bitbucket; 19 named members
   decode alone), no build error added, 2 runs identical.

### Findings during step 3

1. 🔍 **The concrete base type drops everything** (master too): `{"type":"Object","id":"i","extra":42}` through
   `UnmarshalObject` gives `*object` that marshals to `{}`: private fields, no serializer. Not about maps.

### Decisions (Fred, 2026-12-27)

1. ✅ **#3643 scope.** Own lab, see `json-facing-names.md`. Original question: Fix the template uses (`OriginalName`), or make `GenSchema.Name` the JSON name everywhere?
   The second is the right model but touches every template that reads `.Name`: v2 material. Proposal: template uses.
2. ⏳ **#3641 shape.** Agreed public field, on a wrong premise: a plain struct with a `Pet` property also uses
   `petField` + `Pet()`/`SetPet()` (checked `holder.yml`), so accessors are the general convention. Re-asked: keep accessors
   and fix `tuple.gotmpl` + the element value expression (`()`), or public field. Public field `P1 Pet` (no accessors), or keep `p1Field` + `P1()` and fix the serializer?
   Proposal: public field. Accessors exist so that a subtype satisfies the base interface; a tuple is never part of a
   hierarchy, and its `additionalItems` already is a public slice. The output never built, so no compatibility cost.
3. ✅ **#3640 owner.** Agreed as proposed. When the base and the subtype (or its member) both declare `additionalProperties`, which map
   keeps the unknown keys? Proposal: the subtype's own map when it has one, else the base's; one owner, as in #3667.
   The base interface gets no accessor for the map in v0.x (an interface change).

## Achievements

### Step 2: #3641 (2026-12-28, 60ff4e0d0) ⭐⭐

- `schemabody.gotmpl`: a base-type tuple element renders `tuplefield` (`P1 Pet`); `schema.gotmpl`: no accessors for
  tuple elements; `structfield.gotmpl`: `tuplefield` always prints the doc comment.
- `tuple.gotmpl`: an element that holds a polymorphic value decodes with `polymorphicDecoder` (`Unmarshal<Base>`).
- `buildProperties`: no `()` on the value expression of a discriminated property of a tuple (inline tuples are built
  as objects), so validators call `m.P1.Validate`.
- Fixture `testdata/bugs/3641` (tuple definition, inline tuple, missing element, unknown discriminator), built with
  `--skip-validation`: fails to build on master. Expectations of `1487/fixture-polymorphism` (`TupleOfBaseTypes`) and
  `fixture-basetypes` (`TrivialInTuple`) updated: they asserted the accessor form, which never built.
- Agreement test: two known divergences added (an inline tuple of a base type gets `HasBaseType`; pre-existing, shown
  by the new fixture).
- Regen-diff master vs lab, all 490 specs × 4 modes for polymorphic/allOf ones: 15 outputs change; tuple build errors
  gone in default/objmap/strict; under expand, every changed output has the same or fewer errors.
- Also: `markMemberKeys` leaves a polymorphic allOf member unfiltered (#3667 expand regression, see findings).
