> [!NOTE]
> Last revision: 2026-12-26 (first draft). Context note for `../../polymorphic-roles.md`, steps 1 and 2.

# Polymorphic roles and owner context

All line numbers are against master 8790e6a2e.

## 1. What the flags mean today

### 1.1 Where they live

- `resolvedType` (`types.go:1052`) has `IsBaseType` and `HasDiscriminator`. The resolver sets both to "the schema has a
  `discriminator`" (`types.go:284`, `:295`, `:456`, `:670`).
- `GenSchema` embeds `resolvedType` and declares its own `IsBaseType`, `HasBaseType`, `IsSubType` (`structs.go:94–96`).
  `GenSchema.IsBaseType` shadows `resolvedType.IsBaseType`. In `model.go`, `tpe.IsBaseType` reads the resolver's field and
  `sg.GenSchema.IsBaseType` the outer one; `:1683`, `:2178` and `:2252` copy one to the other.
- `GenSchema.Parents []string` (`structs.go`) is never read or written.
- `IsExported` also carries polymorphism: `false` marks the unexported struct behind a root's interface
  (`schemapolymorphic.gotmpl:33`, `serializers/all-of.gotmpl`, `schemabody.gotmpl`).

### 1.2 Every assignment, and the meaning it carries

| Where | Flag set | Meaning | Proposed role or kind |
|---|---|---|---|
| `types.go:456`, `:670` | `resolvedType.IsBaseType` | the schema has a discriminator | root or intermediate |
| `model.go:318` | `IsBaseType`, `IsExported` | this definition is in `di.Discriminators` | role root (or intermediate) |
| `model.go:343` | `IsSubType` | this definition is in `di.Discriminated` | role leaf (or intermediate) |
| `model.go:375` | `IsBaseType`, `IsExported` on `AllOf[i]` | this allOf member is the parent, rebuilt | kind inherited member |
| `model.go:380–386` | `IsBaseType` on the member's properties, items, additional properties | read through an accessor | kind inherited property |
| `model.go:590` | `IsBaseType` on an array | its element has a discriminator | kind container (bug source: A1) |
| `model.go:1394` | `IsBaseType` copied from items to the array | same | kind container (bug source: A1, A3) |
| `model.go:833` | `IsBaseType`, `IsExported`, `HasBaseType` | inline object with a discriminator, hoisted | role root, hoisted |
| `model.go:894` | `IsBaseType`, `HasBaseType`, `IsNullable=false` on a property | property refs a root | kind polymorphic value |
| `model.go:899` | `IsSubType` on a property | property refs a subtype | kind plain value (the flag looks wrong here) |
| `model.go:959` | `HasBaseType` on the owner | a property is polymorphic | owner needs custom JSON |

So `IsBaseType` has six meanings, `IsSubType` two, `HasBaseType` two.

### 1.3 What the three-level case shows

`three-level-hierarchy.yaml`: Animal (root) <- Mammal (intermediate, own discriminator) <- Dog (leaf).

| Generated | Fault | Cause |
|---|---|---|
| `Mammal` interface | correct: embeds `Animal`, adds `Legs()` | |
| `mammal` struct | no `Kind()`, `Name()` | the impl struct gets accessors for its own properties only |
| `Dog` struct | no accessor at all, not even `Legs()` | `schema.gotmpl:52–75` ranges `.AllOf -> .Properties` one level deep; Mammal's properties sit in `Mammal.AllOf[1]` |
| `unmarshalAnimal` | `case "Mammal": var result Mammal; return &result` | `Discriminates` maps the child to its Go type and the template assumes a struct |
| `unmarshalAnimal` | no `case "Dog"` | `discor.Children` holds direct children only |

Two more gaps in `discriminatorInfo` (`discriminators.go:58–85`):

- a schema with two allOf `$ref`s to roots keeps the last one in `subTypes` (multiple inheritance, silently);
- a subtype that declares a different `discriminator` field from its parent is not checked.

## 2. Roles table

### 2.1 Definition roles

Computed once, from the spec, before any `GenSchema` is built.

| Role | Spec shape | Go output |
|---|---|---|
| plain | no discriminator, no allOf `$ref` to a root | as today |
| root | `discriminator`, not a subtype | exported interface; unexported impl struct; `Unmarshal{X}` and `Unmarshal{X}Slice` factories |
| leaf | allOf `$ref` to a root or an intermediate, no discriminator | exported struct; accessors for every property of the whole ancestor chain; custom JSON |
| intermediate | both | interface embedding the parent interface; impl struct implementing the whole chain; own factory for its subtree; ancestors' factories delegate to it |

Shapes with no role. Each gets a warning diagnostic and falls back to today's output:

- two allOf `$ref`s to roots (multiple inheritance);
- a subtype whose `discriminator` field differs from its parent's;
- a cycle in the hierarchy.

### 2.2 Hierarchy data, per root

Built once, shared by every schema of the hierarchy:

- `DiscriminatorField`: one field per hierarchy;
- per member: Go name, JSON name, discriminator value, parent, ancestor chain (root first), direct children, all
  descendants;
- inherited properties per member, flattened along the chain in declaration order.

The factory of a root or intermediate lists every descendant. An intermediate descendant is decoded by its own factory, never
as `var result Mammal`.

### 2.3 Usage kinds

> Revised in the lab: the kind is two fields. `PolyKind` (plain, polymorphic value, container) tells what the schema holds;
> `PolyOrigin` (own, inherited member, composed member, inherited, discriminator) tells how it relates to its owner. An
> inherited property may hold a polymorphic value.

