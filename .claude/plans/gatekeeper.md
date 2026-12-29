> [!NOTE]
> Last revision: 2026-12-29 (r4: branch check of `fix/polymorphic-round4` against master, appendix D;
> r3: probe extended to polymorphism and `--with-deep-copy`, on master 1ceb8fed1;
> r2: cost probe done, see the appendix; r1: proposal)

# Gatekeeper: functional contracts at scale

## Summary

Agents copy the tests around them, so their tests check what the generated code looks like. Those tests pass "on paper"
while the code misbehaves, and the follow-up fixes cost Fred's time. The gatekeeper runs functional contracts on
generated code, at scale, against master or a PR head, whenever Fred wants some reassurance. It checks behaviour: the
documents a model accepts and rejects, its JSON round trip, the requests a server binds or refuses. Its expectations
come from the spec, mostly through reference implementations (go-openapi/validate, the untyped runtime), not from the
generated source. It does not replace the existing tests yet; that stays the long-term target.

## Context

- gentesting (codegen `feat/gentesting-port`) builds generated code into a Go plugin and drives it by reflection. The
  go-swagger layer (`generator/internal/gentest`, branch `feat/gentesting-contract`) adds `Model`, `Server`, `URL`.
  See codegen `.claude/plans/gentesting.md` and `gentesting-handlers.md`.
- Cost today: one plugin build per spec, ~2 s each. The generator tests use 285 specs (495 references, 277 of them in
  `testdata/bugs`, 57 in `testdata/enhancements`) and 1,506 source assertions. One build per spec does not scale.
- Most recent master fixes are option-specific: `--validation-constants` on inline bodies, `--with-deep-copy` for
  aliases and tuples, `--strict-additional-properties` under allOf, `--struct-tags yaml` with allOf.
- The branch needed 3 rebases in 2 days: a suite on a branch goes stale faster than Fred can run it.

## Trajectory

1. ✅ Cost probe [⚡] (results in the appendix)
   * ✅ one module, one models package per fixture, unchanged: no merge, no renaming
   * ✅ timings: one cell of 242 fixtures in ~30 s and 500 MB; one fixture alone ~1.2 s
   * ✅ `validate` oracle: 16,000 cases per cell, 219 divergences, mostly in 6 classes
   * ✅ 3 bugs in generated code that the current tests never see
   * ✅ r3: polymorphic specs (46 fixtures, 195 definitions): decode through `Unmarshal<Base>`, one document per subtype
   * ✅ r3: `--with-deep-copy` cell: `DeepCopy` equals the original, and changing the copy leaves the original alone
   * ✅ r3: 3 more bugs, all in fixtures that already have tests (appendix B, 7–9)
   * ✅ r4: branch check: same probe on master and a branch, diff case by case (appendix D)
   * ✅ r4: load check (a child process imports every package, drops the ones that panic in `init()`), strict and
     object-as-map cells, an undeclared-key document, a strict contract (an unknown key must be rejected)
2. 📝 Hosting [🛠️]
   * 📝 experimental release of gentesting in codegen (`gentesting/v0.0.x`)
   * 📝 `hack/gatekeeper`: its own module, `replace github.com/go-swagger/go-swagger => ../..`, like the playground
   * 📝 move the 4 commits of `feat/gentesting-contract` there (or keep `gentest` shared, to decide)
3. 📝 Oracles
   * 📝 models: generated `Validate` vs `validate.NewSchemaValidator` on the same document; JSON round trip
   * 📝 documents from the spec: `example` values, a synthesized value, one mutation per constraint
   * 📝 servers: generated server vs untyped middleware (go-openapi/runtime), same request, same verdict
   * 📝 list of known divergences, each with an issue link (6 classes found, see the appendix)
   * 📝 round trip: normalize date-times and empty containers before comparing
   * 📝 hand-written contracts for what an oracle cannot check: defaults, `x-go-*`, polymorphism
4. 📝 Matrix
   * 📝 fixture aggregates: models, API (parameters and responses), polymorphism
   * 📝 option sets: default, `--with-enum-types`, `--validation-constants`, `--strict-additional-properties`,
     `--with-deep-copy`, `--struct-tags yaml`, flatten modes
   * 📝 fixtures that stay alone: specs that must fail, flatten naming, name collisions, `operationId` clashes,
     diagnostics
5. 📝 Isolation [🛠️]
   * 📝 a panic in `init()` or a stack overflow kills the test process: run each cell in a child process
   * 📝 a load check: import every package once, drop the ones that panic, report them
   * 📝 known-bad list keyed by fixture path, each entry with its issue
