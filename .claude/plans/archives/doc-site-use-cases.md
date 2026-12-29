> [!NOTE]
> Archived 2026-12-08: the open items were written up on `doc/leftovers` (merged); see [doc-polish.md](doc-polish.md)
> Trajectory 5.
> Last revision: 2026-12-06 (rev. 6 — model pages re-checked against the current generator; `null` array items
> added to `nullability.md`; harness made portable)

# Doc site: the "use cases" section

## Summary

The CLI section (`usage/`) documents every command, with explanations and examples. The "use cases" section
(`use-cases/`) was the old material moved into new folders: 10 of its 28 pages were empty, 4 carried stale `--help`
dumps with merge-conflict markers, and 37% of its lines sat in one page, `schemas.md`.

This plan gives the section one job: start from what the reader wants to do, and send them to the command, the knob
and the Go code that comes out. A command that does one thing needs no use case: its `usage/` page is enough. That
rule removed the whole transform section.

The rule that keeps the model pages from becoming a JSON Schema encyclopedia is in
[Appendix B](#appendix-b--the-page-contract): every page shows spec in, Go out, and the knob. Nothing else.

Status: the model section is done — 8 pages, 58 marked fragments, every claim generated and compiled. The audit found
~29 generator defects ([Appendix F](#appendix-f--generator-defects-found-by-the-audit)); the pages describe them, and
fixing them is out of scope here. Server, client, docgen and customization pages are next.

## Context

Related plan: [archives/doc-site-restructure.md](doc-site-restructure.md) (rev. 4, 2026-08-04). That plan predates the
`usage/` + `use-cases/` split. This one replaces its Trajectory 2.5, 2.6, 3.3 and 6 for the use-cases part.
The charter, the alias map and the snippet port stay there.

### Who owns what

| Section | Organized by | Answers |
|---|---|---|
| `usage/` | command | "what does this command or flag do, and when do I use it?" — help, explanations, examples |
| `use-cases/` | goal | "I want to X": the goal spans several commands or knobs, or needs the Go output explained |
| examples site | concern | "show me a whole project that does X" — 20+ guides, runnable |
| runtime site | package | middleware, auth, content types, doc UI, untyped server |
| codescan site | annotation | spec generation from Go source |

### Code examples

Pages carry the **YAML spec fragment only**. The Go output gets fed in later.

* Each fragment starts at `definitions:`, so a script can prepend a fixed `swagger`/`info`/`paths` header and run
  `swagger generate model` on it.
* An invisible marker sits right before each fragment: `<!-- example: models/nullability/defaults -->`. The Go pane
  goes right after the fence. `grep -rn '<!-- example:'` finds all 58.
* The prose names the Go type that comes out (`*int64`, `[]*Person`), so a page reads correctly without the Go pane.
* 13 fragments need special handling by whatever produces the Go panes: see
  [Appendix G](#appendix-g--fragments-that-need-special-handling).
* The audit scripts are kept in [doc-site-use-cases-harness/](doc-site-use-cases-harness/): `extract.py`, `gen.sh`,
  `runall.sh`, `runs.txt` (the flag variants), stub packages, and `BRIEF.md`, the brief the page agents worked from
  (its paths are stale). To compare two generators, build them as `$BIN/swagger-old` and `$BIN/swagger-new`, run
  `AUDIT=<scratch> BIN=<dir> runall.sh old new`, then `diff -r $AUDIT/out-old $AUDIT/out-new -x '*.log'`.
  Producing Go panes needs only the generate step, not the round-trips.

## Trajectory

1. ✅ **Hygiene** [📚] — see [Achievements](#achievements).

2. ✅ **Landing pages** [📚] — see [Achievements](#achievements).

3. ✅ **Model pages** [📚] — see [Achievements](#achievements).

4. 📝 **Server and client pages** [📚]

   1. 📝 `server/server.md` — keep the walkthrough, drop the runtime internals (`BindRequest`, `Authenticator`
      interfaces) in favour of a link to the runtime site. Move the ReDoc/SwaggerUI section to `docgen/`.
   2. 📝 `server/server-configuration.md` — still empty. Fill it: generated server flags and env vars, TLS,
      `--flag-strategy`, `--compatibility-mode`, adding your own flags (two `faq_server.md` entries).
   3. 📝 Rename `stuff-server.md` → `handlers.md` (with alias). Fold "access the API struct in a handler" and
      "two specs in one server" from the FAQ.
   4. 📝 `client/client.md`, `client/cli.md` — fold the two `faq_client.md` entries.

5. 📝 **Generated code and regeneration** [📚]

   1. 📝 `codegen/generated-code.md` — which files come out, which are yours (`configure_*.go`, `skip_exists`),
      how to regenerate (`--regenerate-configureapi`, `--skip-*`, `--existing-models`, `--with-go-run` for
      `go:generate`).

6. 📝 **Customization ladder** [📚]

   1. 📝 `customization/_index.md` — still a bare `# Customize` heading. Options ordered by effort: flags → config
      file → `x-go-*` extensions → template overrides (`-T`) → `layout:` in the config file → contributed templates
      (`--template`) → template plugins (`-p`). One paragraph and one link per rung.

7. ✅ **docgen** [📚]

   1. 📝 `docgen/_index.md` — three ways to publish docs: `swagger serve`, the built-in `/docs` on a generated server,
      `generate markdown`. It spans two commands and the generated server, so it stays a use case. Takes the ReDoc
      section from `server.md` and `faq_documenting.md`.

## Actions

### Now

1. 📝 **Read the 8 model pages** on the dev server. Sizes: `validation` 333 lines, `mapping` 310, `external-types`
   286, `tags` 259, `nullability` 250, `extensible` 227, `json-schema-support` 220, `polymorphism` 189.
2. ✅ **`validate/` ruled** — stubs dropped, see ❓10 in [Appendix E](#appendix-e--open-calls).
3. 📝 **Commit** — suggested as two commits: hygiene + link check, then landing pages + model section +
   `model_options.md` corrections + transform removal.

### Next

4. ✅ **docgen** (Trajectory 7).
5. 📝 **Server and client pages** (Trajectory 4) — audit them the same way, with a `paths:` variant of the fragment
   wrapper and generation only.

### Later

6. 📝 Generated-code tour, customization ladder (Trajectory 5–6).
7. 🔍 **Feed the Go panes** — generate golden Go per marked fragment and render it next to the YAML (snippet
   mechanism once `go.work` lands, [doc-polish.md](doc-polish.md) Appendix A). The marker needs a way to carry flags and expected
   failures ([Appendix G](#appendix-g--fragments-that-need-special-handling)).
8. 📝 Outside this section, found by the audit:
   - Examples site, `guides/customizing-codegen/external-types.md`: says an external type needs only `Validatable`
     (it also needs `ContextValidatable` when referenced from a definition), and links the dead
     `/use/models/schemas/#external-types` anchor.
   - FAQ: 5 entries now folded into model pages (`faq_model` "Non-required or nullable property?", "Custom
     validation", "How to validate dates and times?"; `faq_swagger` "Default vs required", "type string, format int64").
     Remove or link them — doc-polish plan's call.
   - `model_options.md`: the strict-additional-properties example YAML declares `type: integer` twice on `b` and its Go
     output shows a `c` field the YAML does not have. The `--with-model-enum-ci` note: verified and rewritten
     on `doc/flags` (`a0109efe2`).

## Achievements

### 1. Hygiene ✅ ⭐⭐

1. ✅ 4 stale `--help` dumps with `<<<<<<<` markers removed from `server.md`, `client.md`, `cli.md`, `model.md`;
   each now links to its `usage/` page.
2. ✅ 8 broken links in `use-cases/` fixed, plus 7 links from `usage/` and `install/` into `use-cases/`.
3. ✅ `specgen/_index.md`: 3 `[xyz]` placeholders replaced with the codescan getting-started pages; the flag list
   removed; "swag, swaggo" → one link to `swaggo/swag`.
4. ✅ `params.link.errorlevel` and `params.image.errorlevel` set to `warning` in `hugo.yaml`. `use-cases/` and
   `usage/reference/` build with zero warnings. The rest of the site has 27, in `faq/`, `project/` and `usage/`
   (plus 93 anchors in the generated `petstore.md`) — doc-polish Trajectory 3.1.

### 2. Landing pages ✅ ⭐⭐

1. ✅ `use-cases/_index.md` — five situations ("I write the spec, then build the server", "I call someone else's API",
   …), each with its pages in reading order, then the cards. `diff`, `flatten` and `validate` steps link to `usage/`.
2. ✅ `codegen/_index.md` — what to build → the command → the page to read.

### 3. Model pages ✅ ⭐⭐⭐

`schemas.md` (1,347 lines, never audited) → 8 pages, each rewritten from scratch against the page contract. 57 marked
fragments; a final re-run of all 57 gave 44 clean builds and 13 failures, each one the failure its page describes.
Every runtime claim (`null`, required, defaults, round-trips, `Validate` output) was checked with a `json.Unmarshal` +
`Validate` program. `nullability.md` by hand, the other seven by one subagent each from a shared brief, then reviewed
and cross-linked.

| Page | Headline corrections to the old text |
|---|---|
| `nullability.md` | `minimum: 0` on a definition gives no pointer; `x-nullable: false` beside a `$ref` does nothing; defaults are never filled in |
| `mapping.md` | `$ref` to an object is an embedding struct, not an alias; reverse-generating a spec from models is lossy; `type: file` is rejected in definitions |
| `external-types.md` | needs `ContextValidate` too; external types are values by default; they do work inside discriminated types |
| `tags.md` | `--struct-tags yaml,db` is one tag named `yaml,db`; example/description tag values were wrong; `--keep-spec-order` works on JSON |
| `polymorphism.md` | `x-class` does set the discriminator value; the "unused" unexported base struct is returned by the factory |
| `extensible.md` | map field is named after the definition, tagged `json:"-"`; `additionalItems` still needs `--skip-validation` |
| `validation.md` | `Validate` keeps one error per property, one element per array, one error per nested model; FAQ #1501's "default overrides required" is false |
| `json-schema-support.md` | `type: null` and multi-types pass `swagger validate`; `example` does reach the doc comment; one 34-row table instead of two lists |

4. ✅ `models/_index.md` — the "models only" use case, and the extension table, with a page and anchor per row.
5. ✅ `usage/reference/model_options.md` — 3 flag descriptions corrected from audit evidence:
   `--strict-additional-properties` (acts on `false` or absent, via `json.Unmarshal`), `--keep-spec-order` (works on
   JSON; fails on a remote `$ref`), `--rooted-error-path` (top-level array checks only, not maps).

### 4. Transform section removed ✅

1. ✅ `use-cases/transform/` deleted: 5 empty stubs, `reference/transform/_index.md` (flatten/expand/mixin notes) and
   `reference/transform/diff.md` (the SDD/PACT essay, added with the `diff` command in #1961, 2019). The `usage/` pages
   for `diff`, `expand`, `flatten` and `mixin` cover the commands.
2. ⚠️ No aliases yet for the two pre-revamp paths `/reference/transform/` and `/reference/transform/diff/`. Their
   natural targets, `usage/flatten.md` and `usage/diff.md`, are generated by `swagger doc`: `cmd/swagger/doc.go`
   writes the frontmatter, so an `aliases:` line added by hand is lost on the next run. Every `usage/` page has this
   problem, so it belongs to the restructure plan's alias map (Trajectory 4): either `doc.go` learns to emit aliases,
   or aliases live somewhere it does not overwrite.
3. Facts in the deleted notes that no `usage/` page has: `swagger expand` leaves circular `$ref`s in place, and name
   conflicts during flattening get an `OAIGen` suffix. Add them to `usage/flatten.md` / `usage/expand.md` if wanted.

### 5. Re-check against the current generator ✅ ⭐⭐

2026-12-06. The pages were audited with `0712bc5f9` (September). Master has since merged #3530, #3545, #3546 and
#3550 (naming via `codegen/mangling`). All fragments and the 11 flag variants were generated with both binaries
and diffed.

1. ✅ Same build results on both: 61 of 68 runs build, the 7 failures are the ones Appendix G lists.
2. ✅ No field name or Go type changed. Differences: doc comments on untitled fields (`// id` → `// ID`,
   `// home url` → `// home URL`), marshaller locals (`aO0` → `ao0`), import grouping. No page quotes any of them.
3. ✅ #3530 (fixes #2382): `Validate` now rejects a `null` element in an array of objects with
   `members.1 in body is required`. `x-nullable: true` beside the `$ref` under `items` accepts it; the `allOf`
   wrapper does not (it creates `GroupGuestsItems0` and still rejects `null`). New section in `nullability.md`,
   fragment `models/nullability/null-items`. F11 and F17 are unchanged.

### ⛔ Won't do

1. ⛔ **Vendor-extension reference page.** What each extension does is decided in `generator/types.go`; writing it
   down means a step-by-step account of the type resolver, and we will not reverse-engineer it from source.
2. ⛔ **`init spec` use case.** A small CLI utility; `usage/init_spec.md` covers it.
3. ⛔ **Transform use cases** (`bundle`, `merge`, `breaking-changes`). Single commands; their `usage/` pages are enough.
   The SDD essay is dropped with them.
4. ⛔ **Fixing Appendix F while writing docs.** The pages describe each defect to readers; fixes are separate work.
5. ⛔ **Round-trip harness for the docs.** Premature with this many known defects. Generation (for the Go panes) is
   all the docs need.

---

## Appendix A — target page map

| Page | Source | Status |
|---|---|---|
| `_index.md` | new | ✅ |
| `codegen/_index.md` | new (replaces bullet list) | ✅ |
| `codegen/requirements.md` | keep | ✅ |
| `codegen/generated-code.md` | new | 📝 |
| `codegen/server/server.md` | trim | ⏳ dump removed |
| `codegen/server/handlers.md` | `stuff-server.md` + FAQ | 📝 |
| `codegen/server/server-configuration.md` | empty → fill | 📝 |
| `codegen/client/client.md` | trim | ⏳ dump removed |
| `codegen/client/cli.md` | trim | ⏳ dump removed |
| `codegen/models/_index.md` | `_index.md` + `model.md` | ✅ |
| `codegen/models/{nullability,mapping,external-types,tags,polymorphism,extensible,validation,json-schema-support}.md` | `schemas.md` + FAQ, rewritten | ✅ |
| `codegen/customization/_index.md` | empty → ladder | 📝 |
| `codegen/customization/middleware.md` | keep | ✅ |
| `codegen/customization/templates/*` (3) | keep | ✅ |
| `specgen/_index.md` | fix links, drop flag list | ✅ |
| `docgen/_index.md` | `server.md` + `faq_documenting.md` | ✅ |
| `validate/{_index,validate}.md` | 2 empty stubs | ⛔ deleted; content in `usage/validate_include.md` |
| `transform/**` | — | ⛔ deleted |

## Appendix B — the page contract

1. **Start from a question.** Every page title is a thing the reader wants: "Use your own Go types", not
   "External types". Pick questions from the issue tracker and the FAQ, not from the list of schema keywords.
2. **Spec in, Go out, knob.** Each topic shows the spec fragment, names the Go the generator emits, and the flag or
   `x-*` extension that changes it. When a knob has two faces (flag and extension), show both on the same page.
3. **One line per keyword.** Do not explain what `allOf` or `additionalProperties` means. Give one line and link to the
   JSON Schema draft 4 or Swagger 2.0 section.
4. **The grep test.** If a paragraph names no Go type, no flag and no `x-*` extension, it belongs in the JSON Schema
   spec. Cut it.
5. **One coverage page.** Only `json-schema-support.md` discusses what is and is not supported. Other pages link to it.
6. **Stop at the second "it depends".** When an answer branches twice, link to an examples guide or an issue.
7. **Budget.** About 800 words of prose per page, not counting code and tables.
8. **Every claim is generated.** Each statement about the Go output comes from running the generator on a marked
   fragment, never from the old text or from reading `generator/`. If a shape is inconsistent, say so and point at
   v2 — do not paper over it.
9. **No use case for a single command.** If the goal is one command, its `usage/` page is the answer.

## Appendix C — FAQ entries to fold

| FAQ entry | Destination | Status |
|---|---|---|
| `faq_model` Non-required or nullable property? | `models/nullability.md` | ✅ |
| `faq_model` Custom validation | `models/validation.md` | ✅ |
| `faq_swagger` Default vs required | `models/validation.md` | ✅ |
| `faq_swagger` type string, format int64 not respected | `models/mapping.md` | ✅ |
| `faq_model` How to validate dates and times? | `models/mapping.md` | ✅ |
| `faq_model` Different objects returned based on query parameters | not polymorphism (no `discriminator`) — server/response docs | 📝 |
| `faq_model` Accessing the Default return value | `client/client.md` | 📝 |
| `faq_server` Dependencies required by the generated server | `requirements.md` (already there — drop) | 📝 |
| `faq_server` How to add custom flags? / glog flag sets | `server/server-configuration.md` | 📝 |
| `faq_server` Two or more specs from one server | `server/handlers.md` | 📝 |
| `faq_server` Access API struct inside handler | `server/handlers.md` | 📝 |
| `faq_server` Support streaming responses | `server/handlers.md` (next to `x-go-server-streaming`) | 📝 |
| `faq_server` OAuth does not redirect | route: examples `guides/authentication/oauth2-access-code.md` | 📝 |
| `faq_client` Dynamic client / User-Agent | `client/client.md` | 📝 |
| `faq_documenting` (all 5) | `docgen/_index.md`, UI internals routed to runtime `standalone/doc-ui.md` | ✅ questions kept, answers rewritten against a running server, links fixed |
| `faq_swagger` Duplicate operationId, mixin anchors / mixin order | stay in the FAQ, or move to `usage/` — doc-polish plan's call | ⛔ here |

## Appendix D — measurements

### Before (rev. 1, at `0712bc5f9`)

| Page | Lines | Note |
|---|---|---|
| `codegen/models/schemas.md` | 1,347 | 37% of the section |
| `codegen/server/server.md` | 582 | 82 lines were a stale help dump |
| `codegen/client/client.md` | 349 | 81 lines were a stale help dump |
| `transform/reference/transform/diff.md` | 167 | SDD essay — deleted |
| `codegen/server/stuff-server.md` | 156 | |
| `transform/reference/transform/_index.md` | 155 | deleted |
| `codegen/customization/middleware.md` | 141 | |
| `specgen/_index.md` | 126 | 3 placeholder links |
| `codegen/customization/templates/template_layout.md` | 125 | |
| `codegen/client/cli.md` | 115 | mostly a stale help dump |
| everything else (18 files) | 367 | 10 of them empty |

### Audit setup

`swagger` built from this worktree (`v0.36.7-0.20260911153428-0712bc5f9d31`). Each fragment wrapped in a minimal spec,
generated with `swagger generate model`, compiled in a module that reuses the worktree's `go.mod`/`go.sum`, and — for
runtime claims — exercised with a small `cmd/rt` program.

## Appendix E — open calls

Settled:

1. ✅ Split `schemas.md`.
2. ✅ Code examples — YAML fragments now, Go output fed in later.
3. ⛔ Extension reference page.
4. ✅ Separate plan.
5. ✅ Nullability shape approved as the pattern. Nullability stays a topic of its own.
6. ⛔ `init spec` — no use case.
7. ⛔ Round-trip harness — premature.
8. ⛔ Transform use cases, SDD essay included.
9. ⛔ Appendix F triage — not while writing docs.

10. ⛔ `validate/` stubs dropped (one command, Appendix B.9). Instead, `usage/validate_include.md` gained "What
    swagger validate checks", and go-openapi/validate gained `docs/SPEC_VALIDATION.md` (branch `doc/spec-rules`):
    every check probed with a small spec, its message, level and trigger, the Swagger 2.0 MUST/SHOULD map, and known
    defects. `doc.go` rewritten to match. The 2018 `doc/validate` branch (`2.0.md`, `must.md`, …) is superseded.

## Appendix F — generator defects found by the audit

A record, not a backlog for this plan. Every item is reproduced by a fragment (page ID) or a scratch probe, and every
one is described on its page.

### Does not compile

| # | Shape | Where |
|---|---|---|
| F1 | `x-go-name` on a definition with an `enum`: constants use the undeclared original name | `mapping.md` |
| F2 | `x-go-name` on an `additionalProperties` schema: marshallers keep the old field name | `extensible/rename` |
| F3 | integer `maximum`/`minimum` beyond `int64` (`1e+20` as `int64` constant) | `json-schema-support/big-integer` |
| F4 | `integer` discriminator: `cannot use "dog" as int64` | `polymorphism.md` (probe) |
| F5 | base types in an array alias, `[][]Pet`, a map of arrays, a tuple position (`codegen-quirks.md` group A) | `polymorphism.md`, `extensible/base-types` |
| F6 | `--with-expand` on a spec where objects hold base types | `polymorphism.md` |
| F7 | required `$ref` to an external `kind: interface` still calls `Validate` | `external-types.md` |
| F8 | two external packages with the same last segment: only one imported | `external-types.md` |
| F36 | `enum` on `type: string, format: date-time` (any value): `invalid constant type` — the enum constants are declared for a struct type. Found while fixing F9 | scratch probe |

### Panics

F9–F12 and F37 fixed on branch `fix/codegen-panics` (worktree `.worktrees/fix/codegen-panics`, 2026-12-06).
Runtime fixtures in `testdata/bugs/runtime-panics/`, run by `TestGenerateAndTest`; each test fails without its fix.
Regeneration of `testdata/codegen` + `testdata/bugs/1487` (57 specs) against `origin/master`: same generation status
for every spec, one changed file (the `nil` guard in `todolist.discriminators.yml`'s `kennel.go`).

| # | Shape | Where |
|---|---|---|
| F9 ✅ | `enum` value that does not match `type`: models package panics in `init()`; `swagger validate` passes it. Now the generator rejects it (`checkEnum` in `generator/enum.go`, called from `makeGenSchema` unless the type is `any`): wrong JSON type, fraction in an integer, value out of the range of `format` (`int8` … `uint32`, `float`). Fixture `bugs/1487/fixture-itching.yaml` had string values in an object enum (its code panicked): now real objects | `json-schema-support/enum-mismatch` |
| F10 ✅ | embedded external type with `hints.nullable: true`: marshal/unmarshal panic on zero value. Now `schemaembedded.gotmpl` adds nil-safe `MarshalJSON`/`UnmarshalJSON` and guards `Validate`. Other promoted methods (`String`) still dereference the pointer: documented | `external-types.md` |
| F11 ✅ | `Validate` on a base-type array with a `nil` element set through `SetPets`. Now `pets.1 in body is required`, or skipped with `x-nullable: true` on the items, as #3530 does for ordinary objects. A `null` element never decodes (`petType in body is required`) | `polymorphism.md` |
| F12 ✅ | `x-go-json-string` + `--struct-tags yaml`: `,string` copied to the yaml tag, `yaml.Marshal` panics. Now `PrintTags` copies the json tag without `,string` | `tags/json-string` |
| F37 ✅ | found while fixing F9: a generated CLI panics on shell completion of any non-string enum flag (`json.Unmarshal` of `[1,2]` into `[]string`). Now `cli/registerflag.gotmpl` renders the values as string literals | scratch probe |

### Compiles, wrong at runtime

| # | Shape | Where |
|---|---|---|
| F13 | parent `Validate` keeps only the first error of a nested model (`errors.As` matches `*Validation` before `*CompositeError`) | `validation/order` |
| F14 | discriminator value = base type's own name → factory returns unexported struct, properties lost | `polymorphism/base` |
| F15 | maps of a base type (and `[]map[string]Pet`) marshal but do not unmarshal | `polymorphism.md` |
| F16 | empty base-type array decodes to `nil`: required fails, marshals as `null` | `polymorphism/container` |
| F17 | tuple `null` element decodes to a pointer to zero, passes required | `extensible/tuple` |
| F18 | `x-go-json-string` on a string: value encoded twice | `tags/json-string` |
| F19 | map element pointer: `map[string]T` vs `map[string]*T` for the same schema (v2, `codegen-quirks.md` B1) | `nullability/maps` |

### Silent or surprising

| # | Shape | Where |
|---|---|---|
| F20 | `--struct-tags yaml,db` is one tag named `yaml,db` | `tags.md` |
| F21 | `x-go-custom-tag` repeating a generated key → duplicate keys, first wins, `go vet` silent | `tags/custom-tag` |
| F22 | `--keep-spec-order` + remote `$ref` → JSON pointer error | `tags.md` |
| F23 | `x-go-enum-ci: false` does not opt out of `--with-model-enum-ci` | `validation/enum-ci` |
| F24 | `example`/`description` tags fall back to `name,omitempty` when the spec has none | `tags/example` |
| F25 | `xml`: `wrapped`, items' `name`, `namespace`, `prefix`, definition `name` ignored | `tags/xml` |
| F26 | `format: cidr` is a strfmt format but maps to plain `string` | `mapping/formats` |
| F27 | `type: [string, integer]` narrowed to the first type with only a log warning | `json-schema-support/multi-type` |
| F28 | `minProperties`/`maxProperties` open the object (extra `map[string]any` field) | `json-schema-support.md` |
| F29 | base-type interfaces carry a stray template comment with a typo ("shoud") | `polymorphism` output |

### Found while writing `docgen/` (2026-12-06)

F30 and F34 are fixed on branch `fix/markdown-regressions` (worktree `.worktrees/fix/markdown-regressions`,
2026-12-06), with regression tests in `generator/markdown_test.go` and `generator/internal/specs/query_test.go`.
`usage/markdown/petstore.md` is regenerated from the fixed binary.

Planned feature (parked): a Hugo flavour for `swagger generate markdown`.

- **Problem:** `docs.gotmpl` marks anchors with an inline `<span id="add-pet"></span>` in each heading, and links to
  them as `[add pet](#add-pet)`. Hugo checks `#fragment` links against heading IDs only, so the build of
  `usage/markdown/petstore.md` emits 93 `heading ID "..." not found` warnings. The links work in a browser.
- **Feature:** an option (flag or template variant) that renders Hugo-ready markdown:
  - heading attributes `### Add a new pet to the store {#add-pet}` in place of the `<span id>`;
  - front matter (`title`, `description`, `weight`) taken from `info`;
  - no raw HTML, so the output builds without `markup.goldmark.renderer.unsafe`.
- **Acceptance:** `usage/markdown/petstore.md` regenerated with the option builds with no warnings; the default
  output stays byte-identical.

| # | Shape | Where |
|---|---|---|
| F30 ✅ | `generate markdown` drops every operation's "Security Requirements" (9 → 0 on petstore). Cause: #3543, not #3545. Sorting added to `securityRequirements` (now `specs.SecurityRequirements`) wrote `ordered = slices.Grow(result, …)`, so the function always returned `nil`, for operations and for the spec's top-level `security` alike. Server auth unaffected (it uses `Security`, resolved separately) | `usage/markdown/petstore.md` regenerated |
| F31 ✅ | `swagger serve` with ReDoc and `--path X` prints and opens `/docs` (404); the UI is at `/X`. Cause: 2a8cd0317 added `--path` but left the ReDoc URL at `"docs"` | `docgen/_index.md` (note removed) |
| F32 ✅ | `swagger serve --no-ui` prints `serving docs at` with an empty URL. Now prints `serving spec at <url>/swagger.json` | `usage/serve_include.md` |
| F33 ✅ | `swagger serve --flatten` expands (inlines every `$ref`), it does not flatten. Since 2019 (ad85c90fd, #2078). Now a minimal `analysis.Flatten`, as `swagger flatten` | `docgen/_index.md`, `usage/serve_include.md` |
| F35 ✅ | `swagger serve --doc-url` does nothing since f96a5fa1a (embedded Swagger UI): it once opened `<doc-url>?url=<spec>`. Deprecated: the flag logs a warning and is ignored | `usage/serve.md`, `usage/serve_include.md` |
| F34 ✅ | `generate markdown --output`: the `0712bc5f9` binary (September) dropped the leading `/` of an absolute path. On `b5f395a6c` (master) two faults remained. With `--target`, an absolute `--output` was joined under the target (`GenerateMarkdown` joined it unconditionally). Every output name was mangled (`x-old.md` → `x_old.md`), and a path with `{{` broke, because the markdown section passed `--output` in as an inline path template, then through `Mangler.FileName`. Fix: the section's paths are marked literal (`TemplateOpts.literalPaths`) and the renderer writes them as given | scratch probe |

Generated server docs page: Swagger UI by default (`api.UseSwaggerUI()` in `configure_*.go`), at `{basePath}/docs`;
spec at `/swagger.json`, not under `basePath`. Verified by running a generated petstore server.

## Appendix G — fragments that need special handling

For whatever produces the Go panes. The marker today carries only an ID.

| Fragment | Needs |
|---|---|
| `extensible/tuple-extra`, `json-schema-support/rejected`, `json-schema-support/pattern`, `validation/default-required` | `--skip-validation` (the page shows what happens without it too) |
| `extensible/rename`, `extensible/base-types`, `json-schema-support/big-integer` | expected not to compile — show the build error, not Go |
| `json-schema-support/enum-mismatch` | generation fails (since F9 was fixed) — show the generator error |
| `external-types/{definition,property,nullable}`, `validation/custom` | a stub package `example.com/doc/custom` (with `Validate` + `ContextValidate`) |
| `external-types/imports` | stubs `example.com/doc/custom` and `example.com/doc/errors` |
| `external-types/default-package` | a hand-written `models.MyTag` |

Flag variants the pages also describe (same fragment, second run): `nullability/omitempty` with
`--no-default-omit-empty`, `extensible/closed` with `--strict-additional-properties`, `validation/rooted` with
`--rooted-error-path`, `validation/enum-ci` with `--with-model-enum-ci`, `tags/default` with `--struct-tags`,
`tags/order` with `--keep-spec-order`, `tags/example` with `--struct-tags example --struct-tags description`.
