> [!NOTE]
> Last revision: 2026-12-27 (lab branch `lab/polymorphic-roles` in `.worktrees/polymorphic-roles`, rebased onto master b73dde614; 3a 08b7a89c8, 3b 51ac68bb0, composition rule ad27a4207, split 23b493ff0, agreement test 02871510d; containers cf2ca80da; intermediate c9b367eb1, D40 3df6f8011, decoders de778dc3d; makeGenDefinitionHierarchy split 2fa87197b; G1 ed9844891, G2 a130b314a; issue triage in references/polymorphic-roles/issue-triage.md)

# Polymorphic roles

## Summary

The generator records polymorphism in a few booleans on `GenSchema` (`IsBaseType`, `HasBaseType`, `IsSubType`), and each one
carries several meanings. Templates combine these flags and read the owning type through `$.`, which binds to whatever the
caller passed. This plan replaces the flags with explicit roles, computed once from the spec, and gives each schema a direct
link to its owner type. The work starts in a lab branch: compute the roles next to the current flags, prove they agree with
an empty regen diff, then move the templates over one role at a time.

allOf members get the same treatment in a second track: classify each member by shape, support the shapes we can, and log a
warning for the shapes we drop.

Origin: `polymorphism-allof-review.md` (mechanisms M2, M4, M6 for polymorphism; M5 for allOf).

## Context

**One flag, many meanings.** `IsBaseType` is set when:

- the definition is a discriminator root (`model.go:318`);
- a property's type is a base type (`:833`, `:894`);
- an array's element is a base type (`:590`, `:1394`);
- tuple items, additional items or additional properties are base types (`:380–386`).

`schema.gotmpl:1` reads it as "render as an interface". Containers that inherit it render as an interface too:
A1/#2198, A3, D35, #1570.

**Intermediate types.** A definition that is both a subtype and a discriminator appears in `di.Discriminators` and
`di.Discriminated`. It gets both flags. The subtype block runs second and overwrites `DiscriminatorField` and
`DiscriminatorValue`. `discee` holds one `ParentRef`, and `Discriminates` lists only direct children.

Verified on master 8790e6a2e with `references/polymorphism-allof-review/three-level-hierarchy.yaml`
(Animal -> Mammal -> Dog). The models don't compile:

- `animal.go`: `*Mammal is pointer to interface` (returned as `Animal`);
- `mammal.go`: `*Dog` and `*mammal` miss method `Kind`. `Dog` gets no accessor at all: `schema.gotmpl:52–75` ranges
  `.AllOf -> .Properties` one level deep, and Mammal's properties sit in `Mammal.AllOf[1]`.
- `unmarshalAnimal` has no `case "Dog"`: `discor.Children` holds direct children only.

**Parent context through `$.`.** Templates that touch polymorphic types use `$.` heavily: `schemavalidator.gotmpl` 39 times,
`schemabody.gotmpl` 31, `schema.gotmpl` 22. The most read fields are `$.ReceiverName` (21), `$.IsExported` (20), `$.Name`
(18), `$.IsTuple` (14), `$.GoName` (11), `$.DiscriminatorField` (11). Inside a `define` block `$` binds to the argument of
the `template` call. So `$.DiscriminatorField` returns the owner's field only when the caller passed the owner. A property
template called with a property, or a nested schema, reads the wrong object or nothing. Some cases cannot be written at all.

**Past attempts.**

- `xp-polymorphism` (2018): 6,952 lines across 20 files. It mixed allOf validation, tuples and polymorphism.
- `fix-1570-map-of-polymorphic-unmarshaller` (2018): 230 files, a refactor of `model.go` and `operation.go`.
- #3617 (closed 2026-12-23): 448 lines that merge allOf members onto a discriminator, with nothing in the model to say
  when that is valid.

All three changed the output and the model at once. This plan keeps the two apart.

## Trajectory

1. 📝 Design the roles table
   > One role per definition, one kind per place a type is used. Written down before any code.

   * ✅ Definition roles: plain, root, leaf subtype, intermediate (subtype and root).
   * ✅ Usage kinds: value of a polymorphic type (interface, never a pointer), container of one (needs `UnmarshalJSON`),
     base embedded in a subtype, discriminator property.
   * ✅ Hierarchy data: full ancestor chain and all descendants, not just `ParentRef` and direct children.
   * ✅ Map each current flag combination to a role, and list the combinations with no sensible role.

2. 📝 Owner context
   > Give templates the owner type directly, so they stop relying on `$.`.

   * ✅ Decide the shape: a pointer to the owning `GenSchema`, or a small owner struct (name, receiver, discriminator field,
     exported, tuple). The second avoids cycles in the data dump.
   * ✅ List which `$.` uses it replaces, per template.

