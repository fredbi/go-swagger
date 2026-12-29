> [!NOTE]
> **Archived 2026-12-13** — round 1 done. Left: actions 8, 9 and 10, now in the release plan (step 8).
> Last revision: 2026-12-11 (evening) — round 1 done and reviewed (actions 2–7); rename hints started round 2
> 2026-12-11 — Q1–Q5 settled with Fred (see appendix)
> 2026-12-11 — first draft: inventory done, design proposed, open questions in the appendix

# Codegen diagnostics: an injected collector instead of the `log` package

## Summary

`generate spec` already works the way we want: codescan pushes each `Diagnostic` to an `OnDiagnostic` callback, and
the command maps it onto a `slog.Logger` (colorized with `slogcolor`, or muted). This plan brings the same model to
the other `generate` commands and to the `generator` package:

* cmd: one shared logging setup for every command (quiet, minimum severity, colorized), used first by all `generate`
  commands; later by validate, diff, flatten, … (follow-up).
* generator: no more `log` package. Diagnostics go to a collector injected through `GenOpts`, down to the resolvers.
  Tests assert on collected diagnostics; the `log` capture scaffolding goes away.
* playground: reads the collected diagnostics instead of capturing `log` and splitting error strings.

A second round adds diagnostics where the generator takes a decision that may surprise a spec author (automatic
conflict resolution, renamed definitions, dropped constraints).

## Context

### What exists

* `cmd/swagger/commands/generate/spec.go`: `--colorized`, `--quiet`; `diagnosticHandler` maps codescan severities to
  `logger.Error` / `Warn` / `Info`, with file, line, column and code as attributes; hints only under `DEBUG` /
  `SWAGGER_DEBUG`. `noopLogger()` for `--quiet`. `colorizedLogger()` wraps `slogcolor`.
* codescan's `Diagnostic` (alias of `internal/parsers/grammar.Diagnostic`): `Pos token.Position`, `Severity`
  (error, warning, hint), `Code` (`parse.*`, `validate.*`, `scan.*`), `Message`. Positions are Go source positions.
* Root command (`cmd/swagger/swagger.go`): `-q/--quiet` sends the global `log` to `io.Discard`; `--log-output`
  redirects it to a file. `log.Fatal` on parser setup errors.

### Inventory (2026-12-11, `release-v038` at 03baa9bc8)

* generator: 52 `log.Print*` calls in 11 files.
  * ~30 progress lines: "building a plan", "planning definitions (found: N)", "rendering N models (parallel: P)",
    "creating generated file", "executed template", "validating spec", "preprocessing spec with option".
    In `support.go` (11), `renderer.go` (9), `client.go` (3), `model.go`, `operation.go`, `internal/specs/analyzer.go`.
  * ~20 warnings, each about a spec element: invalid `in` or unnamed parameter (`operation.go`), multi-type array,
    incompatible validation, bad external type hint, undecodable `x-go-type`, invalid Go type name or import alias
    (`types.go`), empty additionalProperties or allOf member, default/readOnly on a required property, bad
    `x-go-custom-tag`, conflicting allOf arrays, external type inferred (`model.go`), invalid `x-go-name`
    (`internal/goident`), template override that overrides nothing (`prepare.go`), the `produces`/`consumes`
    warnings of #1787 (`operation.go:320`, `operation_helpers.go:152`), `--init-module` notes (`module.go`).
* generator tests: 154 `discardOutput()` calls (`gentest.DiscardOutput`, a lock around `log.SetOutput`);
  `CaptureOutput` in `template_repo_test.go` and `moreschemavalidation_test.go`, which assert on log text.
* cmd generate: 6 `log` calls: 3 deprecated-flag warnings (`shared.go`, `server.go`), `--existing-models` ignored
  (`model.go`), "reading config from" and one more in `shared.go`.
* playground (`hack/codegen-playground/internal/play/play.go`): calls the `generate.*` commands; `captureLog` swaps
  the global `log` into `Envelope.Log`; `generateDiagnostics` splits a returned error on lines starting with "- ".
  Its `Diagnostic`: severity, source (`args`, `validate`, `generate`, `typecheck`), message, file, line, col. The web
  UI has a `DiagnosticsDrawer`.

## Trajectory

