# Brief: rewrite one model page of the go-swagger doc site

You rewrite **one** page under
`/home/fred/src/github.com/go-swagger/go-swagger/.worktrees/doc-new-doc-site/docs/doc-site/use-cases/codegen/models/`.
The page holds text moved verbatim from an old monolith (`schemas.md`). That text has never been checked, and the
first page we audited (`nullability.md`) had two false claims in 60 lines. Expect more.

**Read `nullability.md` in that folder first.** It is the approved pattern. Match its shape, voice and density.

Edit only your own page. Do not touch other pages, the plan, git, or the hugo config. Do not commit. Do not run hugo.

## The page contract

1. **Start from a question.** Sections answer things a reader wants to do ("Keep extra properties"), not keyword
   names ("additionalProperties").
2. **Spec in, Go out, knob.** Each topic shows a YAML spec fragment, names the Go the generator emits (in prose or a
   table: `*int64`, `[]*Person`, `map[string]strfmt.Date`), and the flag or `x-*` extension that changes it. When a
   behaviour has both a flag and an extension, show both together.
3. **One line per keyword.** Never explain what a JSON Schema keyword means. One line, and a link to the JSON Schema
   draft 4 or Swagger 2.0 spec if needed.
4. **The grep test.** A paragraph that names no Go type, no flag and no `x-*` extension belongs in the JSON Schema
   spec. Cut it.
5. **Coverage lives in one page.** Only `json-schema-support.md` discusses what is and is not supported.
6. **Stop at the second "it depends".** Link to an examples guide or a GitHub issue instead.
7. **Budget.** About 800 words of prose, not counting code and tables. Shorter is fine.
8. **Every claim is generated.** Each statement about generated code comes from running the generator on a fragment
   from your page — never from the old text, never from reading `generator/` source. If you cannot verify a claim
   cheaply, drop it. If a shape is inconsistent or broken, say so plainly and say the fix waits for v2. Do not paper
   over it.

## Code examples

* **YAML fragments only.** Do not paste generated Go into the page; the Go output gets fed in later by a tool.
  A two- or three-line hand-written usage snippet (calling a generated function) is fine.
* Every fragment starts at the top-level key `definitions:` and is complete on its own (define every `$ref` target
  inside the fragment).
* Put a marker on the line right before each fragment's fence:
  `<!-- example: models/<page>/<short-id> -->` — e.g. `<!-- example: models/tags/custom-tag -->`. IDs are unique.
* Keep fragments small: one to three definitions, only the properties the point needs. YAML comments to label
  properties are welcome (see `nullability.md`).

## The harness

Scratch dir: `S=/home/fred/tmp/claude-1000/-home-fred-src-github-com-go-swagger-go-swagger/2eb08691-2826-4d18-b846-2c8dca533cf9/scratchpad`

* `$S/swagger` — go-swagger built from this worktree. Use it, not `swagger` from `$PATH`.
* `$S/audit/extract.py <dir>` — run from `$S/audit`; writes each marked fragment under `<dir>` to
  `examples/<id with / replaced by _>.yaml`. Point it at a directory holding only your page to avoid clobbering others:
  e.g. `mkdir -p $S/audit/pages/<page> && cp <your page> $S/audit/pages/<page>/` then extract from there.
* `$S/audit/gen.sh <fragment.yaml> [extra generate-model flags]` — run from `$S/audit`; wraps the fragment in a
  `swagger`/`info`/`paths` header, runs `swagger generate model`, and **compiles** the result. Output lands in
  `$S/audit/out/<fragment name><$SUFFIX>/models/`. Set `SUFFIX=-something` to keep runs with different flags apart.
  Example: `SUFFIX=-strict ./gen.sh examples/models_extensible_basic.yaml --strict-additional-properties`
* For runtime claims (what `Validate` accepts, what `json.Marshal` writes, whether extra properties survive a
  round-trip), add a `cmd/rt/main.go` in the output module and run it with
  `cd out/<name> && GOFLAGS=-mod=mod GOPROXY=off go run ./cmd/rt`. The module is `example.com/doc`, models import as
  `example.com/doc/models`. See `$S/audit/out/null3/cmd/rt/main.go` for a working example.
* You may write your own wrapper script next to `gen.sh` (name it after your page) if you need something it cannot do,
  e.g. a local package for `x-go-type`. Do not edit `gen.sh` or `extract.py`: other agents use them concurrently.
* Standard-library types (`time.Time`, `encoding/json.RawMessage`) compile with no extra setup.

Output directories are named after fragment IDs, so use IDs starting with your page name to stay out of other agents'
way.

## Links

* Relative `.md` links. Sibling pages: `nullability.md`, `mapping.md`, `external-types.md`, `tags.md`,
  `polymorphism.md`, `extensible.md`, `validation.md`, `json-schema-support.md`, `_index.md`.
* The nullability map section is `nullability.md#maps-a-known-inconsistency`; the omitempty section is
  `nullability.md#zero-values-and-omitempty`.
* CLI flag reference: `../../../usage/reference/model_options.md`, `../../../usage/reference/codegen_options.md`,
  `../../../usage/generate_model.md`.
* Examples site: `https://goswagger.io/examples/guides/...` (sources in `~/src/github.com/go-swagger/examples/docs/doc-site`).
  Runtime site: `https://go-openapi.github.io/runtime/`.
* **Never** link or mention anything under `.claude/` — those are private notes.
* Keep reference-style link definitions at the bottom of the page if you use them; drop the ones you no longer use.

## Voice

The standard is Gowers, *Plain Words*: be short, be simple, be human.

* Subject, verb, object. "The generator adds a `String()` method", not "A `String()` method is what the generator
  adds". Never `X is what Y does`, `What Y does is X`, `X is where Y...`.
* Name the thing: the flag, the extension, the Go type, the issue number. A sentence the reader cannot grep has failed.
* Plain verbs: add, drop, keep, reject, return, skip. Not "surface", "leverage", "honor", "reach for".
* No "rather than" unless it is a real substitution (then say "instead of"). No closing maxims, no comparative
  closers ("...which matters more than speed"). If a sentence sounds quotable, rewrite it until it merely sounds true.
* Address the reader when giving advice: "Use `--struct-tags` to add a `yaml` tag."
* No "As of v0.15" hedges: state what the current generator does.
* Frontmatter: keep `title`, `weight`, `description`. You may retitle the page if a question-shaped title reads
  better; keep the file name.
* Wrap prose at ~120 characters.

## Report back

When done, reply with (short, plain):

1. Words of prose (rough) and line count of the page.
2. Claims from the old text you **dropped or corrected**, each with what the generator actually did.
3. Behaviour you found that no page documented before.
4. Shapes that do not compile or misbehave (with the fragment ID).
5. FAQ entries you folded in, and anything you could not verify and left out.
6. Anything another page should link to or cover instead of yours.