6. 📝 Runs and report [🛠️]
   * 📝 `workflow_dispatch` with a ref (master or a PR head), plus a scheduled run on master
   * 📝 one job per cell (memory: the nonreg job already gets OOM-killed)
   * 📝 report by cell, definition and case, with the diverging document

## Actions

1. ⚠️ Fred triages appendix B: items 7–9 are new in r3, recorded as D75–D77 in [go-swagger-defects.md](go-swagger-defects.md)
2. 📝 Fred decides: hosting and the gentesting release, oracles as the main source, run cadence
3. 📝 Fred decides which divergence classes are by design (appendix C)

## Achievements

- ✅ Cost probe (2026-12-28) ⭐⭐: `generator/gatekeeper_probe_test.go`, build tag `gatekeeperprobe`, uncommitted in the
  `feat/gentesting-contract` worktree. It found 3 bugs on its first full run.
- ✅ Probe r3 (2026-12-29) ⭐⭐: polymorphism and a deep-copy cell. 3 more bugs, in fixtures whose own tests pass:
  the tests run the fixture with one option set, the probe runs every fixture with every cell.

## Appendix: risks

- ❌ One definition that does not compile fails the whole cell. The report must name the definition.
- ❌ Flatten hoists names from the whole document: in an aggregate, a bug that depends on a hoisted name may move.
- ❌ `validate` has bugs of its own: a divergence is a lead, not a verdict, until someone reads it.
- ❌ A test process cannot unload plugins: 2 aggregates × 8 option sets = 16 plugins in memory.
- ❌ Most fixtures were written for source assertions: some only make sense with a test setup (a `config.yaml`, external
  types, a subset of definitions). The probe skips them; the gatekeeper needs a manifest of fixtures with their options.

## Appendix A: probe results

Fixtures: 285 specs referenced by the generator tests; the probe walked `testdata/bugs`, `testdata/enhancements` and 3
`todolist.*` specs. Skipped: 161 without definitions, 58 with an external `$ref`, 41 with a discriminator (a separate
aggregate), 10 that do not load, 3 with a missing `x-go-type` package, 2 that need their `config.yaml`.

| step (one cell, 253 fixtures) | result |
|---|---|
| generate, one package per fixture | 246 generate (7 errors), 13 s, sequential |
| `go mod tidy` and version pinning | 0.3 s |
| `go build ./...` to find broken packages | 2.6 s, 4 packages dropped |
| plugin build and load | 8.5 s, 1,750 files, 6.2 MiB of Go |
| `validate` oracle, 1,751 definitions | 5.7 s, ~16,000 cases |
| whole cell | ~30 s, 500 MB RSS |

Baseline: one fixture per plugin costs ~1.2 s, so 242 fixtures cost ~5 min per option set. The cell takes 30 s. With 8
option sets, the matrix is ~4 min on one runner, or ~30 s per job in parallel. Generation is now the largest step and
runs one fixture at a time: it can run in parallel.

The `validation-constants` cell gives the same verdicts as the default cell, as it should.

Oracle tallies (default cell): 12,795 agree on reject, 1,476 agree on accept, 147 generated accepts and `validate`
rejects, 41 generated fails to decode and `validate` accepts, 31 generated rejects and `validate` accepts, 66 types
without `Validate`, 213 round trips that differ, 68 circular definitions skipped.

### r3 (2026-12-29, master 1ceb8fed1)

The probe keeps the 46 fixtures with a discriminator. For a base type, the Go type is an interface: the probe decodes
with `Unmarshal<Base>`, and checks that the decoded value has the type the discriminator names. Each base type gets one
document per subtype (transitive, up to 5) and one with its own name. Nested polymorphic values hold the first subtype.
The discriminator value comes from `x-discriminator-value`, then `x-class`, then the definition name.

The deep-copy cell runs `DeepCopy` on every accepted value. The copy must marshal like the original. The probe then
changes every scalar, slice element and map entry in the copy (unexported fields too, through `unsafe`), and the
original must marshal as before. It leaves external types alone: `DeepCopy` assigns them by design
(`model_options.md:254`).

| | default | deep-copy |
|---|---|---|
| fixtures kept, generated, compiled | 299, 292, 289 | 299, 292, 287 |
| generate / plugin build and load | 25 s / 16 s | 22 s / 28 s |
| agree (reject + accept) | 19,291 + 2,634 | 19,247 + 2,609 |
| polymorphic decodes to the right subtype | 288 | 269 |
| base type rejects a subtype (item 7) | 8 (4 fixtures) | 8 |
| `DeepCopy` ok / no method | | 2,610 / 159 |
| `DeepCopy` shares memory | | 0 |
| whole run, 2 cells | 148 s | |