1. Design [📝]
   > Settle the diagnostic type, the injection point and the cmd options before touching code. See the appendix.

   1. 📝 `generator.Diagnostic` (its own type, Q2): severity, code, message, location in the spec (file, JSON pointer),
      subject (definition, operation, parameter name). Severities, lowest first: hint < info < warning < error (Q5).
      Hint is for decisions (round 2), never for debug; info for the end-of-run summary. Codes prefixed `codegen.` (e.g. `codegen.invalid-extension`,
      `codegen.unsupported-validation`, `codegen.media-type-mismatch`)
   2. 📝 Injection: `GenOpts.OnDiagnostic func(Diagnostic)`, as codescan does. Safe for concurrent calls (`--parallel`
      renders in goroutines). Every builder and resolver gets it: `appGenerator`, `typeResolver`, `modelAnalysis`,
      `schemaGenContext`, operation builders, renderer, `internal/specs`, `internal/goident`
   3. 📝 No collector set: diagnostics are dropped (library users get silence, not stderr)

2. cmd: shared logging [🛠️]
   1. 📝 New internal package (e.g. `cmd/swagger/commands/internal/diag`): builds the `slog.Logger` from the options
      (quiet, minimum severity, colorized) and owns the only `slogcolor` import
   2. 📝 An options group shared by commands: `--quiet`, `--colorized`, `--min-severity` (hint, info, warning,
      error; default info). Root `-q` and `--log-output` kept, rewired to the shared logger (Q3)
   3. 📝 `generate spec` moves to it with no behaviour change (codescan handler kept, logger from the package)
   4. 📝 Every other `generate` command: generator diagnostics → logger, file and JSON pointer as attributes
   5. 📝 The 6 `log` calls in cmd generate become diagnostics of the command (deprecated flags, ignored options)

3. generator [🏁]
   1. 📝 Plumbing: `OnDiagnostic` reaches every builder and resolver, even those that fire nothing yet
   2. 📝 Convert the ~20 warnings to diagnostics with a code and a spec location
   3. 📝 Progress lines removed (Q1). One info diagnostic at the end of a run: what was generated, where
   4. 📝 Remove the `log` import from `generator/...`; lint rule (`depguard` or `forbidigo`) so it does not come back
   5. 🏁 Tests: a `gentest` collector; delete `DiscardOutput` / `CaptureOutput` and the 154 calls; rewrite the two
      log-text assertions as diagnostic assertions; a test per converted warning (code + location)

4. Playground
   1. 📝 Inject a collector through the `generate.*` commands; map each diagnostic to the playground `Diagnostic`
      (severity, `source: generate`, message, spec file and line when the JSON pointer resolves to one)
   2. 📝 Drop `captureLog`; `Envelope.Log` goes or keeps progress only (Q1)
   3. 📝 Spec validation errors still come back as one error string: `generateDiagnostics` keeps splitting them
      (Q4). Structured validation diagnostics come with the validate round (step 6)

