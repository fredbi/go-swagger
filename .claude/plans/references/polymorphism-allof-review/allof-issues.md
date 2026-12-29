# allOf issues (v2 + allOf): triage against master 8790e6a2e

Binary: `review/swagger-master`. Helper: `gen.sh SPEC KIND [flags]` writes a fresh `mktemp -d` module
(`module example.com/x`, `go 1.24`), runs `generate KIND -q`, then `GOWORK=off GOFLAGS=-mod=mod go build ./...`.
Every generated module below compiled. Runtime checks are small `_test.go` files dropped in `models/`.
Specs are in this directory (`s<issue>*.yml`); run dirs are `run-*`.

| Issue | Title | Status on master | Proposal |
|---|---|---|---|
| #1276 | Embedded struct tags not honored on allOf | still reproduces | V2 (+ spin-off V0X-FIX: `yaml:",inline"`) |
| #1880 | Main properties added as additional properties | still reproduces (duplicate keys) | V0X-FIX (medium) |
| #1904 | allOf properties cannot be required | still reproduces | V2 (+ V0X diagnostic) |
| #2194 | `required` ignored when struct uses allOf | still reproduces | V0X-FIX (small) for the inline case; $ref case is #1904 |
| #2269 | additionalProperties: false in an allOf member | still reproduces | V0X-FIX (medium) for `--strict-additional-properties` |
| #2276 | How to flatten allOf? | unchanged: no allOf merge | CLOSE (question answered; duplicate of go-openapi/analysis#94) |

## A shared building block

Three of the fixes below need the same thing: **the set of JSON property names declared by a composition**, the union
over all members, following `$ref` and nested `allOf`. With that set on the `GenSchema` of an allOf type:

* #1880: drop sibling names from a member's additional-properties map on `UnmarshalJSON`;
* the inline-member `// TODO: AdditionalProperties` in `serializers/all-of.gotmpl:79-81` can be filled (see #1880);
* #2269: run the unknown-field check once, on the composite, against that set;
* #1904/#2194: report `required` names that no member declares, or that a `$ref`'d member declares.

If the maintainer does one v0.x allOf item, it should be this set plus the #2269 and #1880 template changes. The
rest is v2.

---

## #1276 Embedded struct tags not honored on allOf

1. **Problem.** `x-go-custom-tag` on a definition used as an allOf `$ref` member is not written on the embedded field.
   The reporter wants `BaseModel \`json:"-"\``.

2. **Status: still reproduces.**

   ```yaml
   definitions:
     BaseModel:
       type: object
       properties:
         ID: {type: string}
       x-go-custom-tag: 'json:"-"'
     Address:
       allOf:
         - $ref: "#/definitions/BaseModel"
         - type: object
           properties:
             street: {type: string}
   ```

   `gen.sh s1276.yml model` gives `type Address struct { BaseModel; Street string ... }`: no tag on `BaseModel`.

   Side finding (verified, not reported anywhere I found): with `--struct-tags yaml --struct-tags json`, the embedded
   field gets no `yaml:",inline"`, so `yaml.v3` nests it:

   ```
   basemodel:
       ID: x
   street: s
   ```

   The JSON side is fine because `Address` has its own `MarshalJSON`.

3. **Cause (verified).** The embedded member is rendered as a bare `{{ .GoType }}` in
   `generator/templates/schemabody.gotmpl:43-44` ("named type composition"), no tag. `x-go-custom-tag` is only read
   for properties, in `buildProperties` (`generator/model.go:970-979`).
   Note: even if the tag were written, a `json` key in it would do nothing: `Address.MarshalJSON` and `UnmarshalJSON`
   (`serializers/all-of.gotmpl:44-50` and the matching marshal branch) call `jsonutils.WriteJSON(m.BaseModel)` and
   `ReadJSON(raw, &ao0)` directly. Only non-JSON encoders (yaml, bson, gorm, ...) read the embedded field's tag.

4. **Proposal: V2**, with a spin-off **V0X-FIX**.
   * The requested feature reuses `x-go-custom-tag` of the definition, which today means "tag every property that
     `$ref`s me" (documented in `tags.md`, e.g. `db:"owner_id"`). That value is wrong for an embedded field, so a fix
     needs a separate way to say "tag on the embedded member": a design question, not a bounded fix.
     v2 invariant: *a user can set the struct tags of each composed member, and non-JSON encoders see the composed
     object flat (same keys as JSON).*
   * Spin-off V0X-FIX (small, low risk): when `StructTags` contains `yaml`, render `yaml:",inline"` on an embedded
     allOf member (`schemabody.gotmpl:44`). Only output with `--struct-tags yaml` and an allOf `$ref` member changes.
     Unverified: whether `bson` (mongo-driver) needs the same `,inline`.

5. **Draft instruction.**
   > `x-go-custom-tag` is read for properties only. An allOf member is rendered as a bare embedded field
   > (`schemabody.gotmpl`, "named type composition"), so its tags cannot be set. A `json` key there would have no
   > effect: the composite has its own `MarshalJSON`, which encodes each member separately. Workaround: none for the
   > embedded field; set tags on the member's own properties. A fix needs a new way to tag a member (the definition's
   > `x-go-custom-tag` already means "tag each property that refers to this definition"), so it waits for v2. The
   > missing `yaml:",inline"` with `--struct-tags yaml` is tracked separately.

