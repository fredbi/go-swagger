# Triage: v2 + discriminator issues against master 8790e6a2e (2026-12-26)

Binaries: `swagger-master` (8790e6a2e). Prototype fixes built from a scratch clone (`src/`), patch in
`fix-a1-and-map-alias.patch` (2 files, +41 −3). Helpers: `run.sh` (generate + build), `regen.sh` (regen-diff of the 52
`testdata` specs that contain `discriminator`, model only, both sides compiled).

| Issue | Title | Status on master | Proposal | Reason |
|---|---|---|---|---|
| #232 | Redesign polymorphic model rendering | design question; concrete shapes in it partly break | V2 (retitle as design issue) | no defect of its own; its examples are A1, A2, #1570 |
| #1570 | Unmarshalling maps of discriminated types | still reproduces (runtime) | V0X-FIX (map alias), V2 (map property) | compiles, `json.Unmarshal` fails on `map[string]Base` |
| #1757 | Client fails when server adds a subtype | still reproduces (by design) | V0X-DOC now, V2 option | template override skips unknown subtypes; verified |
| #2198 | Array of items with discriminator fails | still reproduces (= A1) | V0X-FIX | 3-line fix + 12-line `UnmarshalJSON`; prototype compiles and round-trips |
| #2220 | Base type with additionalProperties | partly: compiles, extra keys silently dropped; one variant does not format | V2 (+ small V0X-FIX for the unformattable variant) | = D28 and wider |
| #2413 | Discriminator and allOf generates invalid Go | still reproduces (= A4, 8 errors) | V0X-DOC + V2 | inlining the base properties works today |

---

## #2198 — array definition whose items are a base type

1. A named `type: array` definition with `items: {$ref: <base type>}` is generated as an interface; it does not compile.
2. **Still reproduces.** Reduced spec (`s2198.yml`):

   ```yaml
   swagger: "2.0"
   info: {title: t, version: '1'}
   paths: {}
   definitions:
     pet:
       type: object
       discriminator: petType
       required: [petType]
       properties:
         petType: {type: string}
         name: {type: string}
     dog:
       allOf:
         - $ref: "#/definitions/pet"
         - properties:
             bark: {type: string}
     pets:
       type: array
       items:
         $ref: "#/definitions/pet"
   ```

   `swagger-master generate model -q -f s.yml -t DIR && go build ./...`:

   ```
   models/pets.go:84:9: invalid receiver type Pets (pointer or interface type)
   models/pets.go:87:22: invalid argument: m (variable of interface type Pets) for built-in len
   models/pets.go:88:7: cannot index m (variable of interface type Pets)
   ```

   The polymorphic unmarshaller is also emitted for it with an empty discriminator (`getType.Empty`, `json:""`).
   The issue's own spec fails the same way with `generate server` (`test_items.go`). A property
   `{$ref: '#/definitions/pets'}` in another object adds 6 more errors: `cannot call m.Pets (variable of interface
   type Pets): Pets is not a function`.

3. **Cause (verified by fixing it):**
   - `generator/model.go:1394` (`buildArray`): `sg.GenSchema.IsBaseType = elProp.GenSchema.IsBaseType` copies
     base-type-ness from the element to the array. `makeGenSchema` reset it at `model.go:2252` but `buildItems` runs
     after (`model.go:2274`).
   - `generator/templates/schema.gotmpl:1`: `{{- if and .IsBaseType .IsExported (not .IsSuperAlias) }}` sends the array
     to `schemaPolymorphic`.
   - Property case: `model.go:2197` appends `()` to the value expression of any array whose element is a base type,
     including a `$ref` to a named alias, which is a plain exported field.
