> [!NOTE]
> **Archived 2026-12-13** — done (#3578). Trajectory 6 (remote `$ref`, flatten/expand/mixin) is not started: parked in the release plan, its design stays here.
> Last revision: 2026-12-09 (rev. 21 — merged to master as #3578, `8c8a26fce`; next round (Trajectory 6) is a v0.38.0 candidate)

# go-swagger codegen playground

## Summary

A playground on the doc site: the reader edits a spec, picks options and an action (validate, generate
model|server|client...), and browses the generated files, in the browser, with no install. It is codescan's
playground the other way around: a spec pane, an options panel, an action, and a file browser over the in-memory
filesystem the WASI host provides.

**Objective: show the effect of generation options and of go-swagger's `x-*` extensions.** It does not try to prove
that every spec works: remote `$ref` is off, the spec is a single document, and that is fine. It replaces the planned snippet port: instead of more code
examples or more prose (a wall of docs), the reader runs the generator on the case at hand.

It follows the playgrounds of `go-openapi/codescan` (Go in → spec out) and `go-openapi/go-yaml` (Go in → run). Both
compile a Go command to `wasip1/wasm` and run it in a Web Worker with `@bjorn3/browser_wasi_shim`.

The first probe is good news: `swagger` builds for `wasip1` and `js/wasm` unchanged, and generates a server, models
and a client under wasmtime that build natively.

## Context

### Prior art (distilled 2026-12-08 from the two repos)

| | codescan (`hack/doc-site/genspec-wasi`) | go-yaml (`hack/playground`, `hack/doc-site/playground`) |
|---|---|---|
| Go side | `cmd/genspec-wasi`, headless, `-format=json` envelope | `cmd/yamlplay` + ixgo interpreter (user writes Go) |
| Go changes | new toolchain-free loader (no `go list`); stdlib export data zip | `os.Pipe` → temp file capture; separate module |
| `.wasm` gzip | 3.5–3.7 MB (8.5 with export data) | 5.6 MB (27.8 raw) |
| Front end | Svelte 5, Vite 8, CodeMirror 6; file tree, options panel, diagnostics drawer, Swagger UI tab | cut-down copy of codescan's (`cs-` → `yp-`), tidier Hugo/CI plumbing |
| Hugo | `dist-to-hugo.mjs` → theme `static/playground/` (not committed); shortcode with "not built" box | same |
| CI | pack built in `update-doc.yml` before Hugo; `front-end-test.yml` (Node 22/24) | same, plus a `changed-paths` gate job |
| Sharing | none (won't do: URL too small) | `?example=<id>` only |

Shared lessons: compile once with `compileStreaming` and instantiate per run (a WASI command ends at `proc_exit`); run
in a Worker (the shim's `poll_oneoff` spins); memory, not time, is the limit; Relearn CSS leaks into the app (state every
colour, unlayered `button` rules); fixed entry names in Vite so the shortcode needs no manifest; Node ≥ 20.19, npm 11.
TinyGo is out (`go/types` reflection). The two front ends are copies, not a shared package, and have drifted.

### Feasibility probe on go-swagger (2026-12-08, scratch `pg/`)

- `GOOS=wasip1` and `GOOS=js` builds of `./cmd/swagger` succeed with no change.
- Under wasmtime, `generate model|server|client` on `todolist.simple-fixed.yml` works with `--env HOME=/ --dir .::/`
  and a `go.mod` in the target; the 47 generated files build natively. Without `HOME` (or `GOPATH`),
  `language.defaultGoBaseImportErr` fails before it looks for `go.mod`.
- No `go list`, no `os/exec` on the generation path (only in `generator/internal/gentest`).

| Binary | raw | gzip |
|---|---|---|
| full `swagger` CLI | 44.0 MB | 9.7 MB |
| generator only (`GenerateServer` from a 10-line `main`) | 30.7 MB | 6.8 MB |

| Run (wasmtime, precompiled) | wasm | native |
|---|---|---|
| server, todo spec (6 KB) | 1.53 s, 108 MB | 0.37 s, 59 MB |
| server, instagram spec (28 KB) | 2.87 s, 140 MB | 0.71 s, 78 MB |

Under wasmtime that is about 4× native. V8 is much faster, see below.

### Probes (2026-12-08, scratch `pg/genonly`, `pg/browser`, `pg/tc`)

**Size breakdown** of the generator-only binary (native amd64, text + data, 19.3 MB): stdlib about 52%, of which
`net/http` + `crypto/tls` + `x509` are 19%. They come in through go-openapi itself (`loads`, `swag/loading`,
`errors`, `validate`, `runtime` all import `net/http`). go-swagger + `codegen` about 6%; `validate`, `spec`,
`analysis`, `strfmt`, `swag` about 7%. The config-file stack (viper, go-toml, yaml.v2, mapstructure, cast, pflag,
afero) is about 1.3 MB native, 7%: a build tag or a package split could drop it (~0.5 MB gzip). Verdict: 6.8 MB gzip
is close to the floor without upstream surgery. **Accepted as is** (Fred, 2026-12-08): no build tags to trim it, they
add complexity where there is enough already. `wasm-opt -Oz` not tried (not installed).

**V8 run**: `@bjorn3/browser_wasi_shim` 0.4.2 in Node 26 (same engine as Chrome), in-memory FS, compile once:

| | time | wasm memory |
|---|---|---|
| compile, 30.7 MB module | 67 ms | |
| todo server, first run | 435 ms | 33 MB |
| todo server, next runs | 248–252 ms | 32–33 MB |
| instagram server, 118 files (489 KB) | 675 ms | 37 MB |

4–6× faster than wasmtime: a run can be interactive (debounced, as go-yaml does at 0.7 s). Pass `{debug: false}`
to the shim's `WASI` constructor: it logs every path call otherwise. Still to confirm in a real Chrome tab.

**Type check under wasm**: `pg/tc/probe` — `expgen` (native, `go/packages` + `gcexportdata.Write`) writes one zip entry
per package; `tcheck` (wasip1) embeds the zip, type-checks the generated packages from source and resolves every
other import from the zip only. Todo server + client + models: 38 direct imports, zip 0.42 MB; 8 packages checked,
108 packages materialized from the zip, 0 errors, 135 ms, 14 MB under wasmtime (31 ms native). Non-vacuous: two
planted errors (a constant overflow as in #2755, a type mismatch) come out with the same messages as `go build`.
`tcheck.wasm` alone is 7.9 MB raw; inside the playground command it adds `go/types` (already partly linked) and the
zip.

## Trajectory

1. ✅ **Settle the open calls** — see [Appendix A](#appendix-a--open-calls). All settled (Fred, 2026-12-08).

2. ✅ **Go side: a headless command** [🛠️] — `hack/codegen-playground`, branch `feat/playground`, commit `d128f5137`
   1. ✅ Own module `github.com/go-swagger/go-swagger/hack/codegen-playground`, requires go-swagger v0.36.8;
      `/go.work` and `/go.work.sum` gitignored at the root, the build runs `go work init . ./hack/codegen-playground`.
   2. ✅ `cmd/swaggerplay`: `-action -spec -out -work -module [-- swagger generate flags]`, one JSON envelope
      (`play.Envelope`: action, args, ok, files, diagnostics, build, log, timings). Writes `out/go.mod`
      (`example.com/play`).
      **Design call:** it dispatches to the `cmd/swagger/commands/generate` structs through go-flags, so every
      option panel flag maps to the documented CLI flag with no second copy of the flag→GenOpts mapping. Cost: it
      links codescan (+1.6 MB gzip). Full build with go/types and export data: 39.3 MB raw, **9.1 MB gzip** (vs 6.8
      for the generator alone). ✅ Kept (Fred, 2026-12-08): codescan can be dropped later with a build tag on a few files.
   3. ✅ Diagnostics: validation errors split one per line (`- ` prefix of the generator error), go-flags errors as
      `args`, other errors as `generate`. The standard logger is captured into `log` and restored.
   4. ✅ `--restricted --rooted <spec dir>` always passed. ❗ Correction: `--restricted` only refuses private and
      loopback addresses (an SSRF guard); natively it still fetches public URLs. In the browser no remote `$ref`
      loads anyway: wasip1 has no sockets. Tested with a `$ref` to 127.0.0.1 ("blocked dial to a non-public
      address"). Template plugins: the build for wasip1 succeeds, nothing to do.
      **GOPATH quirk:** the generator stats `$GOPATH/src` before looking for `go.mod` and skips only ENOENT; a
      WASI runtime returns EBADF outside preopens. `swaggerplay` sets `GOPATH` to `<out>/../.gopath` when unset,
      which also removes the need for `HOME`.
   5. ✅ Size: accepted as is, no build tags (Fred, 2026-12-08).
   6. ✅ Type check: `internal/play/typecheck.go`. Generated packages from source, other imports from the zip only.
      An import missing from the zip goes to `build.notChecked`; errors in files importing it (directly or through
      a generated package) are dropped. `cmd/genexports` generates each preset with model/server/client/cli, collects
      imports, adds a baseline list (runtime/middleware/security/flagext/yamlpc, cobra, viper, netutil…), writes 46
      packages, 0.52 MB. Embedded with the `exportdata` build tag (zip gitignored, rebuilt at doc-build time).
      Under wasmtime: generation ~1.5 s, type check 15–110 ms, all Go actions build on the todo preset.
   7. ✅ wazero: works (Fred doubted it). Compile 10 s, server 4.6 s. `cmd/swaggerplay/wasm_test.go` builds the wasm
      and runs validate + server, asserting the type check when the zip exists; skipped under `-short`. ~20 s.
3. 📝 **Front end** [📚]
   1. 📝 A third copy of the Svelte app, not a shared package (a dedicated repo for the three apps comes later).
      Start from go-yaml's copy (tidier plumbing) and take codescan's `OptionsPanel`, file tree and diagnostics
      drawer. Left: YAML spec editor (one document). Right: file browser over the WASI filesystem + read-only Go
      viewer. Action bar: Validate, Generate model / server / client / cli / markdown.
   2. 📝 Options: target (model / server / client / cli / markdown), and a short list of flags that change the
      output most (`--keep-spec-order`, `--strict-responders`, `--with-model-enum-ci`, `--struct-tags`...).
      Extensions need no UI: they live in the spec, and the presets show them.
   3. 📝 **Announce that it builds.** After each generation the status bar shows the type check result: "builds"
      (green) with the package count and time, or the type errors with file and line, each one opening the file at
      that line. Files we could not check (an `x-go-type` to an unknown package) are listed as "not checked", never
      counted as passing.
   4. ✅ A/B mode — **pin a baseline** (Fred, 2026-12-08), not two option sets: "Pin as A" freezes the current
      output; every later run (a flag, a spec edit, another action) is B and is compared with A. Covers flags and
      `x-*` extensions with one run per change. Unified diff (`@codemirror/merge` `unifiedMergeView`, unchanged
      stretches folded, +9 KB gzip). The crumb lists changed / added / removed files, unchanged folded; after each
      run the pane opens the first changed file. A line under the code names A's command, and "spec edited since"
      when the spec moved. Flag-page links (5.2) become: generate with defaults, pin, flip the flag.
      Moves: a removed and an added file with the same base name pair as "moved" (only when the name is unique
      on both sides), shown with their content diff. `--skip-tag-packages` on the todo server: was "16 added, 16
      removed", now "2 changed, 16 moved".
   5. 📝 Presets chosen for the objective: one per option or extension worth showing (`x-go-type`, `x-nullable`,
      `x-omitempty`, `x-go-name`, `x-order`, `x-go-enum-ci`, `x-go-operation-tag`...), plus petstore.
   6. ✅ Share links: `#s=` + base64url(gzip(JSON)), built with `CompressionStream`. An unedited preset travels as
      its id (~80 chars); an edited spec in full (todo 1.6 K chars, instagram 28 KB → 7.9 K chars); options only
      when not default. A pinned A travels too, without its spec when it equals B's, and the link replays A, pins
      it, then runs B: the shape the flag-page links (5.2) need. Cap 16 KB with a notice; a damaged link falls back
      to a preset with a notice; `hashchange` reloads a pasted link. Unknown flags and presets in a link are
      dropped.
   7. ♥️ Later: a multi-file spec pane (several documents with relative `$ref`), resolved inside `/work`.

4. ✅ **Site and CI** [🛠️] (commit `3fd240897`; Fred checked the site)
   1. ✅ `web/scripts/dist-to-hugo.mjs` (`npm run dist`) → `themes/go-swagger-static/playground/`; `playground`
      shortcode adapted from codescan (Expand / Full screen, "not built" box); `docs/doc-site/playground.md` (weight
      35, after Installing). Embedding fixes: `safeCSS` on the height (Hugo turned `calc()` into `ZgotmplZ`); an
      unlayered `all: revert-layer` reset in the mount, because Relearn's bare-element rules beat the app's layers;
      "auto" theme follows the host's CSS `color-scheme` (Relearn sets `dark only`); a linked visit scrolls the box
      into view after `load`.
   2. ✅ `update-doc.yml`: full checkout, setup-go + setup-node (pinned, `actions.lock`), `go work init`, `go test ./...`
      in the module, `npm ci/check/test/run dist`, then Hugo. Paths include `hack/codegen-playground/**` (also in
      `doc-latest.yml`). No separate `front-end-test.yml`: the doc build runs check and test.
   3. ✅ `TestPresetsBuild` + new `TestDocLinks` (both share one export zip): every `{{< try >}}` of the site runs, A
      and B, must type-check, open an existing file, and the flip must change that file.
   4. ✅ **Pre-existing CI bug, fixed here** (Fred, 2026-12-08): `118ed06fd` dropped `workflow_call` from
      `update-doc.yml`, while `release.yml` and `doc-latest.yml` still called it: doc-latest failed in 0 s on every
      run, and the next release would fail validation. `doc-latest.yml` deleted (left over from a shared
      doc-update attempt, to redo in ci-workflows); `workflow_call` restored and `tags: v*` dropped from
      update-doc's own trigger, so a release deploys the docs once, through `release.yml`. actionlint clean.
      Merged to master as `c774dd141` (#3576); dropped from the branch on the rebase.
   5. 🔍 GitHub Pages and gzip for `application/wasm`: 39 MB raw vs 9 MB gzip. Check on the deployed site.
   6. 🔍 The site redeploys on doc or playground changes only: a generator change on master reaches the playground
      at the next doc change or release.

5. ✅ **Wire the docs to it** [📚] (commit `3fd240897`)
   1. ✅ Link format `#preset=…&action=…&args=…&flip=…&from=…&open=…` (readable, written by the `try` shortcode
      with `querify`); `#s=` share links still work. Catalog flags in a link tick their option.
   2. ✅ Doc specs in `presets/doc/` (`model-options`, `nullability`, `tags`), loaded by `import.meta.glob`, not in
      the Presets menu; `genexports` covers them.
   3. ✅ 28 links on 8 pages: model_options (7 flips), codegen_options (`--return-errors`, `--strict-responders`),
      nullability (6), tags (8, 3 flips), validation (2), mapping, polymorphism, server.
   4. ✅ Found defect 15 (`--keep-spec-order` + `--rooted`, and no `/tmp` under WASI); fixed in the generator (#3577: x-order
      added by the spec loader, no temp file); the `play` workaround is gone, its tests stay (`e0f14228a`).
   5. ♥️ Later: external-types (x-go-type) and extensible pages; a principal example needs a spec with security.
   6. ✅ Follow-ups (Fred, 2026-12-08), committed `9137c6545` (span fix), `4c13cc739` (Templates), `235bf2d35` (limits):
      - limits stated in the app (Help, build line, a More flags hint) and on the page: no `--template-dir` or
        `--config-file`; an `x-go-type` import generates but is listed as not checked;
      - Templates option (API group, server and client): built-in or stratoscale; both build; a 29th doc link
        compares the todo server with stratoscale;
      - Relearn's `initCodeClipboard` replaces every `<code>` longer than 5 chars after load, so Svelte updated a
        detached node and the command line froze: live text is now `<span class="cs-mono">`.

6. ♥️ **Next round: remote `$ref`, then spec actions** (Fred, 2026-12-08) — plan only; a v0.38.0 candidate if time
   allows (`release-v0380.md` step 9), otherwise later
   > Load `$ref`s to other files and to URLs, fetched by the browser, so the playground can demo `flatten`,
   > `expand`, `mixin` and the like.

   1. 📝 **Design (Fred, 2026-12-08): a fetch-backed HTTP client, enabled for the wasi build.** swag/loading
      makes every remote load through an `*http.Client` (`http.DefaultClient`, or `loading.WithHTTPClient`, which
      `--restricted` already uses), so the hook is an `http.RoundTripper`, not a loader: every remote `$ref`
      works in generate, validate, flatten, expand and mixin, with no loader change.
      - Go: a wasip1-only file with `//go:wasmimport swaggerplay fetch` (URL in, handle + status + length out)
        and `read` (copy the body into a Go buffer). First cut: swaggerplay's wasip1 `main` sets
        `http.DefaultClient.Transport`. Later, if a non-CLI caller needs it: a generator option taking an
        `*http.Client`, threaded through `specs.Options` into `loading.WithHTTPClient`.
      - Browser: the worker adds a `swaggerplay` import module beside the WASI imports; `fetch` runs a
        synchronous `XMLHttpRequest` (deprecated on the main thread, allowed in a Worker, `arraybuffer` allowed
        there). No SharedArrayBuffer, so no COOP/COEP (GitHub Pages cannot set them). Later alternative: JSPI.
      - Tests: `TestWASI` gives wazero a host `fetch` serving testdata; a Chromium end-to-end run for the worker.
   2. 🔍 Limits: CORS (only servers with `Access-Control-Allow-Origin`; say so in the error for a blocked URL);
      `--restricted` filters at dial time and nothing dials here: hide it, or check URLs before the call.
   3. 📝 Local multi-file specs (was 3.7): tabs in the spec pane, mounted beside the root document.
   4. 📝 Actions that output a spec (`flatten`, `expand`, `mixin`): the output pane shows one document instead of a
      file tree; A/B diffs work as they are.
   5. 📝 Doc links for the flatten/expand pages once the actions exist.

## Actions

### Now

1. ✅ Size breakdown (Trajectory 2.5): close to the floor; see Context.
2. ✅ V8 probe: 250–700 ms per run, 33–37 MB. Confirm in a Chrome tab during the local demo.
3. ✅ Type-check probe: works under wasm, catches planted errors, 0.42 MB of export data.

### Next: the local demo

4. ✅ Headless command in its own module (Trajectory 2), with the wazero test. Committed `d128f5137`.
5. ✅ **Local demo of the front end** (commit `165b302de`, `hack/codegen-playground/web`; Fred checked Chromium and Firefox): third copy of the codescan app.
   Toolbar (action switch, presets, options, run), spec pane, output pane (file tree + read-only editor, gutter marks,
   jump from a diagnostic), options panel from `flags.json` with the equivalent command line, status bar with the
   build verdict (✓ builds / builds, partly checked / ✗ does not build / not checked). Four presets: extensions
   tour, polymorphism, todo list server, petstore client. Driven in headless Chromium (puppeteer): first run 1.8–2.3 s
   including the 9 MB fetch, later runs ~1.2 s with type check; polymorphism + CLI shows 7 type errors (defect 14).
   Guards: `TestFlagCatalog` (every panel flag parses for its actions), `TestPresetsBuild` (every preset builds,
   known-broken pairs must stay broken), vitest on flags/presets/output reading.
   Fred's first test (2026-12-08): works. Added a "Build check passed / failed" line at the foot of the output pane,
   and the subtitle "a WASI build of go-swagger". `--parallel` works under wasm but gives no speedup (single
   thread: instagram server 3.0 s either way); left out of the panel, noted in Help.
   ⛔ Codegen diagnostics stay coarse (one flat `generate` error, no position) until the logging redesign
   (memory `project_logging_redesign`); validation diagnostics are fine.
   Notes (filed in codescan `wasi-round2.md` items 11–12): the codescan app's `index.html` lacks `id="app"` (its stylesheet sizes `#app`), and its worker never
   passes `{debug: false}` to the shim, which logs every path call.
6. 📝 Fred's manual test of the local demo, then polish. Was: front end, third copy (Trajectory 3.1, 3.2, 3.3, 3.5): spec pane, options, actions, file browser. Run locally with
   `npm run dev`; no Hugo, no CI yet.

### Then

6. ✅ A/B mode (Trajectory 3.4): built, driven in Chromium (pin + Getters: item.go diff; pin + x-nullable edit;
   model→server: 1 changed, 10 added; skip-tag-packages: 16 moved). Committed `48dc050f1`.
7. ✅ Share links (Trajectory 3.6), driven in Chromium: an A/B link of 141 chars reopens pinned with the same diff.
   Committed `7be27b219`.
8. ✅ Site and CI (Trajectory 4) and the doc links (Trajectory 5): built, tested natively (28 links) and in
   Chromium on a local Hugo build; Fred checked the site. Committed `3fd240897`.

### Next round

9. ♥️ Plan only, v0.38.0 candidate. Remote and multi-file `$ref`, then spec actions (`flatten`, `expand`, `mixin`): Trajectory 6. Start with a
   probe: the `swaggerplay.fetch` host import with sync XHR in the worker, on a spec with a `$ref` to
   raw.githubusercontent.com.

## Achievements

1. ✅ Probes (size, V8, type check), 2026-12-08 ⭐⭐ — numbers in Context.
2. ✅ Go side (Trajectory 2), 2026-12-08 ⭐⭐ — `hack/codegen-playground`, lint clean, tests incl. wazero.

---

## Appendix A — open calls

1. ✅ **Actions.** Validate, and generate model / server / client (cli and markdown come cheap). Fred, 2026-12-08.
2. ✅ **Where the command lives.** Its own module, not released; the doc build adds a `go.work`. go-swagger is not
   turned into a mono-repo. Fred, 2026-12-08.
3. ✅ **Front-end code.** A third copy. With three similar apps a dedicated repo starts to make sense, but not yet:
   refactor later. Fred, 2026-12-08.
4. ✅ **A/B mode.** The target, but after a local demo without it. Fred, 2026-12-08.
5. ✅ **Sharing.** Yes: spec and options in the URL fragment. Fred, 2026-12-08.
6. ✅ **Custom templates** (`-T`, layout): ⛔ out of scope. The objective is options and extensions.
7. ✅ **Spec pane.** One document for now; multi-file later (Trajectory 3.7). Remote `$ref`: was "never" (no sockets in
   wasip1); Fred, 2026-12-08: next round, fetched by the browser (Trajectory 6).

## Appendix B — risks

1. ⚠️ **Download size.** 9.1 MB gzip with the CLI dispatch and the type check (6.8 for the generator alone), before the app (~150 KB). Compile streams while downloading, but a
   first visit on a slow link waits. Lazy-load the playground: no download until the reader opens it.
2. ✅ **Speed.** 250–700 ms per run in V8 (wasmtime was 1.5–3 s). Debounced auto-run is possible; keep a Run
   button for large specs.
3. ✅ **Logs and errors.** Captured into the envelope (`log`, `diagnostics`). Was: the generator logs through the standard `log` package to stderr; the envelope needs them
   as diagnostics. Errors from validation already carry spec paths; errors from templates do not.
4. 🔍 **Version drift.** The playground runs the generator of the doc build (master). Say so on the page, with the
   commit.
5. 🔍 **Type check vs build.** A clean type check is not a build. For generated code, the compiler rejects nothing that
   `go/types` accepts, as far as we know; an `x-go-type` to an unknown package stays unchecked. Say so in the UI.