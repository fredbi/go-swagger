# Draft comments for the discriminator issues (2026-12-27)

Status (2026-12-27): posted on #232 (closed), #1757 (closed, replaced by #3645), #1570, #2198, #2413 (comments only; they close when #3638 merges). #2220 (closed, replaced by #3640).
(follow-up issues, opened before the comments are posted). #1757 stays open: its comment restates the problem.

Follow-up issues announced below:

| Placeholder | Title (draft) | Track |
|---|---|---|
| #3639 | A payload whose discriminator names the base type or an intermediate type decodes to an empty value | v0.x |
| #3640 | Polymorphic types drop their additionalProperties | v0.x |
| #3641 | A tuple element or additionalItems of a polymorphic type does not build | v0.x |
| #3642 | Models of a polymorphic type with a hoisted inline array sometimes do not build | v0.x |
| #3643 | A discriminator renamed with x-go-name is marshalled under its Go name | v0.x |
| #3644 | Go shape of a polymorphic base type (interface or struct) | v2 |

Not announced: N6 (D41, `null` written for an empty anonymous allOf member) belongs to the allOf issues.

---

## #232 — Redesign polymorphic model rendering

> Close: completed by #3638.

#3638 reworks how the generator places each definition in a polymorphic hierarchy. It keeps the rendering this issue
started from (an interface with accessors, and subtypes that implement it), and makes it work in the positions that
broke:

- a polymorphic type in an array, a map, a map of arrays, an array of maps or an array of arrays, as a property or as
  a named definition (`type Pets []Pet`, `type PetsByName map[string]Pet`): each element decodes to its concrete
  subtype;
- a polymorphic type as `additionalProperties` or `additionalItems` of an object;
- a hierarchy of three levels or more, where an intermediate type repeats the discriminator;
- a base type composed with `allOf`;
- a polymorphic property inherited by a subtype.

An `allOf` that refers to a definition without a discriminator is now a plain composition, not a subtype.

Known gaps, each with its own issue:

- #3639 a payload whose discriminator names the base type decodes to an empty value;
- #3640 `additionalProperties` on a polymorphic type are dropped;
- #3641 a tuple element of a polymorphic type does not build;
- #3642 a polymorphic type with an inline array property sometimes does not build;
- #3643 a discriminator renamed with `x-go-name` does not round-trip.

The design question in the first post (interface with accessors, or a struct embedded in subtypes) remains open for
v2: see #3644.

---

## #1570 — Unmarshalling maps of discriminated types

> Close: fixed by #3638.

Fixed by #3638, released in vNEXT. A map of a discriminated type now decodes each value to its concrete subtype:

- a map definition (`additionalProperties: {$ref: '#/definitions/Pet'}`) gets an `UnmarshalJSON`;
- an object with a map property decodes it in its own `UnmarshalJSON`, also through a `$ref` to a named map;
- nested containers work too: map of arrays, array of maps, `additionalProperties` of an object that also has
  properties.

---

## #1757 — Client cannot work for polymorphic model when server side is upgraded

> Keep open. Retitle: "Generated client fails when the server adds a subtype". Remove `v2`; label `bug`.

Restating the problem, with what the generated code does today (master, and #3638).

**What should happen.** For a discriminated type, adding a subtype to the API is a compatible change. A client
generated before the change must keep working against the new server. Removing or renaming a subtype is a breaking
change: the client may fail, but with an error, never a panic.

**What happens.** A client that receives a subtype it does not know fails the whole call:

| Response | Client result |
|---|---|
| `{"petType":"Cat",...}` as the body | error `invalid petType value: "Cat"` |
| an array holding one `Cat` among known subtypes | the same error; the whole array is lost |
| an object whose property holds a `Cat` | `consume "application/json" response (status 200): invalid petType value: "Cat"` |

The error carries code 422, although the server answered 200. Nothing panics. When the client sends a subtype the
server has removed, the server answers 422 and the client returns a `runtime.APIError`: that part already works.

**What we expect.**

1. An unknown subtype in a response decodes without error, as a single value, in an array or a map, or in a property.
2. The decoded value implements the base interface: its base properties are readable, and it keeps its discriminator
   value.
3. It marshals back to the same JSON, properties unknown to the client included.
4. A generated server still rejects a request body that holds an unknown subtype, with 422.

Points 1 and 4 fit together: the generated server validates every request body after decoding it, and the generated
client does not validate responses. So the unknown value can decode everywhere, and fail validation.

**Limits.** A client cannot tell a renamed subtype from an added one in a response: both decode as unknown values.
The break shows when the client sends the old name and the server rejects it. If the discriminator property declares
an `enum` of the subtype names, adding a subtype changes that enum; the unknown value fails validation, but a client
does not validate responses.

The template override suggested earlier in this thread is not a fix: it turns an unknown subtype into a `nil`
interface, which panics on the first method call.

**Proposed fix.** The generator adds one exported type per base type, e.g. `UnknownPet`, that implements `Pet`.
`UnmarshalPet` returns it for any discriminator value it does not know. It holds the base properties, the
discriminator value as received, and the raw JSON, so that it marshals back unchanged. Its `Validate` fails with 422
`invalid petType value`. This is the default behaviour, with no option. The release is not decided yet.

---

## #2198 — Generating a model of an array of items with discriminator fails

> Close: fixed by #3638.

Fixed by #3638, released in vNEXT. A named array of a discriminated type now renders as `type TestItems []TestItem` with
an `UnmarshalJSON` that decodes each element to its subtype. A property that refers to it
(`{$ref: '#/definitions/test_items'}`) is a plain field of that type. The spec in this issue builds as model, server
and client.

Your spec renames the discriminator with `x-go-name: TestType`. Subtypes then marshal it as `"TestType"` instead of
`"type"`, so a value does not survive a round trip. This happens on earlier releases too, and is tracked in #3643.

---

## #2220 — Valid but unwanted model generated for base type with additionalProperties

> Close: replaced by #3640.

The models in this issue build, but they are still wrong: the polymorphic `UnmarshalJSON` and `MarshalJSON` never fill
or write the `additionalProperties` map, of the base type or of the subtype, so extra keys are dropped. With
`additionalProperties` next to `allOf` on the subtype, the generated code does not even format.

#3640 restates the problem with a reduced spec and the expected behaviour. Closing this one in favour of it.

---

## #2413 — Discriminator and allOf generates invalid Go

> Close: fixed by #3638.

Fixed by #3638, released in vNEXT. A base type composed with `allOf` now exposes the properties of all its members in
its interface: `ParentType` has `ID()`, `ParentProp()` and `Type()`, and embeds no struct. `UnmarshalParentType` of a
`childType` payload returns a `*ChildType` with all four fields. This also holds when the discriminator property is
declared `required` in the `allOf` member, and with `--with-flatten=full`.