3. 🧪 Lab branch, no output change
   * ✅ 3a: `polymorphism.go` computes the hierarchies (`polymorphismOf`), warns `codegen.polymorphism` on several
     polymorphic parents, another discriminator than the root, a cycle. Agrees with `discriminatorInfo` on all 49 testdata
     specs that use a discriminator, once implicit children are set aside.
   * ✅ Decided (Fred, 2026-12-26): a $ref to a subtype that declares no discriminator composes it, it does not inherit
     (#541 `Lion` -> `Cat`). Parents must declare the discriminator, as in `discriminatorInfo`; the allOf member gets kind
     `composed-member`. Codegen of such compositions goes with the allOf track. Analyses now agree exactly on 49 specs.
   * ✅ 3b: `GenSchema.Owner` (`GenOwner`) and `GenSchema.PolyKind`, set in `makeGenSchema` (deferred, so early returns
     are covered) and in the subtype block (`markInheritedMember`). Regen diff empty on todolist.discriminators, bitbucket,
     #541. The three-level Dog tree shows the defect in data: Mammal's `legs` is `plain` under `Dog.allOf[0].allOf[1]`.
   * ✅ 3c: `TestPolymorphism_AgreesWithFlags` builds every definition of the testdata specs with a discriminator (51)
     and lists the flag/role mismatches by category; `knownFlagDivergences` maps each to its cause. It found:
     - my own conflation: an inherited property may hold a polymorphic value -> `PolyKind` split into `PolyKind`
       (plain, polymorphic value, container) and `PolyOrigin` (own, inherited member, composed member, inherited,
       discriminator);
     - D39 (new): a map property of a base type leaves its owner without `HasBaseType`: no `UnmarshalJSON`, every payload
       fails (`Components` in bug #2821, verified on master);
     - known: containers copy `IsBaseType` (A1, A3, D35); tuples of base types (A2); `IsSubType` on a property that refers
       to a subtype; `HasBaseType` on properties only, not elements; an intermediate keeps `IsSubType` as an inherited
       member (three levels).
   * ✅ Fixtures `testdata/codegen/polymorphism/three-level-hierarchy.yaml`, `map-of-base-type.yaml` (no compile check yet) and the A1/A3/D35 specs as failing fixtures (compile check).

4. ⏳ Move templates to roles, one role at a time
   * ✅ Containers (Fred: start here; no `dict` in templates, the data model carries what templates need):
     - data: `PolyRole` (definition role), `PolyFactory` (e.g. `UnmarshalPet`), exported `PolyKind` methods; hoisted inline
       roots registered by `makeNewType` (`addHoisted`);
     - `polymorphicDecoder` (in `schemapolymorphic.gotmpl`: a bare define resolves only within the caller's directory and
       its parents): one closure per container level, no per-depth names;
     - named containers: `type X []Pet` / `map[string]Pet` / `map[string][]Pet` + `UnmarshalJSON` (A1, D35);
     - container properties decoded by the subType serializer (plain owner) or the allOf serializer (composed owner) (D39);
       my first cut routed composed owners to subType: `BodyParameter` lost `schema` silently because the embedded
       `Parameter` has its own `UnmarshalJSON` -> composed owners keep the allOf serializer;
     - `model.go`: the `Field` rewrite and the `()` accessor apply only to an array that is a property of its owner
       (`Zoo.pens`, `Packs`);
     - checked: regen diff 0 on specs without containers; fixture-basetypes 51 -> 3 build errors (tuples, A2); round trips
       of Dog payloads through `Pets`, `PetsByName`, `Packs`, `Shelter`, bug #2821 `Components` and `BodyParameter`;
       new tests fail on master's `schema.gotmpl`.
     - not changed: map properties stay public fields (API); D33 (base-name element marshals `{}`), D7 (flaky hoisting).
   * ✅ Intermediate types (three-level hierarchy), 14325a5a2 + D40 d0b67e833:
     - data: `PolyCases` (factory cases; an intermediate child gets one case for its subtree, decoded by its own
       `unmarshal{X}`), `ChainProperties` (root first, then members, then own), `IsFlatMember` (an allOf member of a
       root or intermediate not embedded in its interface: the parent and polymorphic members embed, others pass on
       their properties); a leaf's inherited member takes its parent's `ChainProperties` and drops its nested allOf;
     - a named flat member (e.g. `MammalAllOf1` from `--with-flatten=full`) is resolved with
       `makeGenDefinitionHierarchy` to get its properties;
     - D40 fixed on the way: a leaf decodes inherited polymorphic properties with `polymorphicDecoder`;
     - checked: three-level builds (master 12 errors minimal, 22 full); round trip Dog through Animal, Mammal, Zoo;
       regen diff 0 on specs without hierarchies; full flatten: fixture-polymorphism 22 -> 3, basetypes 53 -> 5,
       no regression; new tests fail on master's factory template.
     - left: D33 now also hits the intermediate's own value (`mammal` marshals `{}`); D41 (allOf track).
   * 📝 Each move gets its own regen gate and compile check.
   * 📝 Expected to fix: A1/#2198, A3, D35/#1570, the three-level hierarchy, D33 (base-name payload decoded to `{}`).
   * 🔍 Check whether M6 (a base type composed with allOf, A4/#2413) becomes reachable with an intermediate role.

5. 📝 allOf member shapes (second track)
   * 📝 Classify each member: struct or `$ref` to one, extension-only, validation-only, required-only, overlapping names.
   * 📝 Compute the union of property names across members (follows `$ref` and nested allOf).
   * 📝 Support what we can: D34 (strict additional properties), #2194 (required in another member).
   * 📝 Log a warning naming the shape and what is dropped: #1880, #1904.

6. 📚 Issue instructions and v2
   * 📝 Rewrite the issue comments as "your shape is X; supported since / unsupported, workaround Y".
   * 📝 Copy the roles table into the v2 notes: the go-openapi/core analyzer needs the same output.

## Actions

1. ✅ Line agreed (Fred, 2026-12-27). v0.x: every construct we generate accepts a polymorphic value, a subtype or a
   container of them; allOf stays "one `$ref` to a parent + anonymous or plain members". v2: multiple inheritance,
   members from two hierarchies (A4/#2413), property narrowing/overlap, validation/required/extension-only members,
   #541 as a `Cat`, per-level discriminator field, oneOf/mapping. Support matrix: `references/polymorphic-roles/matrix/`
   (`run.sh <swagger> <outdir> [flags]`, `TWO_LEVEL=1` for a master-comparable run).
2. ⏳ Remaining supported constructs, in this order (lab, 2026-12-27): decoder fixes first, then D33, root
   additionalProperties, tuples (A2), operations round trip.
   - ✅ decoder fixes (array of arrays, properties + additionalProperties, tuple additionalItems): 2476e2882;
     fixture `tuple-of-base-type.yaml` added (tuples need `--skip-validation`, kept out of the build test).
   - ⛔ `--with-expand` with discriminators: out of scope (Fred, 2026-12-27: already documented as breaking
     polymorphic types). D41 later.
   Status at the arbitrage: array of arrays (render failure), properties +
   additionalProperties (decode error), tuple additionalItems (decode error), tuple items (A2, build), root or
   intermediate with additionalProperties (lost), D33 own value (lost).
3. ⏳ PR and issues (2026-12-27). The lab goes out as one PR: #3638 (branch `fredbi:fix/polymorphic-roles`, opened 2026-12-27). G1 ed9844891 and G2 a130b314a fixed the last
   gaps of #2198 and #2413. Drafts, nothing posted: `references/polymorphic-roles/issue-comments.md` (close #1570,
   #2198, #2413; close #232 and #2220 with follow-ups) and `references/polymorphic-roles/new-issues.md` (N1–N5 v0.x, opened as #3639–#3643;
   V2 v2, opened as #3644). Triage numbers: `references/polymorphic-roles/issue-triage.md`.
   - #1757 stays open, restated: adding a subtype is compatible, removing or renaming one is breaking (error, never a
     panic). Decided (Fred, 2026-12-27): an unknown subtype decodes **by default** to a **new exported type per base**
     (`UnknownPet`) that keeps the base properties, the received discriminator and the raw JSON; its `Validate` fails
     with 422, so the server stays strict (it validates bodies) and the client tolerant (it does not validate
     responses). Tracked apart from N1. Release: not decided (v0.x or v2). #1757 closed and replaced by #3645 (Fred:
     the original lost sight of the actual problem).
   - Posted 2026-12-27: #232 commented and closed (superseded by #3639–#3645); comments on #1570, #2198, #2413
     (they close when #3638 merges); #2220 commented and closed, replaced by #3640.
4. ✅ Containers step committed (61c5d3894).
2. 📝 Step 4: move templates to roles, one role at a time.

Independent of this plan: batch 1 of the review (D30 panic, D7/D31 spec changed during the walk) does not touch roles.

## Achievements

1. ✅ Roles table drafted: six meanings of `IsBaseType` traced to their assignments; four definition roles, five usage kinds
3. ✅ Lab 3a: hierarchy analysis, agreement sweep over testdata (2026-12-26)
2. ✅ Owner context drafted: `$.` inventory per template, reduced to four questions; value struct proposed

## Appendix: open questions

- Can an intermediate type keep the interface for its own children and still satisfy its parent's interface? The Go shape
  is an interface embedding the parent interface; the templates generate no such embedding today.
- How far does the role model reach into operations (`server/responses.gotmpl`, `client/response.gotmpl`,
  `server/parameter.gotmpl` also read `$.`)?