4. **V0X-FIX.** Prototype (in the patch):
   - `schema.gotmpl:1`: add `.HasDiscriminator` to the condition (1 line). The alias renders `type Pets []Pet` with
     its validators.
   - `schema.gotmpl`: after `type X []Base`, emit `UnmarshalJSON` that calls `Unmarshal<Base>Slice` (12 lines).
     Without it the type compiles but `json.Unmarshal` fails: `cannot unmarshal object into Pets.0 of type models.Pet`.
   - `model.go:2197`: add `&& sg.Schema.Ref.String() == ""` (1 line).

   Verified: model, server and client for the issue spec and for `s2198-full.yml` compile; `json.Unmarshal` into `Pets`
   and into an `Owner` holding `Pets` yields `*models.Dog`; client response uses `consumer.Consume(&o.Payload)`;
   server body binding uses `route.Consumer.Consume(r.Body, &body)`; `go test ./generator/` passes.
   **Risk** (regen-diff over 52 discriminator specs): only the 7 A1 models change in
   `testdata/bugs/1487/fixture-basetypes.yaml` and `fixture-polymorphism.yaml`; compile errors there drop from 57 to 0 for
   those models. What still fails in those fixtures is A2 (tuple) and D7. No other output changed. Not checked:
   server/client regen of the full corpus, nested `[][]Base` (excluded from the `UnmarshalJSON` condition).