6. **Overlaps.** None of the other five. Opens a new issue: `yaml:",inline"` on embedded allOf members.

---

## #1880 Main properties added as additional properties

1. **Problem.** allOf of `mainBody` (properties + `additionalProperties: true`) and `mainReadonly`. On decode,
   `mainBody`'s map captures `mainReadonly`'s properties; on encode they are written twice.

2. **Status: still reproduces.**

   ```yaml
   definitions:
     mainBody:
       type: object
       required: [name]
       properties:
         name: {type: string}
       additionalProperties: true
     mainReadonly:
       type: object
       properties:
         createdTime: {type: string}
     wholeBody:
       allOf:
         - $ref: '#/definitions/mainBody'
         - $ref: '#/definitions/mainReadonly'
   ```

   Round trip of `{"name":"n","createdTime":"c","extra":1}`:

   ```
   AP=map[createdTime:c extra:1] created=c
   out={"name":"n","createdTime":"c","extra":1,"createdTime":"c"}
   ```

   Related, same file (verified): when the additionalProperties member is **inline**
   (`s1880b.yml`: `- type: object, properties: {name}, additionalProperties: true`), the struct gets
   `AO1AdditionalProperties map[string]any` but it is never filled: `extra` is silently dropped
   (`out={"createdTime":"c","name":"n"}`).

3. **Cause (verified).** `serializers/all-of.gotmpl:44-49`: each named member is decoded with
   `jsonutils.ReadJSON(raw, &aoN)` on the whole `raw`, so `MainBody.UnmarshalJSON` keeps every key it does not declare.
   `MarshalJSON` concatenates the members with `ConcatJSON`, which does not dedupe. Inline member maps: the
   `// TODO: AdditionalProperties` at `all-of.gotmpl:79-81`; lines 34-36 copy only `.Properties`.

   JSON Schema note: decoding `mainBody` alone and putting `createdTime` in its map is right (for `mainBody`, it is an
   additional property). What is wrong is the composite holding the same key twice and writing it twice, which is
   documented in `mapping.md:58-60` ("An `additionalProperties` member written by hand does the same").

4. **Proposal: V0X-FIX, medium.** With the property-name union (above), in the composite's `UnmarshalJSON` delete from
   each member's map the names declared by the other members; fill an inline member's map with the keys outside the
   union. Changes only allOf types with a member that has an additional-properties map. Every other allOf model is
   unchanged. Update `mapping.md:58-60` after. If the maintainer prefers no allOf change in v0.x: V0X-DOC, already
   documented, then V2 with invariant *each JSON key of a composed object is held by exactly one member, and is
   written once*.

