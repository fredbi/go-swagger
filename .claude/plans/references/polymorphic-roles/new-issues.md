# Draft follow-up issues (2026-12-27)

Status: opened 2026-12-27 as #3639 (N1), #3640 (N2), #3641 (N3), #3642 (N4), #3643 (N5), #3644 (V2).
The comments in issue-comments.md now use these numbers. The PR is #3638.

Every result below was observed today with the lab tip (a130b314a); "master too" means also with master 8790e6a2e.
Reduced specs are in [new-issues/](new-issues/). Labels are suggestions; all exist in the repo.

| Draft | Labels | Track |
|---|---|---|
| N1 | bug, model, discriminator | v0.x |
| N2 | bug, model, discriminator, additionalProperties | v0.x |
| N3 | bug, model, discriminator, tuple, additionalItems | v0.x |
| N4 | bug, model, discriminator | v0.x |
| N5 | bug, model, discriminator | v0.x |
| V2 | enhancement, model, discriminator, v2 | v2 |

---

## N1 — A payload whose discriminator names the base type or an intermediate type decodes to an empty value

### Problem statement

A discriminator value may name the base type itself, or an intermediate type of the hierarchy. The generated
`Unmarshal<Base>` accepts such a payload without error, but returns an empty value: every field is lost, and the value
marshals as `{}`.

The value is decoded into the unexported struct that implements the interface (`animal`, `mammal`). That struct has
no `UnmarshalJSON` or `MarshalJSON`, and its fields are unexported, so `json.Unmarshal` fills nothing.

### Swagger specification

```yaml
swagger: "2.0"
info: {title: n1, version: "1"}
paths: {}
definitions:
  Animal:
    type: object
    discriminator: kind
    required: [kind]
    properties:
      kind: {type: string}
      name: {type: string}
  Mammal:
    discriminator: kind
    allOf:
      - $ref: '#/definitions/Animal'
      - type: object
        properties:
          legs: {type: integer}
  Dog:
    allOf:
      - $ref: '#/definitions/Mammal'
      - type: object
        properties:
          bark: {type: string}
```

### Steps to reproduce

`swagger generate model -f n1.yml`, then decode with `models.UnmarshalAnimal` and marshal the result back:

| Payload | Result type | `Name()` | Marshalled |
|---|---|---|---|
| `{"kind":"Animal","name":"Tom"}` | `*models.animal` | `""` | `{}` |
| `{"kind":"Mammal","name":"Tom","legs":4}` | `*models.mammal` | `""` | `{}` |
| `{"kind":"Dog","name":"Rex","legs":4,"bark":"woof"}` | `*models.Dog` | `"Rex"` | all four fields |

### Expected

A payload whose discriminator names the base type or an intermediate type decodes with all its fields, and marshals
back to the same JSON, discriminator included.

---

## N2 — Polymorphic types drop their additionalProperties

Replaces #2220.

### Problem statement

When a type of a polymorphic hierarchy allows `additionalProperties`, the generated `UnmarshalJSON` and `MarshalJSON`
of the subtype never fill or write the map. Extra keys are dropped silently. This happens whether the base type or the
subtype declares `additionalProperties`.

When the subtype declares `additionalProperties` next to its `allOf`, the generated code does not even format.

### Swagger specification

Base type with `additionalProperties`:

```yaml
swagger: "2.0"
info: {title: n2, version: "1"}
paths: {}
definitions:
  Object:
    type: object
    discriminator: type
    required: [type]
    additionalProperties: true
    properties:
      type: {type: string}
  Component:
    allOf:
      - $ref: '#/definitions/Object'
      - type: object
        properties:
          name: {type: string}
```

Variant B: `additionalProperties: true` on the inline `allOf` member of `Component` instead of on `Object`.

Variant C: `additionalProperties: true` on `Component`, next to `allOf`.

### Steps to reproduce

`swagger generate model -f n2.yml`, then decode `{"type":"Component","name":"n","extra":42}` with
`models.UnmarshalObject` and marshal it back:

- base type and variant B: no error, the result is `{"name":"n","type":"Component"}`: `extra` is lost;
- variant C: generation fails:
  `template "model" rendered Go that does not format: cannot parse source: 92:1: expected declaration, found ComponentAdditionalProperties (and 8 more errors)`.

### Expected

Extra keys survive a decode and an encode, whichever type of the hierarchy declares `additionalProperties`. Declared
properties of the base type and of the subtype never land in the map. Variant C generates code that builds.

---

## N3 — A tuple element of a polymorphic type does not build

### Problem statement

A tuple (an array with a list of `items` schemas) whose element is a polymorphic type does not build, as a definition
or as a property. The element is declared as a private field with an accessor, while the tuple's `UnmarshalJSON` and
validators use it as a field: `m.P1`.

Tuples are a JSON Schema construct that Swagger 2.0 does not allow, so generation needs `--skip-validation`. The
`additionalItems` of a tuple decode correctly with #3638; only the positional elements are affected.

### Swagger specification