Not sorted yet: "generated accepts, `validate` rejects" grew from 147 to 674, and round trips that differ from 213 to
508. The probe now covers more fixtures and synthesizes deeper values (maps get an entry, objects past depth 4 keep
their required properties). Those counts need a pass before they mean anything.

Synthesizer limits found on the way: a non-literal `pattern` gets "aaa", so 3 circular fixtures without an oracle
(`bugs/2161`, `bugs/2821`) fail on it; an empty object `{}` as a map value fails `required` in 2 of them.

## Appendix D: branch check, `fix/polymorphic-round4` (4dd0263e8) against master (1ceb8fed1)

Protocol: a detached worktree of the branch (`.worktrees/probe-round4`, `go.mod` wired to gentesting, not committed),
the same probe file in both, 4 cells each, run side by side in ~4 min. Each run writes one line per case
(`$PROBE_OUT/cases-<cell>.tsv`: fixture, definition, case, outcomes, last error); `scratchpad/cmp/diff.py` sorts the
cases into regression, fixed, changed, new fixture.

| cell | regressions | fixed | notes |
|---|---|---|---|
| default | 0 | 0 | the branch does not move the default cell |
| deep-copy | 0 | 0 | D76, D77 still do not build (also checked with the CLI) |
| strict | 6 | 195 | unknown key accepted: 204 cases in 46 fixtures on master, 10 in 8 on the branch (2 are probe noise) |
| object-as-map | 1 (an improvement) | 18 | `additionalProperties: true` values decode now (D72), 11 fixtures |

Regressions, both under `--strict-additional-properties`:

1. ❌ **An inline allOf member's declared property is rejected as unknown** (valid spec, D71's fixture `bugs/3657`).
   `Shipment.carrier: allOf [$ref Party (base type), {properties: {note}}]`: `{"carrier":{"kind":"Party","note":"n"}}`
   fails with `json: unknown field "note"`; master accepts it.
