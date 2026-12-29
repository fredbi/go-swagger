> [!NOTE]
> Last revision: 2026-12-27 — ⏸️ PARKED by Fred, not in v0.38.0. `generate cli` never left the advanced prototype stage and
> needs a rethink as a whole; resume from here
> 2026-12-27 — naming design to study, from the review of PR #3664
> 2026-12-11 — diagnosis, hand-patched proof of concept, proposal

# Basic polymorphic support in `generate cli` (D14)

## Summary

A cli generated from a spec with a `discriminator` does not build. Models and client do. The goal when we resume: the cli
builds, takes a base type as a JSON body, and has flags for the fields the base type declares. No change to the data
model nor to the models: cli templates only. Full support waits for v2, with D7 and D18.

## Context

Sweep of 2026-12-11 on `release-v038` ([references/cli-sweep.sh](references/cli-sweep.sh): generate cli, build models + client, then build cli):

| Specs | Cli builds | Cli does not build |
|---|---|---|
| with a discriminator (27 of 47 generate) | 1 | 26 |
| without: 1 in 4 of testdata, 69 whose models and client build | 58 | 11 |

Four causes, all in `generator/templates/cli`, where the templates treat the base type as a struct:

1. base type model: `retrieveModelPet…(m *models.Pet)` sets `m.Name = …` on an interface
2. subtype: `&m.Pet`, but a subtype has no embedded `Pet`: it has private fields and setters
3. body parameter: `models.Pet{}`, `&flagPetValue`, `json.Unmarshal` into an interface
4. property whose type is a base type: `&models.Pet{}` (1532, todolist.discriminators)

Inherited and base type fields are methods (`Name()`, `SetName()`), hence "cannot assign to m.X". Not checked yet: which
of the 26 specs also hit a cause outside polymorphism (bitbucket and conversions do; 2161 generates invalid source).

### Design

`SetName` is part of the `Pet` interface and each subtype implements it. One function per base type is enough:

* `retrieveModelPetFlags(depth, m models.Pet, …)` uses the setters; `Cat` and `Dog` call it with `m`
* the JSON body goes through `models.UnmarshalPet`, which selects the subtype
* without a JSON body, `--pet.petType Dog` creates the subtype, then the base type flags fill it

Proof of concept on the playground's polymorphism preset, generated code patched by hand, `--dry-run`:

| Flags | Payload |
|---|---|
| `--pet '{"petType":"Cat","name":"Tom","huntingSkill":"lazy"}'` | the same object |
| the same, plus `--pet.name Felix` | `name` is `Felix` |
| `--pet.petType Dog --pet.name Rex` | `{"packSize":null,"name":"Rex","petType":"Dog"}` |
| `--pet.petType Bird` | error: `invalid petType value: "Bird"` |
| `--pet.name Rex` | dropped without a message: must be an error |

### Naming of the generated code (to study)

All the cli code lives in one package. Functions get flat names, built by appending group, operation, parameter, model and
property names. Two names clash as soon as words, or parts of words, repeat. The code is also painful to read:
`retrieveOperationOperationsGetMailLabelsParamLimitFlag`.

Desired outcome:

* no name clashes, or far fewer
* more readable names: short, with the context given by the package or the type

Clashes seen with PR #3664 (2026-12-27):

| Spec | Clash | Status |
|---|---|---|
| `getMail` + `labels`, `getMailLabels` (#3660) | `registerOperation…GetMailLabelsParamFlags` | fixed by a separator, PR #3664 merged |
| `getMail` + `paramX`, `getMailParam` + `x` | same function, with `Param` as the separator | accepted for now, unlikely |
| group `mail` + `labelsGet`, group `mailLabels` + `get` | `makeOperationMailLabelsGetCmd`, `runOperationMailLabelsGet` | open |
| parameter `id` in `path` and in `query` (#3669) | functions; once these are renamed, panic at startup: `flag redefined: id` | open |

Possibilities to study:

* **A — internal packages**, e.g. `cli/internal/mail`: the package replaces the group in the names. To check: granularity
  (group or operation), import aliases (#3661 is an alias defect), where shared code goes (models, `dryRun`, `debug`)
* **B — wrapper types**, one per operation and per model, with methods: the type replaces the operation in the names. To
  check: clashes between type names in a single package, and between methods
* **C — both**: a package per group, a type per operation

Flag names are a separate question: users type them, so neither packages nor types help. `--id` declared twice needs its own
rule, e.g. `--path.id` and `--query.id` only when names clash. Existing flag names should not change without a reason.

### Limits (documented, v2)

* Subtype fields of a base type body (`huntingSkill`) have no flag: use JSON. Two subtypes may declare the same name.
* Arrays and maps of a base type: unsupported, as every array or map of objects in the cli today.

## Trajectory

0. 🔍 First, rethink `generate cli` as a whole: what it should support, and how it is tested. The steps below may change
   * 🔍 Naming: compare A, B and C on the same generated operation, then choose
1. 📝 Base type and subtypes: causes 1, 2
2. 📝 Body parameter: cause 3
3. 📝 Property of a base type: cause 4
4. 📝 Tests [🏁] and docs [📚]
5. 🔍 Cli defects outside polymorphism (D20), separate commits

## Actions

1. 📝 `schema.gotmpl`: base type functions on the interface, with setters. A subtype registers no discriminator flag: its
   value is fixed and the setter does nothing
2. 📝 `operation.gotmpl`: `UnmarshalPet` body, `--pet.petType` selects the subtype, error when a field flag comes without it
3. 📝 Property of a base type: ignored with a "not supported" comment, like arrays today (question 1)
4. 📝 Tests: build the cli of the polymorphism preset and of 3 or 4 specs of the sweep; run the 5 cases above; drop the "known
   broken" entry of `TestPresetsBuild`. Rerun the sweep. Regen-diff: no change for specs without a discriminator
5. 📝 Docs: what the cli supports for a discriminator
6. 🔍 D20, after a look at each cause

## Achievements

* ✅ Diagnosis, sweep, proof of concept (2026-12-11)

## Appendix: open questions, for when we resume

* **Q1 — property of a base type** (`owner.pet`). (a) skip it with a comment; it can still be set through the JSON of the body.
  (b) a JSON string flag, `--owner.pet '{…}'`. Proposal: (a).
* **Q2 — D20.** Not in v0.38.0 (Fred, 2026-12-11). Part of the rethink.
* **Q3 — naming of the generated code.** (a) internal packages, (b) wrapper types, (c) both. No choice yet (2026-12-27).
* **Q4 — flags of two parameters with the same name.** Qualify by location only on a clash, or another rule?