5. **Instruction:** "A named array definition whose items are a discriminated base type (`pets: {type: array, items:
   {$ref: pet}}`) does not compile: it renders as an interface. This is quirk A1. Cause: `buildArray` copies
   `IsBaseType` from the element (`generator/model.go:1394`) and `schema.gotmpl` line 1 renders any `IsBaseType` as
   `schemaPolymorphic`. Fix: require `.HasDiscriminator` there, give the slice type an `UnmarshalJSON` that calls
   `Unmarshal<Base>Slice`, and stop adding a getter call (`model.go:2197`) for a `$ref` property. Workaround until then:
   inline the array (`schema: {type: array, items: {$ref: pet}}`) wherever `pets` is used. Done when model, server and
   client compile and an array of subtypes round-trips."
   Workaround verified (`s2198-wa.yml`): server and client build; client uses `models.UnmarshalPetSlice`; `Owner`
   round-trips with `*models.Dog`.
6. **Overlaps:** A1 (same defect). #232 (`myBaseTypeSliceAlias`). The `$ref`-property part is not in A1's write-up.

## #1570 — maps of discriminated types

1. `map[string]Base` compiles but cannot be decoded: no `Unmarshal<Base>Map` factory, and neither a map alias nor an
   object property holding the map decodes its elements polymorphically.
2. **Still reproduces (runtime).** Spec (`s1570.yml`): `pet`/`dog` as above, plus

   ```yaml
     petMap:
       type: object
       additionalProperties: {$ref: "#/definitions/pet"}
     owner:
       type: object
       properties:
         byName:
           type: object
           additionalProperties: {$ref: "#/definitions/pet"}
   ```

   Builds. Test:

   ```
   PetMap: err=json: cannot unmarshal object into Go struct field PetMap.rex of type models.Pet
   Owner:  err=json: cannot unmarshal object into Go struct field .byName.rex of type models.Pet
   ```

   An `Owner` with only the map property gets no `UnmarshalJSON` at all; with an extra array-of-base property it gets
   one that decodes the array via `UnmarshalPetSlice` and the map via plain `map[string]Pet` (fails).
3. **Cause:** `serializers/polymorphic.gotmpl` defines only `Unmarshal<Base>Slice` and `Unmarshal<Base>`. The map alias
   path in `schema.gotmpl` has no serializer. For properties, `buildProperties` sets `HasBaseType` only when the property
   itself `IsBaseType` (`model.go:958`); a map property does not carry it, so no polymorphic `UnmarshalJSON` is emitted,
   and `serializers/sub-type.gotmpl` handles `.IsArray` only (lines 27, 48).
4. **Split:**
   - Map alias: **V0X-FIX**, prototyped in the patch: `UnmarshalJSON` on `type X map[string]Base` (≈25 template lines,
     `schema.gotmpl`). Verified decode to `*models.Dog`, marshal, validate. Regen-diff: 4 more models change
     (`trivial_map_alias`, `trivial_with_validation_map_alias`, `map_of_nodes`, `generic_refs` in
     `testdata/bugs/2161/fixture-2161-panic.json`), all compile; `go test ./generator/` passes.
   - Map property inside an object: **V2**, or a larger v0.x fix (≈3 files: `model.go` to raise `HasBaseType` for map
     properties, `sub-type.gotmpl`/`schemabody.gotmpl` to decode via a new `Unmarshal<Base>Map`, `polymorphic.gotmpl`
     for the factory). Risk: every struct holding `map[string]Base` gains custom JSON methods. Not prototyped.
   - Invariant for v2: every container position of a base type (property, array, map, nested) decodes to the concrete
     subtype and round-trips.
5. **Instruction:** "`map[string]Base` compiles but `json.Unmarshal` fails with `cannot unmarshal object into ... of
   type models.Pet`, both for a map definition (`additionalProperties: {$ref: pet}`) and for a map property. The
   generator only emits `UnmarshalPetSlice`/`UnmarshalPet`. Workaround: decode into `map[string]json.RawMessage` and call
   `models.UnmarshalPet(bytes.NewReader(raw), runtime.JSONConsumer())` per entry. A map definition can get an
   `UnmarshalJSON` locally (template only); a map property needs the struct serializer to learn maps. Done when both
   shapes round-trip with the concrete subtype."
   Workaround verified (test in `gen.uiyi`): `*models.Dog`, `Validate` nil.
6. **Overlaps:** #232 (`myBaseTypeMapAlias`, "Unmarshal{Base}Map ... was missing"). A3 (map of arrays of base, a
   validator defect in the same family). A1 lead says map aliases are "right": true for compiling, not for decoding.

## #1757 — unknown discriminator value in an old client

1. When the server adds a subtype, an old client fails: `unmarshal<Base>` returns `422 invalid petType value: "cat"`,
   and a slice containing one such element fails as a whole.
2. **Still reproduces; this is the designed behaviour.** Verified on `s1570.yml`: `invalid petType value: "cat"` for a
   single value and inside a slice. The comment-thread blocker ("Cannot overwrite protected template schema") is gone:
   `--allow-template-override` is deprecated and ignored, templates are overridable (`cmd/swagger/commands/generate/shared.go:196`).
3. **Cause:** `generator/templates/serializers/polymorphic.gotmpl:44-54`: the `switch` has no `default`, then returns
   the 422 error.
   **Related defect found (new, not in the list):** the fallback the maintainer suggested (decode into the base
   implementation) does not work today. A payload whose discriminator equals the base name (`"petType":"pet"`) decodes
   into the unexported `pet` struct, whose fields are all unexported (`nameField`, `petTypeField`) and which has no
   `UnmarshalJSON`: result `name=""`, marshals as `{}`. Also `PetType()` returns the constant `"pet"`, so the stored
   value would be lost anyway. Cause: `schemapolymorphic.gotmpl:33` (comment says this struct "is not used, issue #232")
   and `polymorphic.gotmpl:47`. Proposed as D33.
4. **V0X-DOC now; V2 for an option.** Workaround (verified, `tpl1757/serializers/polymorphic.gotmpl`, used with
   `-T tpl1757`): replace the final `return nil, errors.New(422, ...)` with `return nil, nil` and skip `nil` in
   `Unmarshal<Base>Slice`:

   ```diff
   +    if obj == nil { // unknown subtype: skip it
   +      continue
   +    }
        result = append(result, obj)
   ...
   -  return nil, errors.New(422, "invalid {{ escapeDoubleQuoted .DiscriminatorField }} value: %q", getType.{{ pascalize .DiscriminatorField }})
   +  return nil, nil // unknown subtype: ignored (template override)
   ```

   Generated models compile; `{"list":[dog, cat]}` decodes to 1 element, no error. Caveat: a single unknown value
   becomes a `nil` interface; a required property then fails validation.
   v2 invariant: with an opt-in "lenient" mode, a payload with an unknown discriminator value decodes without error to a
   value that keeps the base properties and the original discriminator value, and marshals back to the same JSON.
5. **Instruction:** "An unknown discriminator value makes `Unmarshal<Base>` return `422 invalid <field> value`. This is
   intended for a closed set of subtypes. To ignore unknown subtypes today, override
   `serializers/polymorphic.gotmpl` with `--template-dir` (patch above). A built-in lenient mode is a v2 feature: it
   needs a base implementation that decodes and keeps its fields, which the unexported `<base>` struct does not do today
   (D33)."
6. **Overlaps:** #232 (the unused unexported base struct). D33 (new).

## #2220 — base type with additionalProperties

1. A base type with `additionalProperties: true` and a subtype that also allows them: the original report said the
   template output worked "by luck". Today it compiles, but unknown keys are silently dropped on decode and encode.
2. **Partly.** `testdata/bugs/2220/fixture-2220.yaml` builds (model and server). Reduced spec (`s2220.yml`):

   ```yaml
   definitions:
     object:
       type: object
       required: [type]
       discriminator: type
       additionalProperties: true
       properties:
         type: {type: string}
     component:
       allOf:
         - $ref: '#/definitions/object'
         - type: object
           additionalProperties: true
           properties:
             name: {type: string}
   ```

   `Component` declares `ObjectAdditionalProperties` and `AO1AdditionalProperties` (both `json:"-"`). Test:
   `{"type":"component","name":"n","extra":42}` → marshals as `{"name":"n","type":"component"}`, both maps empty.
   Same when only the base has `additionalProperties` (`s2220b.yml`).
   **Variant that does not format** (`s2220-wa.yml`): `additionalProperties: true` as a sibling of `allOf` on the
   subtype:

   ```
   template "model" rendered Go that does not format: cannot parse source: 92:1: expected declaration, found ComponentAdditionalProperties
   ```

3. **Cause:**
   - Dropped keys: `serializers/sub-type.gotmpl` fills additional properties only when the subtype itself
     `.IsAdditionalProperties` (line 119); `allOf` members and the base are ignored. The base interface has no accessor:
     `mapOrSliceGetter` (`schema.gotmpl:152-170`) prints the comment "AdditionalProperties in base type shoud be handled
     just like regular properties" for a base type (typo "shoud" in the output).
   - Unformattable variant (verified): `schema.gotmpl:76-78` renders `{{ template "mapOrSliceGetter" . }}` for every
     subtype at file scope; that template emits an interface method signature (`ComponentAdditionalProperties() map[string]any`).
     Removing it leaves a second mismatch: `schemabody.gotmpl:55-59` names the field `...AdditionalPropertiesField` for a
     subtype, while `sub-type.gotmpl` writes `m.ComponentAdditionalProperties` (4 errors). The `delete(rawProps, ...)`
     loop also ranges only the subtype's own `.Properties`, so base and `allOf` property names would land in the map.
4. **V2** for the data loss; **small V0X-FIX** for the unformattable variant (remove `schema.gotmpl:76-78`, align the
   field name in `schemabody.gotmpl`, delete base and `allOf` property names in `sub-type.gotmpl`; ≈10–20 lines,
   3 templates; risk limited to subtypes with their own `additionalProperties`, which do not build today).
   v2 invariant: a polymorphic value with `additionalProperties` round-trips: unknown keys survive decode and encode,
   declared keys never appear in the map, and the map is reachable through the base interface.
5. **Instruction:** "A base type or subtype with `additionalProperties` compiles, but the polymorphic
   `UnmarshalJSON`/`MarshalJSON` of the subtype never fill or write the map: extra keys are dropped. Putting
   `additionalProperties` next to `allOf` on the subtype does not even format (`schema.gotmpl:76-78` emits an interface
   method at file scope). No workaround keeps the extra keys with a discriminator. The fix must make unknown keys
   round-trip and expose the map on the base interface; that needs the v2 model. The formatting failure alone can be
   fixed in v0.x."
6. **Overlaps:** D28 (same root: the discriminator templates ignore `additionalProperties`); this issue is wider (the
   base's own map is dropped too). Propose recording the unformattable variant as a new D-entry. #232 (base type
   `additionalProperties: true`).

## #2413 — base type composed with allOf

1. A base type declared as `allOf: [{$ref: base}, {...}]` with a `discriminator` embeds a struct in its interface; does
   not compile.
2. **Still reproduces.** Reduced spec (`s2413.yml`):

   ```yaml
   definitions:
     base:
       type: object
       properties:
         id: {type: string}
     parentType:
       discriminator: type
       allOf:
         - $ref: '#/definitions/base'
         - type: object
           required: [type]
           properties:
             parentProp: {type: string}
             type: {type: string}
     childType:
       allOf:
         - $ref: '#/definitions/parentType'
         - type: object
           properties:
             childProp: {type: string}
   ```

   8 errors, among them:

   ```
   parent_type.go:46:79: cannot use type ParentType outside a type constraint: interface contains type constraints
   parent_type.go:96:10: *ChildType does not implement ParentType (missing method ParentProp)
   parent_type.go:102:10: *parentType does not implement ParentType (*parentType.ParentProp is a field, not a method)
   parent_type.go:112:14: m.Base undefined (type *parentType has no field or method Base)
   ```

3. **Cause** (already recorded as A4, not re-investigated): `schemapolymorphic.gotmpl:13-22` emits `{{ .GoType }}` for a
   `$ref` member (struct embedded in an interface); accessors (`schemapolymorphic.gotmpl:34-51`) range over `.Properties`
   only, which is empty for an allOf-composed base.
4. **V0X-DOC + V2.** Workaround (verified, `s2413-wa.yml`): declare the base type with plain `properties`, copying the
   referenced members' properties in (`parentType: {type: object, discriminator: type, required: [type], properties:
   {id, parentProp, type}}`); keep `childType: allOf [parentType, ...]`. Compiles; `UnmarshalParentType` of a child
   payload yields `*models.ChildType` and re-marshals all four fields.
   v2 invariant (from A4): a base type exposes every property it composes, from `$ref` and inline `allOf` members, as
   interface methods; its implementation and every subtype implement them all; no struct is embedded in an interface.
5. **Instruction:** "A discriminated base type that is itself built with `allOf` does not compile (8 errors; quirk A4).
   Workaround: write the base type with plain `properties` (copy the properties of its `allOf` members in) and keep
   `allOf` only on the subtypes. A fix must flatten the composed properties into the base interface and its
   implementation; it is planned for v2."
6. **Overlaps:** A4 (same). Not D27 (the subtype here has no discriminator of its own). #232.

## #232 — redesign polymorphic model rendering

1. A design discussion (2016–2018): base type as interface with getters/setters vs a struct with exported fields;
   Fred's comments list shapes that break when a base type is used in a container: tuple, `additionalItems`, map alias,
   slice alias, object composed of those.
2. **No single defect.** The comment spec (`s232.yml`, needs `--skip-validation` because of `additionalItems`):
   master: 15 errors in `my_base_type_slice_alias.go` (A1), `my_composed_object.go` (`$ref` property to the slice alias),
   `my_extended_tuple_type.go` (A2). With the prototype patch: only the 3 A2 errors remain. The map alias compiles but
   does not decode (#1570).
3. **Cause:** the interface + unexported-fields model itself (`schemapolymorphic.gotmpl`, `IsBaseType`/`HasBaseType`/
   `IsSubType` flags in `model.go`), plus the specific defects above. Also: the unexported base struct is "not used"
   per the template comment (`schemapolymorphic.gotmpl:33`) and decodes to an empty value (D33, see #1757).
4. **V2.** Keep open as the v2 design issue, retitled, or close in favour of a v2 design issue that states the
   invariants. Invariants: (a) every container position of a base type compiles (property, array, map, tuple element,
   `additionalItems`, `additionalProperties`, named aliases of each); (b) each decodes to the concrete subtype and
   round-trips; (c) the base type exposes every composed property; (d) a value whose discriminator is the base name
   decodes with its fields.
5. **Instruction:** "Design issue for v2: how a discriminated base type renders in Go. The concrete v0.x defects it
   mentions are tracked separately: array alias (A1, #2198), map (#1570), tuple element (A2), allOf-composed base (A4,
   #2413), additionalProperties (#2220, D28). A v2 design must satisfy the invariants listed here; the generated text is
   open."
6. **Overlaps:** all of the above.

## What I could not verify

- Server/client regen over the full corpus with the prototype patch (only model regen of the 52 discriminator specs,
  plus server/client builds of the reduced specs).
- `[][]Base` and `map[string][]Base` with the patch (excluded by the patch conditions; A3 untouched).
- #1570 map-property fix: estimated, not prototyped.
- #2220 small fix: only the first step (removing `schema.gotmpl:76-78`) was tried; the remaining 4 errors are
  diagnosed, not fixed.
- #232 and #1757 carry no reproducer in the issue; I built one from the comments.