2. ⚠️ **A discriminator that is not a declared property is rejected as unknown** (`bugs/3133`, invalid spec, needs
   `--skip-validation`): `json: unknown field "__type"` on every `PermissionExpressionEqual`. Pre-existing and
   related, on master too: such a subtype marshals without its discriminator (`{"value":1}` for `Constant` in the
   branch's own `strict-polymorphic` fixture), so its value does not decode back through the base type.

New fixtures: their divergences from `validate` all come from one reading of `additionalProperties` inside an allOf
member. JSON Schema applies it to every key the member does not declare (`legs in body must be of type string`,
`.kind in body is a forbidden property`); go-swagger applies it to the keys no type of the composition declares. That
is the D64/D73/D74 ownership question, by design on go-swagger's side.

Unchanged on the branch: D75 (grandchild), and under strict a direct `json.Unmarshal` into the grandchild fails with
`invalid kind value: "Dog"` (master too). Init panics under `--with-object-as-map`, on both: `bugs/1397/fixture-1397b`,
`bugs/1487/fixture-itching` (enum values do not decode into the map type, a D68 sibling).

Recheck on 9120aae04 (D79 `9120aae04`, D80 `bddcda338`, by session release-v039): both fixed. Strict against master:
195 fixed, 1 regression (3133 `PermissionBooleanExpression` now rejects an Equal payload's `left`: consistent under
strict, D75 underneath). Object-as-map: 8 regressions, all one side effect of D80 plus one improvement (2587). A subtype
whose discriminator is not a property now marshals without it there too, as in the default cell on master. Default and
deep-copy cells: unchanged. `strict-polymorphic` `Sum` (under `Constant`) fails as D75.

Recheck on e5e37383b (`62cd06371` marshals an undeclared discriminator, `e5e37383b` fixes D76, D77): no regression
against 9120aae04 in any cell, 41 cases fixed per cell; 3640 and 3674 build under deep copy and pass the `DeepCopy`
check. Two findings sent to release-v039: under `--with-object-as-map`, the base's unexported struct writes `__type`
twice (duplicate key, new); in both modes the 3133 grandchild writes its parent's `"boolean"`, so it decodes back as
the parent without an error (D75 shape, was a decode failure).

Recheck on ecf306dd0 (writes a discriminator once, and only for its own type): both findings fixed. Against
e5e37383b, 6 regressions per cell, the ones release-v039 predicted (3133 `boolean` and `Constant` round trips, back
to master's behaviour until D75). No duplicate key in a token scan of 3133 and `undeclared-discriminator`, both modes.
Against master: 0 regressions in default and deep-copy, 1 in strict (D75), 8 in object-as-map (master kept
`__type` by accident through the extra-keys map, plus the 2587 improvement).

Probe limits seen here: the probe's JSON comparison keeps the last of duplicate keys; check them with a token scan. The
unknown-key document picks the first subtype, which may declare a map (`Bird`, `Click`).
The default cell has no contract that the branch changes: the undeclared-key document mostly meets the allOf reading
above.

## Appendix B: findings to triage

1. **D68** in [go-swagger-defects.md](go-swagger-defects.md). `codegen/todolist.enums.yml`, `SliceAndAdditionalItemsThing`:
   importing the package panics in `init()`. The enum
   lists strings where `additionalItems` is `float`; the generator should reject it, as it rejects an int8 overflow.
   `TestEnum_SliceAndAdditionalItemsThing` passes on source assertions.
2. **D69**. `bugs/1171/swagger.yaml`, `Zones` (an array with `properties`, no `items`): `Validate` calls itself, stack overflow.
   No test uses the fixture.
3. `bugs/1767/flatten.yaml`, `Identifier`: invalid recursive type, the package does not compile. No test uses it.
4. Required property with a `default` (`bugs/1277`, `AmbariStackDetails.verify`): generated code rejects a missing
   value, `validate` accepts it. A generated server and the untyped runtime answer differently.
5. go-openapi/validate: `prepareSchema` expands sub-schemas again at each level; on circular definitions
   (`bugs/957`) one document takes minutes.
6. To check: `enhancements/markdown-site`, `x-go-type` `time.Time` in nested arrays without `noValidation`: generated
   code calls `Validate` on `time.Time`. By design (hints required) or a gap.
7. r3, **D75**. **A subtype of a subtype loses its type when the middle type does not repeat the discriminator.** The base
   `Unmarshal<Base>` lists direct children only: `{"kind":"Dog"}` fails with `invalid kind value: "Dog"`. The
   grandchild embeds the middle struct and inherits its `Kind()`, so a `Dog` stored as the base marshals as
   `{"kind":"Mammal","bark":"w"}` and decodes back as a `*Mammal`: `bark` is lost without an error. Valid spec.
   Reduced spec in D75: `Expr {discriminator: kind, required:
   [kind]}`, `Mammal: allOf [Expr, {properties: {legs}}]`, `Dog: allOf [Mammal, {properties: {bark}}]`. Seen in
   `bugs/541` (Pet → Cat → Lion), `bugs/743` (Foo → Id → Awol), `bugs/3133`. `deep-copy-intermediate` passes because
   its `Mammal` repeats `discriminator: kind`. Related: D27 (different discriminator per level, v2). To decide: support
   it, or reject the spec at generation.
8. r3, **D76**. **`--with-deep-copy` does not build when a subtype has `additionalProperties`** (`bugs/3640`, valid spec).
   `Click.DeepCopyInto` uses `m.ClickField`; the map field is `Click`. The fixture's own test runs without deep copy.
9. r3, **D77**. **`--with-deep-copy` does not build for a polymorphic type with an inline object property** (`bugs/3674`, valid
   spec). `Derived.DeepCopyInto` uses `m.hostField.dictField`; the anonymous struct's fields are `Dict`, `Tags`.

## Appendix C: divergence classes (to sort into "by design" or "bug")

- A schema with `properties` but no `type`: go-swagger decodes a struct and rejects other JSON types; JSON Schema
  accepts them (41 cases).
- `type: object` without properties becomes `any`: generated code accepts a string (`bugs/103`).
- Tuple elements: generated code requires each one; JSON Schema does not without `minItems` (`bugs/1487`, `1571`).
- Optional field that is not a pointer: the zero value skips validation, `{"age": 0}` passes `exclusiveMinimum: 0`.
- `readOnly` required properties (`bugs/106`): to check; the probe leaves `readOnly` properties out of its documents.
- Round trip: `omitempty` drops empty objects and maps, date-times gain milliseconds. Normalize, then compare.

The probe also found 4 fixtures that fail only because of how it ran them: `bugs/2385` (needs external types),
`name-conflicts/fixture-1857` (expected: a warning, then code that does not compile), and the 2 `config.yaml` fixtures.