5. **Draft instruction.**
   > Reproducer: allOf of a `$ref` to an object with `additionalProperties: true` and a `$ref` to another object.
   > `json.Marshal` after `json.Unmarshal` writes the second member's keys twice, because the composite's
   > `UnmarshalJSON` (`serializers/all-of.gotmpl`) hands the whole object to each member and the first member's map
   > keeps the second member's keys. When the map belongs to an inline member, the map is never filled
   > (`// TODO: AdditionalProperties`) and unknown keys are lost. A fix computes the property names declared by all
   > members, removes them from each member's map after decoding, and fills an inline member's map with the remaining
   > keys. Workaround: put `additionalProperties` on the last member only and expect duplicate keys, or declare the
   > composite flat, without allOf.

6. **Overlaps.** #2269 (same "decode each member on the whole object" mechanism); #1904/#2194 (the `any` member
   created for a `required`-only member duplicates keys the same way).

---

## #1904 allOf properties cannot be required

1. **Problem.** A member `{type: object, required: [opt]}` that names a property declared in a `$ref`'d member is
   ignored: `opt` stays optional.

2. **Status: still reproduces.**

   ```yaml
   definitions:
     base:
       type: object
       required: [req]
       properties:
         opt: {type: string}
         req: {type: string}
     composite:
       allOf:
         - $ref: "#/definitions/base"
         - type: object
           required: [opt]
   ```

   Generated: `type Composite struct { Base; CompositeAllOf1 }` and `type CompositeAllOf1 any`. Test:

   ```
   validate missing opt: <nil>
   unmarshal err=<nil> AllOf1=map[string]interface {}{"opt":"o", "req":"r"}
   out={"opt":"o","req":"r","opt":"o","req":"r"}
   ```

   So `required` is not checked, and the `any` member duplicates every key on `MarshalJSON` (documented limit,
   `mapping.md:58`). No diagnostic is emitted. `generate server` with the reporter's full spec compiles.

3. **Cause (verified).** `buildAllOf` (`generator/model.go:1015-1027`): an inline member that resolves to `any`
   (no properties) becomes a new type `<Name>AllOf<i>` via `makeNewStruct`. Its `required` list has no properties to
   apply to. `liftSpecialAllOf` (`model.go:1735-1780`) does not help: it counts `type: object` as a schema (line 1761),
   sees two, and does nothing; and when it lifts, it keeps one member and drops the others.
   Why a bounded fix fails (reasoned, not tested): `Base.Opt` is a `string`, not `*string`, because `base` does not
   require it. A check on `Composite` cannot tell an absent `opt` from `""`. Making it a pointer means a new type, not
   `Base`, which breaks every user of `Base` embedding (the approach piepmatz suggested).

4. **Proposal: V2**, plus a small **V0X-FIX**: emit a warning diagnostic when an allOf member has `required` and no
   properties, naming the properties that will not be checked. v2 invariant: *a property named in `required` by any
   allOf member is enforced on the composed object, whichever member declares it, and a missing property is told
   apart from its zero value.*

5. **Draft instruction.**
   > `required` in an allOf member is not enforced when the property is declared in a `$ref`'d member. Reproducer:
   > `composite: allOf: [$ref: base, {type: object, required: [opt]}]` where `base` declares `opt` as optional.
   > `Composite.Validate` accepts `{}` for `opt`, and the second member becomes `CompositeAllOf1 any`, which writes
   > every key a second time on `MarshalJSON`. The generator cannot fix this in v0.x: `Base.Opt` is a `string`, so
   > `Composite` cannot tell a missing value from `""`. Workaround: declare the property in the member that requires
   > it, e.g. `core` with `req`, then `base: allOf: [core, {properties: {opt}}]` and
   > `composite: allOf: [core, {required: [opt], properties: {opt}}]`. v2 must enforce `required` from any member.

   Workaround verified (`s1904r.yml`): `opt in body is required` for `{"req":"r"}`; `{"req":"r","opt":"o"}` validates
   and round-trips as `{"req":"r","opt":"o"}`. Restating `opt` in the composite's member instead is rejected by
   `swagger validate` (`definition "composite" contains duplicate properties`); with `--skip-validation` it checks
   `required` but writes `opt` twice.

6. **Overlaps.** #2194 (same symptom; the inline case is fixable, see there). #1880 (duplicate keys from the `any`
   member).

---

## #2194 `required` is ignored when struct uses allOf

1. **Problem.** allOf of an inline member declaring `employee_code`, a `$ref`, and a member `{required:
   [employee_code]}`. The property stays optional.

