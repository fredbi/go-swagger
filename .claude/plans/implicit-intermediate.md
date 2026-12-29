> [!NOTE]
> Last revision: 2026-12-29 — D83 (1c10f5851), step 1 (2223682a5) and step 2 (aa7e15ffc, D27, #3656) committed, not pushed
> D84 recorded, out of scope. Lab branch `lab/implicit-intermediate` from master `06ad896d5`.

# Polymorphic hierarchies: implicit intermediates and per-level discriminators

## Summary

Make a polymorphic hierarchy deeper than one level work, whether or not the middle type repeats the discriminator.
Two defects:

* **D75**: `Dog` extends `Mammal`, a subtype of `Expr` that does not repeat `discriminator: kind`. `Dog` is not
  reachable through `Expr`, and marshals as `Mammal` (it inherits `Kind()`).
* **D27 / #3656**: `Sub` extends `Base` and declares another discriminator (`name`, where `Base` uses `kind`).
  Generation warns, then the code does not build.

Reading (Fred, 2026-12-29): Swagger 2.0 describes polymorphism as a hierarchy, and allows as a discriminator value
"the name of this schema or any schema that inherits it". Inheritance is transitive: a subtype extended by another
definition is an intermediate, with the discriminator it inherits. A middle type may switch to its own discriminator
property for its subtree. Breaking the Go shape of hierarchies that never worked (a struct becomes an interface) is
accepted, with a release note.

## Context

What master `06ad896d5` does (probe specs in the scratchpad, `lab-ii/specs`):

| Shape | Generation | Build | Behaviour |
|---|---|---|---|
| explicit: `Mammal` repeats `discriminator: kind` | ok | ok | `Expr` and `Mammal` are interfaces; `Unmarshal<Expr>` routes `"Mammal", "Dog"` to `Unmarshal<Mammal>`; `{"kind":"Dog"}` decodes as `*Dog` and round-trips |
| implicit: `Mammal` has no discriminator (D75) | ok | ok | only `Expr` is an interface; `"Dog"` is an invalid value; `Dog` embeds `Mammal`, marshals `kind: Mammal` |
| switched: `Sub` declares `name` (#3656) | warning: `Sub` left out of the hierarchies | `undefined: sub` | the two models disagree |

Two models decide polymorphism:

* `polyAnalysis` (`polymorphism.go`, `polymorphismOf`): a full tree per root, with `Role`
  (root / intermediate / leaf), `Ancestors`, `Children`, `Descendants`. `link` promotes any member with children to
  `roleIntermediate`. Only `polyParents` requires the parent to *declare* a discriminator; `place` excludes a member
  whose discriminator differs from its root's.
* `discriminatorInfo` (`discriminators.go`): base type = declares `discriminator`; subtype = direct allOf `$ref` to a
  base. It drives `IsBaseType`, `makeRootHierarchy` / `makeSubTypeHierarchy`, and about 10 call sites
  (`model.go`, `reserved_names.go`). About 15 more places read `schema.Discriminator` directly (`types.go:685`
  `IsBaseType`, `HasDiscriminator`, `model.go`, `model_allof.go`).

The explicit-intermediate path is complete and tested on master: chained factories (`PolyCases`), `parentDefinition`
flattening, the base map (D64), strict mode (D74), deep copy, the discriminator write (round 4).

Specs of the implicit shape in `testdata`: `bugs/541` (Pet → Cat → Lion), `bugs/743` (Foo → Id → Awol),
`bugs/3133` (PermissionExpression → PermissionBooleanExpression → PermissionExpressionEqual). The regen will list
the others.

## Trajectory

1. ⏳ **Implicit intermediates (D75)**
   > A subtype extended by another definition becomes an intermediate with the inherited discriminator.

   1. ✅ No change to `polyParents`: the pass runs first, so every parent declares its discriminator.
   2. ✅ Normalization pass (`inheritDiscriminators`, run by `prepareHierarchies` after `marshalFlatSpec`): write the inherited field into each implicit intermediate of the in-memory spec
      (`Mammal.Discriminator = "kind"`), before `analysis.New` and `discriminatorInfo`. Every reader of the raw
      keyword then sees the explicit shape. Info diagnostic: `"Mammal" is an intermediate type of "Expr":
      discriminator "kind" inherited`.
   3. ✅ Removed `extendedWithoutDiscriminator` (round 4).
   4. ✅ Root value from `x-discriminator-value` / `x-class` (`makeRootHierarchy` used the definition name: the getter
      and the factory disagreed, on master too).
   5. ✅ `parentDefinition` clears `IsSubType` on every parent (3133: a parent with no properties kept it); a property
      that refers to an intermediate gets `IsBaseType` only (`buildProperties`).
   6. ✅ **D83**: maps at several levels (ledger), fixture `hierarchy-maps` (4 modes). `bitbucket.json` builds again.
      Minimal fix: the empty root map stays next to the type's own, as master does at one level.
   7. 📝 **D84** (ledger): a typed map in an inline member of a base type drops the member. On master too; not here.
2. ✅ **A middle type with its own discriminator (D27, #3656)** — committed `aa7e15ffc`
   > Each factory switches on the field of its own level.

   1. ✅ Semantics settled (Fred, 2026-12-29): see the decisions appendix.
   2. ✅ `polyMember` carries `DiscriminatorField` (the field its factory switches on) and `DiscriminatorFields` (root
      first); `place` no longer excludes the member, and reports an info diagnostic instead of the warning.
   3. ✅ `GenSchema.DiscriminatorFields` + `IsDiscriminator(name)`: every template check `eq $.DiscriminatorField
      .OriginalName` moved to it (schema, schemabody, schemapolymorphic, schemavalidator, sub-type, deep-copy), plus
      `enum.go` and `shallowValidationLookup`. Since V(T) is the same in every field, each discriminator getter returns
      `DiscriminatorValue`, and each decoder checks every field. `makeSubTypeHierarchy` keeps the factory field of an
      intermediate type.
   4. ✅ Undeclared write for several fields (`UndeclaredDiscriminators`); maps, strict, objmap, deep copy covered.
   5. ✅ Fixtures: `testdata/bugs/3656` (switched field at levels 2 and 3, implicit intermediate under a switched one,
      x-discriminator-value / x-class / x-go-name, holder with each polymorphic type, reject cases) and
      `fixture-3656-maps.yaml` (maps at three levels), 4 modes each; `undeclared-discriminator` gains `Binary [__op]` →
      `Plus`. Regen of the 76 discriminator specs against the step-1 binary: no file changed.
3. 📝 **One model** [🛠️]
   > Move the readers of `discriminatorInfo` and `schema.Discriminator` onto `polyAnalysis`, then drop the
   > normalization pass and `discriminatorInfo`. Can land after 1 and 2, or be cut if 2 needs it first.
4. 📝 **Tests** [🏁]
   1. 📝 Matrix: 2 and 3 levels; implicit, explicit and mixed; `$ref` and inline members; the 3133 shape (discriminator
      not a property); a switched field at level 2 and 3; the value of each level from its name, `x-discriminator-value`
      or `x-class`, and its Go type from `x-go-name`. Modes: default, strict, object-as-map, deep copy.
   2. 📝 Each fixture round-trips every type through its root and through each intermediate, and checks the Go type
      decoded.
   3. 📝 Gatekeeper run against master on 541, 743, 3133 and the new fixtures.
5. 📝 **Release** [📚]
   1. 📝 Regen to list every spec where a struct becomes an interface: release note, migration note.
   2. 📝 Doc: polymorphism page — hierarchy rules, inherited and switched discriminators, the diagnostics.

## Actions

1. 📝 Next: step 3 (one model) or step 4 (matrix + gatekeeper).
2. ✅ D83 committed as `1c10f5851`, step 1 as `2223682a5` (lab/implicit-intermediate, not pushed).
3. ✅ Regen of the testdata specs with a discriminator (76), again after D83: every lab output builds, except
   `map-of-arrays.yaml` and `fixture-2129.yaml`, which fail on master too. Changes: changes in 541, 743, 3133, strict-polymorphic,
   undeclared-discriminator, bitbucket (two copies), and the new fixture. Others identical.
4. ✅ Root value checked and fixed (step 1.4). Was: check the root's value: `makeRootHierarchy` sets `DiscriminatorValue = name` and `Discriminates[name]`, ignoring
   `x-discriminator-value` and `x-class` on the root (`discriminatorValueOf` honours them).
5. 🔍 Two types of one hierarchy with the same value (`x-discriminator-value` or `x-class`): today's behaviour, and the
   diagnostic it needs.

## Achievements

* Step 1, committed `2223682a5` (2026-12-29): `inheritDiscriminators` + fixture `testdata/bugs/implicit-intermediate` (3 levels,
  x-discriminator-value / x-class / x-go-name, properties typed with intermediates) in default, strict, objmap and deep
  copy; `TestInheritDiscriminators`; 541, 743, #541 owner tree, strict-polymorphic and undeclared-discriminator tests
  moved to the new shape (Constant and Sum now round-trip through Expression). Implicit and explicit specs generate the
  same code. Suite, Go 1.26 and lint pass.

## Appendix: decisions for step 2 (D27)

Settled by Fred, 2026-12-29:

* **Values per field: the concrete type at every level.** An `X` payload is `{"kind":V(X),"name":V(X)}`. Each factory
  routes the values of all descendants of a child to that child's factory.
* **A `Sub` payload carries its own field**: `{"kind":V(Sub),"name":V(Sub)}`; `name` is required at the level that
  declares it.
* **ATTENTION: `x-discriminator-value` and `x-class` change the value.** V(T) is `x-discriminator-value`, else `x-class`,
  else the definition name (`discriminatorValueOf`; `discriminatorInfo` agrees). V(T) belongs to the schema of T, so it
  is the same in every field. Routing sets, case lists, getters and the undeclared-discriminator write all use V(T),
  never the definition name; `x-go-name` changes only the Go type.

The questions as first written:

1. **Values per field.** `Base [kind]` → `Sub [name]` → `X`. Which values does a `X` payload carry?
   Proposal: each field takes the value of the concrete type: `{"kind":"X","name":"X"}`. `Unmarshal<Base>` routes
   `kind` in {`Sub`, `X`} to `Unmarshal<Sub>`, which switches on `name`. This follows "the name of this schema or any
   schema that inherits it" at both levels, and matches how master routes explicit intermediates.
   Alternative: `X` carries `kind: "Sub"` (the branch) and `name: "X"` (the leaf). Shorter routing, but `kind` then
   does not name the type.
2. **A `Sub` payload**: `{"kind":"Sub","name":"Sub"}`, or is `name` optional at the level that declares it?
   Swagger requires the discriminator property in `required`.
3. **Marshal**: write both fields from the concrete type (`Kind()` and `Name()` return `"X"`).
4. **Same property, declared again** (`Mammal` repeats `kind`): no change, an explicit intermediate.

## Appendix: risks

* **Normalization mutates the spec.** Codegen already does (`makeNewStruct`), and each run loads its own copy; the
  pass must run before any analysis, and once (parallel generation renders after the model is built).
* **Breaking Go shape.** `Mammal` (struct) becomes an interface in every implicit hierarchy; code that builds a
  `Mammal{}` literal or embeds it stops compiling. Accepted: those hierarchies never worked through their root.
* **`required` and the discriminator.** An implicit intermediate does not list `kind` in its own `required`; the
  explicit fixtures have the same shape and work.
* **Two fields (step 2)** touch every polymorphic template; it may push step 3 (one model) first.