```yaml
swagger: "2.0"
info: {title: n3, version: "1"}
paths: {}
definitions:
  Pet:
    type: object
    discriminator: petType
    required: [petType]
    properties:
      petType: {type: string}
      name: {type: string}
  Dog:
    allOf:
      - $ref: '#/definitions/Pet'
      - type: object
        properties:
          bark: {type: string}
  Pair:
    type: array
    items:
      - type: string
      - $ref: '#/definitions/Pet'
  Owner:
    type: object
    properties:
      pair:
        type: array
        items:
          - type: string
          - $ref: '#/definitions/Pet'
```

### Steps to reproduce

`swagger generate model --skip-validation -f n3.yml`, then `go build ./...`:

```
models/owner.go:220:3: cannot assign to m.P1 (neither addressable nor a map index expression)
models/pair.go:71:3: cannot assign to m.P1 (neither addressable nor a map index expression)
models/pair.go:121:18: m.P1.Validate undefined (type func() Pet has no field or method Validate)
models/pair.go:156:18: m.P1.ContextValidate undefined (type func() Pet has no field or method ContextValidate)
```

Same result with the current master.

### Expected

The models build, and each polymorphic element decodes to its concrete subtype and round-trips.

---

## N4 — Models of a polymorphic type with an inline array property sometimes do not build

### Problem statement

When a base type has an array property whose items are an inline object, the subtype's model sometimes refers to the
hoisted item type (`PetToysItems0`) without any file declaring it. The output changes from one run to the next with the
same spec and the same binary: the models built 8 times in 10 with the current master.

The generator builds the base type once for itself and once for each subtype, in map order. When it hoists the inline
item type, it writes the new `$ref` into the loaded spec. When a subtype's build goes first, the hoisted type is
declared nowhere.

### Swagger specification

```yaml
swagger: "2.0"
info: {title: n4, version: "1"}
paths: {}
definitions:
  Pet:
    type: object
    discriminator: petType
    required: [petType]
    properties:
      petType: {type: string}
      toys:
        type: array
        items:
          type: object
          properties:
            label: {type: string}
  Cat:
    allOf:
      - $ref: '#/definitions/Pet'
      - type: object
        properties:
          lives: {type: integer}
```

### Steps to reproduce

Run `swagger generate model -f n4.yml` and `go build ./...` ten times, each into a fresh directory. Some runs fail:

```
models/cat.go:23:15: undefined: PetToysItems0
models/cat.go:39:25: undefined: PetToysItems0
models/cat.go:44:30: undefined: PetToysItems0
models/cat.go:68:11: undefined: PetToysItems0
```

### Expected

The same spec generates the same code on every run, and it builds.

Workaround: declare the item type as a definition (`Toy`) and refer to it with `items: {$ref: '#/definitions/Toy'}`.
The models then build on every run.

---

## N5 — A discriminator renamed with x-go-name is marshalled under its Go name

### Problem statement

When the discriminator property has an `x-go-name`, the subtype's `MarshalJSON` writes it under the Go name instead
of the JSON name. The decoder reads the JSON name, so a value marshalled by the generated code cannot be read back.

### Swagger specification

```yaml
swagger: "2.0"
info: {title: n5, version: "1"}
paths: {}
definitions:
  Pet:
    type: object
    discriminator: type
    required: [type]
    properties:
      type:
        type: string
        x-go-name: PetKind
      name: {type: string}
  Dog:
    allOf:
      - $ref: '#/definitions/Pet'
      - type: object
        properties:
          bark: {type: string}
```

### Steps to reproduce

`swagger generate model -f n5.yml`, then decode `{"type":"Dog","name":"Rex"}` with `models.UnmarshalPet`, marshal it,
and decode the output again:

- marshalled: `{"PetKind":"Dog","name":"Rex"}`;
- decoding that output fails: `type in body is required`.

Same result with the current master. Reported first with the spec of #2198.

### Expected

The discriminator is marshalled under its JSON name (`"type":"Dog"`), and the value round-trips.

---

## V2 — Go shape of a polymorphic base type

Follows #232.

### Problem statement

A discriminated base type renders as a Go interface with getter and setter methods. Each subtype implements it with
private fields for the inherited properties. This choice explains several limits:

- inherited properties are not plain fields: a property holding a polymorphic value or a container of them needs a
  custom `UnmarshalJSON` on every type that holds it;
- the base type's own implementation is unexported and has no JSON methods (#N1);
- composing a base type with `allOf` requires all members' properties to be re-exposed as methods.

#232 discussed the alternative: a base struct with exported fields, embedded in each subtype, plus a small interface.

### Proposal

Decide the Go shape for v2, against these requirements, whatever the generated text:

1. every position of a polymorphic type builds: property, array, map, tuple element, `additionalItems`,
   `additionalProperties`, named definitions of each, and any nesting of these;
2. each value decodes to its concrete subtype and round-trips, including a value whose discriminator names the base
   type or an intermediate type;
3. the base type exposes every property it composes, from `$ref` and inline `allOf` members;
4. a hierarchy of any depth works, an intermediate type repeating the discriminator;
5. an unknown subtype in a response decodes to a value that round-trips (#1757).