2. **Status: still reproduces.**

   ```yaml
   definitions:
     Base:
       type: object
       properties:
         name: {type: string}
     EmployeeData:
       allOf:
         - properties:
             employee_code:
               type: string
               pattern: "^[a-z0-9_]+$"
         - $ref: '#/definitions/Base'
         - required:
           - employee_code
   ```

   Generated: `EmployeeCode string`, `Base`, `EmployeeDataAllOf2` (`any`). `{"name":"r"}` validates, and marshals as
   `{"name":"r","name":"r"}`.

3. **Cause (verified).** Same as #1904: the `required`-only member becomes `EmployeeDataAllOf2 any`
   (`model.go:1015-1027`). Unlike #1904, the required property is declared in an **inline** sibling member, so the
   generator could move `required` there before building types: the inline member's struct field is built from the
   same spec and becomes `*string` with a `validate.Required` check.

4. **Proposal: V0X-FIX, small.** A spec rewrite step before `buildAllOf` (next to `liftSpecialAllOf`): when a member
   has only `required` (optionally `type: object`), append each name to the inline sibling member that declares it,
   then drop the member. Names declared nowhere inline: keep today's behaviour and emit the #1904 warning. Output
   changes only for specs with such a member: the `<Name>AllOf<i> any` type and field go away (an API change, but that
   type only ever held a copy of the whole object) and the field becomes a pointer. If the maintainer prefers, V0X-DOC:
   the workaround below is exact.
   Alternative: close as a duplicate of #1904 (piepmatz's comment), moving this bounded part into #1904.

5. **Draft instruction.**
   > An allOf member that holds only `required` is ignored: it becomes `<Name>AllOf<i> any`, and the property stays
   > optional. Workaround: put `required` in the member that declares the property:
   > `- type: object, required: [employee_code], properties: {employee_code: ...}`. A v0.x fix can do that move
   > itself: before `buildAllOf`, merge a `required`-only member into the inline sibling that declares each name, and
   > warn for names declared only in a `$ref`'d member (that case is #1904, which waits for v2).

   Workaround verified (`s2194w.yml`): `{"name":"r"}` gives `employee_code in body is required`.

6. **Overlaps.** #1904 (same symptom, $ref'd case). #1880 (duplicate keys from the `any` member).

---

## #2269 additionalProperties: false in an allOf member (with `--strict-additional-properties`)

1. **Problem.** With `--strict-additional-properties`, decoding a valid composite fails with
   `json: unknown field "value"`: the base member rejects the derived member's properties.

2. **Status: still reproduces, and wider than reported.**

   Reduced spec (`s2269.yml`):

   ```yaml
   definitions:
     BaseProperty:
       type: object
       properties:
         name: {type: string}
       additionalProperties: false
     DerivedProperty:
       type: object
       allOf:
       - $ref: '#/definitions/BaseProperty'
       - type: object
         properties:
           value: {type: string}
         additionalProperties: false
       additionalProperties: false
   ```

   | flag | `{"name":"n","value":"v"}` | `{"name":"n","value":"v","bogus":1}` |
   |---|---|---|
   | none | ok | ok (bogus dropped) |
   | `--strict-additional-properties` | `json: unknown field "value"` | same |

   Same spec with **every** `additionalProperties: false` removed (`s2269b.yml`), with the flag: identical failure.
   The flag treats a missing `additionalProperties` as `false` (`extensible.md:135-137`), so under the flag no allOf
   with a `$ref`'d object member can decode a valid object. And the composite itself never gets a strict check: with
   lenient members, `bogus` would pass. The reporter's full spec builds with `generate server --strict-...`.

3. **Cause (verified).** `serializers/schema.gotmpl:10-13`: an allOf type takes the `allOf` serializer, never
   `noAdditionalProperties`. `serializers/all-of.gotmpl:45-46` then calls `jsonutils.ReadJSON(raw, &aoN)` on the whole
   object, which runs the member's strict `UnmarshalJSON` (`additionalproperties.gotmpl:77-97`,
   `dec.DisallowUnknownFields()`), and that rejects the siblings' keys.

   **JSON Schema note: on the reporter's spec, go-swagger is right.** `additionalProperties: false` only looks at the
   `properties` next to it. Checked with `validate.AgainstSchema` on the expanded spec (`run-NX56/jscheck`):
   `DerivedProperty` accepts `{}` and rejects `{"name":"n"}`, `{"value":"v"}` and `{"name":"n","value":"v"}`. The spec
   as written accepts only the empty object. What go-swagger gets wrong is the flag case: there, no user wrote
   `false`, the generator invented it per member.

