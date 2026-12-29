> [!NOTE]
> Last revision: 2026-12-29 — plan opened, target v0.40.0 (Fred). Nothing implemented. Probes ran on `06ad896d5`.

# XML support in generated code (#183, #2256)

## Summary

Make generated models read and write XML as the spec's `xml` objects describe it. The runtime already has `XMLConsumer` and
`XMLProducer`, and go-swagger already wires them. The gaps are in the generated types, plus one hook in the runtime codec.

Fred's decisions (2026-12-29):

* target v0.40.0, not v2;
* the stdlib `encoding/xml` is enough: this is a compatibility feature, speed is not a goal;
* the XML shape goes on the generated types, not in options of the consumer and producer.

## Context

### Why not codec options

The generated API holds one `XMLProducer`, and `ProducersFor` gives it to every operation. The responder only calls
`producer.Produce(rw, payload)`. A root name differs per type, so the shared producer has to learn it from the payload.

### What happens today

Models generated with `--struct-tags xml`, then marshaled and unmarshaled with `encoding/xml`:

| Shape | Result |
|---|---|
| struct, attribute, `strfmt` date, plain `allOf` | works; the root is the Go type name (`<Pet>`) |
| `xml.name` / `xml.namespace` on a definition | ignored (#354) |
| `wrapped`, `namespace`, `prefix`, `xml.name` on items | ignored (#355) |
| named or inline top-level array | written with no root element; read back with elements missing, no error |
| struct with `additionalProperties` | error, even when the map is nil: `unsupported type: map[string]string` |
| map definition, or `any` holding a map | error |
| ❌ subtype of a base type | inherited properties and the discriminator are dropped, no error |
| ❌ property of a base type | dropped, no error |
| tuple | elements named after the Go fields: `<P0>`, `<P1>` |

Two more facts:

* `WithXML` comes only from `--default-produces` / `--default-consumes` (`cmd/swagger/commands/generate/shared.go`), although the
  comment in `buildXMLNameWithTags` says it follows `consumes` / `produces` in the spec.
* An unset `strfmt.Date` is written as `0001-01-01`. JSON does the same: not an XML problem.

### Names of arrays (Swagger 2.0, XML Object)

With `N` = property name, `A` = `xml.name` of the array, `I` = `xml.name` of its items:

| `wrapped` | Element | Wrapper | Tag |
|---|---|---|---|
| no | `I`, or `N` | none: `A` has no effect | `xml:"I"` |
| yes | `I`, or `A`, or `N` | `A`, or `N` | `xml:"A>I"` |

Today the generator uses `A` for an unwrapped array. The spec example with both names writes `<animal>`, not `<aliens>`: this is a
bug. The spec has no example with `A` alone and `wrapped: false`; "no effect" is our reading.

### Rejected: a tagged `XMLName` field

#354 asks for ``XMLName xml.Name `xml:"ns pet"` ``. Tested, and it does not work in general:

* a property `favorite: {$ref: Pet}` fails: `name "favorite" in tag … conflicts with name "pet" in *Pet.XMLName`;
* an `allOf` type that embeds `Pet` takes `<pet>` as its own root, unless it has its own `XMLName`;
* it adds a field to every struct.

### Proposed: a root name method

The generated type returns its root name, and the runtime codec uses it only for the root element. Method and interface names are
not settled.

* `XMLProducer` calls `EncodeElement(payload, root)`; `XMLConsumer` checks the root name, then decodes.
* For a named array, a second method returns the item name. The codec writes the wrapper and the items.
* A property that refers to the type keeps its own tag: no conflict, and no wrapper forced on an unwrapped array.
* A type without the method behaves as today.

A prototype outside the repo round-trips `Pets`, and a struct with a renamed `$ref`, a flat array and a wrapped array. It writes a
namespaced `Pet`, reads it with a prefix, and rejects a wrong root.

`MarshalXML` on a named array was the other candidate. It also runs when the array is a property, so it wraps arrays that the spec
says are not wrapped.

## Trajectory

1. 📝 Round-trip tests that record today's behavior [🏁]
2. 📝 Runtime: root name hook in `XMLConsumer` / `XMLProducer` (go-openapi/runtime, released first)
3. 📝 Generator: tags
4. 📝 Generator: root names and top-level arrays
5. 🔍 Shapes `encoding/xml` cannot handle: `additionalProperties`, polymorphic types, tuples
6. 📝 Docs, playground, close the issues [📚]

> Steps 1 to 4 and 6 are the target for v0.40.0. Step 5 needs decisions, and may move to a later release.

## Actions

### 1. Tests

1. 📝 Fixture with every shape of the table above, and every array example of the Swagger 2.0 XML Object section
2. 📝 A Go test in the generated package that round-trips values and compares the XML with the expected text. Precedent:
   `fixture-2129.yaml` (deep copy). A round trip alone misses the polymorphic loss: both sides drop the same fields
3. 📝 Request and response through a generated server and client, as #2256 asks

### 2. Runtime

1. 📝 Interfaces for the root name and the item name; `XMLProducer` and `XMLConsumer` use them
2. 📝 Return an error for a top-level slice with no root name (Q3)
3. 📝 Release the runtime, then bump it in go-swagger

### 3. Tags

> `buildXMLNameWithTags` (`generator/model.go`) and `GenSchema.PrintTags` (`generator/structs.go`).

1. 📝 Array names per the table above, wrapped arrays with `A>I`. The Go type does not change, contrary to what the triage said
2. 📝 `namespace` on a property: `xml:"ns name"`
3. 📝 `encoding/xml` does not write a chosen `prefix`: it declares the namespace on the element. Same meaning, document it
4. 🔍 Two properties can now get conflicting tags (`tags>tag` and `tags`): `encoding/xml` returns an error at run time. Detect it at
   generation time and warn
5. 🔍 `model_allof.go` copies the `xml` object of a member to the composed schema: check it against the root names

### 4. Root names and top-level arrays

1. 📝 Methods on structs and named arrays, for definitions (Q1)
2. 📝 Reserve the method names in `typeMethods` (`generator/reserved_names.go`), only when they are generated
3. 📝 `allOf`: an embedded type promotes its method. The composed type needs its own, or it takes the root name of its member
4. 📝 Inline arrays in responses and body parameters (Q2)

### 5. Other shapes

1. 🔍 `additionalProperties`: `MarshalXML` / `UnmarshalXML` writing one element per key. Swagger 2.0 defines no mapping for maps
2. 🔍 Polymorphic types: need `MarshalXML` / `UnmarshalXML` that mirror the JSON ones. At least, stop dropping data silently
3. 🔍 Tuples: no mapping in Swagger 2.0. Probably document as unsupported
4. ⛔ `any` holding a map: no schema to follow. The error stays

### 6. Docs and issues

1. 📝 `docs/doc-site/use-cases/codegen/models/tags.md`, section "XML tags": `wrapped`, `namespace` and names are no longer ignored
2. 📝 Migration guide v0.40: changed tags, checked root names
3. 📝 Playground: a preset, and the flag if there is one
4. 📝 Close #2256; close #183 or list what remains (step 5)

## Open questions

* **Q1 — When to generate XML code?** Options: (a) for a definition with an `xml` object; (b) also when the spec's `consumes` or
  `produces` lists XML; (c) with a flag. Proposal: (a) and (b), no flag, because the spec asks for it. (b) adds `xml` tags to models
  that have none today.
* **Q2 — Inline arrays.** `Payload []*Pet` has no type to carry a method. Options: (a) an error at run time, and advise a named
  definition; (b) a generated named type, which changes the type of `Payload`; (c) the runtime writes a default root. Proposal: (a).
* **Q3 — Top-level slice without a root name, in the runtime.** Today: no root on write, missing data on read. Proposal: an error,
  since no reader can parse the output as one document. It changes the behavior of a v0.x release.
* **Q4 — Wrong root element on read.** Accepted today. Proposal: an error when the type has a root name. Risk: clients that send
  `<Pet>` because that is what go-swagger wrote until now.
* **Q5 — Namespace of a nested type.** `Pet` in namespace `P`, used as a property of a type with no namespace: does the property
  element take `P`? Swagger 2.0 does not say.

## Achievements

None yet.