Each place a type is used (property, array element, map value, tuple item, additional items, allOf member, body parameter,
response) gets one kind:

| Kind | When | Go output |
|---|---|---|
| polymorphic value | `$ref` to a root or intermediate | the interface type, never a pointer; decoded with `Unmarshal{X}` |
| container | array, map or tuple item whose element is, at any depth, a polymorphic value | the container keeps its own shape; it needs an `UnmarshalJSON` (or a decode helper) that calls the factory per element; never rendered as an interface |
| inherited member | an allOf member that refs the parent of a leaf or intermediate | no embedding; its properties become private fields with accessors |
| discriminator property | the hierarchy's `DiscriminatorField` | no field; the accessor returns the constant |
| composed member | an allOf member that refers to a member of a hierarchy without inheriting: the target declares no discriminator (#541 `Lion` made of a `Cat`) | allOf track |
| plain value | everything else, including a `$ref` to a leaf | as today |

An owner that holds a polymorphic value or a container of one needs custom JSON. That replaces `HasBaseType`.

### 2.4 What each role should fix

| Defect | Role or kind |
|---|---|
| A1/#2198, A3 | container is never an interface |
| D35, #1570 | container gets `UnmarshalJSON` |
| three-level hierarchy | intermediate; flattened inherited properties; full descendants in factories |
| D33 (base-name payload decoded to `{}`) | root factory decodes its own name into the impl struct with all fields |
| G3 (pointer to interface) | polymorphic value is never a pointer |
| A4/#2413, D27 | 🔍 maybe: a root composed with allOf could be a root whose own properties come from its members |

## 3. Owner context

### 3.1 How `$` works today

Inside a `define` block, `$` is the argument of the `template` call. So `$.X` gives the owner's `X` only when the caller passed
the owner. `schemaBody` is called with the definition from `schema.gotmpl:12` and `schemapolymorphic.gotmpl:33`, but also with
an inline anonymous schema from `schematype.gotmpl:19`, `:29`, `:37`. In the second case `$.IsSubType`, `$.IsExported` and
`$.DiscriminatorField` read the anonymous schema.

### 3.2 Inventory

Templates that read polymorphism flags; counts of `$.` reads.

| Template | Reads | What for |
|---|---|---|
| `schemavalidator.gotmpl` (19 defines) | `$.Name` 8, `$.IsMap` 8, `$.DiscriminatorField` 5, `$.IsExported` 4, `$.GoName` 4, `$.Discriminates` 4 | receiver type of `Validate` and `ContextValidate` (`camelize $.Name` / `$.GoName` / `$.Name`); skip the discriminator property |
| `schemabody.gotmpl` (8 defines) | `$.IsTuple` 13, `$.IsExported` 8, `$.IsSubType` 6, `$.IsBaseType` 2, `$.DiscriminatorField` 2 | private or public field; tuple or struct field; skip the discriminator |
| `schema.gotmpl` | `$.ReceiverName` 10, `$.GoName` 6, `$.DiscriminatorField` 4, `$.DiscriminatorValue` 2 | accessors of inherited properties on a subtype |
| `serializers/all-of.gotmpl` | `$.IsExported` 8 | private or public field name in the allOf serializer |
| `structfield.gotmpl` | `$.IsBaseType` 4 | `$` is the field itself here: no owner involved, but reads the overloaded flag |
| `server/responses.gotmpl`, `client/response.gotmpl`, `server/parameter.gotmpl` | 12, 8, 4 | operation context, not polymorphism; out of scope |
| `enumConstants` (`$.ConstType`, `$.Holder`) | | called with a `dict`; out of scope |

Every polymorphism read falls in one of four questions:

1. What is the owner's Go type and receiver? (`$.GoName`, `$.Name`, `$.ReceiverName`, `$.Discriminates`)
2. Is this field private (backs an accessor) or public? (`$.IsExported`, `$.IsSubType`, `$.IsBaseType`)
3. Is this the discriminator property? (`$.DiscriminatorField`, `$.DiscriminatorValue`)
4. Is the owner a tuple? (`$.IsTuple`)

### 3.3 Proposed shape

A small value struct on every `GenSchema` that belongs to a generated Go type (properties, allOf members, items, additional
properties):

| Field | Answers |
|---|---|
| `GoType` | 1: receiver type for methods (`Dog`, or `mammal` for an impl struct) |
| `ReceiverName` | 1 |
| `Role` | the definition role of the owner |
| `IsTuple` | 4 |
| `Hierarchy` | pointer to the shared hierarchy data (2.2); nil outside a hierarchy |

And on the field itself, a kind (2.3), which answers question 2 (inherited property means private) and question 3
(discriminator property).

`Hierarchy` refers to members by name, not by `GenSchema`, so the data dump has no cycles. An inline anonymous struct is a new
Go type: it is its own owner.

Rejected: a pointer to the owning `GenSchema`. `GenSchema` values are copied all over `model.go` (`MergeResult`,
`shallowClone`, slices of values), so the pointer would point at a stale copy, and the data dump would cycle.

## 4. Lab branch, step 3

1. New `polymorphism.go` replaces `discriminators.go`: builds the hierarchies once, logs the warnings of 2.1.
2. Set `Owner` and the kind while building, alongside the current flags.
3. An agreement check (test only): after building each model, derive the old flags from roles and kinds and compare. A
   mismatch is either a wrong role or one of the bugs of 2.4; the test lists them.
4. Regen diff on the full fixture set must be empty.
5. Add `three-level-hierarchy.yaml` and the A1, A3, D35 specs as fixtures, expected to fail the compile check.