4. **Proposal: V0X-FIX, medium, flag only.** Under `StrictAdditionalProperties`, the composite's `UnmarshalJSON`
   decodes `raw` into `map[string]json.RawMessage`, rejects keys outside the union of member property names (the
   strict check the composite lacks today), and hands each named member only the keys it declares. Output changes only
   with the flag and an allOf. For an explicit `additionalProperties: false` on a member, choose: keep JSON Schema
   (then warn that the composition accepts only that member's keys), or apply the same union rule (what users expect,
   not what JSON Schema says). v2 invariant: *with strict decoding, a composed object rejects keys outside the union of
   its members' properties, and accepts every key inside it; an explicit `additionalProperties: false` in a member
   follows one documented rule.*

5. **Draft instruction.**
   > With `--strict-additional-properties`, an allOf with a `$ref` to an object cannot decode a valid object: the
   > composite's `UnmarshalJSON` passes the whole object to each member, and each member's strict `UnmarshalJSON`
   > rejects the other members' keys (`json: unknown field "value"`). The flag makes every object strict, so this
   > happens without any `additionalProperties: false` in the spec. A fix makes the composite do the check once,
   > against the property names of all members, and pass each member only its own keys. Workaround: do not use the
   > flag with allOf, or declare the composite without allOf. Note: an explicit `additionalProperties: false` on an
   > allOf member rejects the other members' properties in JSON Schema too; such a spec accepts only `{}`.

6. **Overlaps.** #1880 (same whole-object-per-member decoding). #2189 (closed: `UnmarshalJSON` redeclared with
   defaults and the flag; the guard at `schema.gotmpl:32` comes from it).

---

## #2276 How to flatten allOf?

1. **Problem.** User wants `swagger flatten` to merge `allOf` members into one schema.

2. **Status: unchanged.** `s2276.yml` (body parameter `{type: object, allOf: [{type: object, properties: {petName}}]}`):
   `--with-flatten=minimal` and `expand` leave the allOf as is; `full` moves it to `postPetsParamsBody` with
   `allOf: [$ref: postPetsParamsBodyAllOf0]`. No option merges allOf.

3. **Cause.** Not a defect: flatten handles `$ref` and inline schemas, not allOf merging. Same request upstream:
   go-openapi/analysis#94 (open since 2017).

4. **Proposal: CLOSE**, pointing to go-openapi/analysis#94 and the v2 analyzer. A merge is not lossless in general:
   conflicting `type`, `additionalProperties: false` in a member (see #2269), `discriminator`, or a nested allOf of
   `$ref`s used for embedding. Any merge option must say which cases it refuses.

5. **Draft instruction.**
   > `swagger flatten` does not merge `allOf` members, and `--with-flatten=full` does the opposite: it gives each inline
   > member its own definition. The request is tracked in go-openapi/analysis#94. A merge would be an analyzer option,
   > for the v2 analyzer in go-openapi/core; it must refuse cases that cannot merge without changing meaning (conflicting
   > `type`, `additionalProperties: false` in a member, `discriminator`).

6. **Overlaps.** None in this set. The maintainer's earlier comment in #2194 mentioned rewriting allOf during flatten.

---

## Cross-reference: #2413 (triaged elsewhere)

Discriminator + allOf invalid Go. Touches `liftSpecialAllOf` (`model.go:1752-1755`, the `IsBaseType` early return)
and the subtype serializer, not the paths above.

## What I did not verify

* Whether mongo-driver `bson` also needs `,inline` on embedded fields (#1276 spin-off).
* The fixes themselves: sizes and "which outputs change" are from reading the templates, not from a regen diff.
* That making `Base.Opt` a pointer for #1904 breaks users: reasoned from the Go types, not tried.