5. Second round: decision diagnostics [♥️]
   > Hints (or info) where the generator decides something a spec author may not expect.

   1. 🔍 Inventory: renamed definitions, flatten-generated names, dropped validations, pointer/nullable decisions,
      stream vs `strfmt.Binary` (#1863), same-route rejection (#1858)
   2. 📝 Add them with codes; hint severity so the default output stays quiet
   3. ✅ Operation and parameter renames: `codegen.operation-renamed`, `codegen.parameter-renamed` (0f00005f0)

6. Follow-up: other commands (validate, diff, flatten, expand, mixin, serve) on the shared logging package

## Actions

1. ✅ Fred answered the appendix questions (Q1–Q5), 2026-12-11
2. ✅ Step 2.1–2.3: `cmd/swagger/internal/diag` (Options, Severity, Logger), `generate spec` on it, root `-q` and
   `--log-output` wired; `DEBUG` replaced by `--min-severity=hint` (46a66c590)
3. ✅ Steps 1 + 3.1: `generator.Diagnostic`, `GenOpts.OnDiagnostic` / `WithDiagnostics`, serialized sink held by the resolvers
   and schema builders; nothing reports yet (c3caea0d5)
4. ✅ Step 3.2–3.5: warnings → 12 `codegen.*` codes, progress → one `codegen.summary` info per `Generate*`, sink drops
   repeats, depguard bans `log` in generator/, `discardOutput`/`CaptureOutput` replaced by a collector; regen of 3 specs
   byte-identical (2863b5b67). Fixed in passing: enum-on-binary warning was never emitted.
5. ✅ Step 2.4–2.5: all `generate` commands take `-q`/`--colorized`/`--min-severity`; cmd warnings use `cmd.*` codes;
   imports notice is one `cmd.imports` info; `setDebug` and "reading config" removed (0a4c02f6b)
6. ✅ Step 4: playground uses `SetOnDiagnostic` on the generate commands; `captureLog`/`Envelope.Log` dropped; UI gets
   `info` severity and shows the location (7bdd8023a). Not checked in a browser yet
7. ✅ Review follow-ups (2026-12-11): error that stops a command → `cmd.failed` error diagnostic, root prints only
   unreported errors, `-q` still prints the error (1af3bdbbf); summary counts models/operations/packages (04a2640b5);
   `codegen.operation-renamed` / `codegen.parameter-renamed` hints (0f00005f0); `gatherOperations` lost an operation
   when two methods on one path shared an operationId (85dedfd1e)
8. 📝 `DumpData` still prints to stdout outside the diagnostics; decide whether it stays a debug dump
9. 🔍 Check the playground diagnostics panel in a browser (action 6)
10. ♥️ Rest of step 5 (other decision hints), then step 6, other commands (after v0.38.0 if time runs short)

## Achievements

* ✅ Round 1 (2026-12-11), 9 commits on `release-v038` (46a66c590 … 85dedfd1e) ⭐⭐
  * no `log` in `generator/` (depguard), 12 `codegen.*` warning codes, one summary per run with file, model,
    operation and package counts
  * every `generate` command, `generate spec` included: `-q`, `--colorized`, `--min-severity`; the error that stops a
    command is a `cmd.failed` diagnostic; the root prints only unreported errors
  * playground reads diagnostics with code and location
  * regen of 3 specs byte-identical at each step
  * found in passing: the enum-on-binary warning was never emitted; `gatherOperations` dropped an operation when two
    methods on one path shared an operationId

## Appendix: decisions (2026-12-11)

* ✅ Q1: no progress lines. One summary at the end of a run, as an info diagnostic.
* ✅ Q2: `generator.Diagnostic` is its own type (spec locations); an adapter per diagnostic type in cmd.
* ✅ Q3: root `-q` and `--log-output` stay, rewired to the shared logger.
* ✅ Q4: validation failures stay a returned error in round 1; structured validation diagnostics come with validate.
* ✅ Q5: hint < info < warning < error. Default minimum: info (the summary shows; hints do not). `--min-severity=hint`
  replaces the `DEBUG` switch of `generate spec`. codescan has no info level: its hints map to hint.

The questions as first asked:

* **Q1 — progress lines.** About 30 lines ("rendering 12 models", "planning operations") are not about a spec
  element, so they are not diagnostics. Options: (a) drop them; (b) keep a few milestones through the same logger at
  info level, shown only with `--verbose`; (c) a separate progress callback. Proposal: (a), plus one summary line from
  the command at the end ("generated N files in DIR"). Debug output stays out.
* **Q2 — one diagnostic type or two.** codescan's `Diagnostic` carries a Go source position; the generator's points
  into a spec. Options: (a) a `generator.Diagnostic` and an adapter per type in the cmd package; (b) a shared type in a
  go-openapi module that both codescan and go-swagger import. Proposal: (a) now; (b) belongs with the 2027 core work.
* **Q3 — root `-q` and `--log-output`.** They redirect the global `log`, which the generator no longer uses. Options:
  keep them as aliases that set the shared logger's output (quiet, or a file), or deprecate them in favour of the
  per-command group. Proposal: keep both, rewired to the shared logger.
* **Q4 — spec validation failures.** `generate` returns one error listing each validation problem on a "- " line;
  the playground splits it. Options: leave it (errors bubble up, caught at top level), or push each problem as an
  error diagnostic before returning. Proposal: leave it in round 1.
* **Q5 — default minimum severity.** `generate spec` shows warnings and errors, hints only under `DEBUG`. Proposal:
  default `--min-severity=warning`, and drop the `DEBUG` switch for hints (`--min-severity=hint` replaces it).
* ❌ Risk: `--parallel` delivers diagnostics in a different order on each run. The cmd logger does not care; tests
  and the playground sort them (by location, then code).
