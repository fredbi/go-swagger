> [!NOTE]
> Last revision: 2026-08-14

# Spec argument on generate commands & duplicated loader errors

## Summary

Two UX defects reported after #3455 ("improved error handling on wrong specified target"), both about the
"spec not found" path:

1. `swagger generate markdown ./path/to/swagger.json` reports `couldn't find a swagger spec`.
2. `swagger validate ./nope.json` (and every other loads-based command) prints `loaderrs error` twice.

Neither is a regression from #3455 — both pre-date it — but both are exactly the kind of confusing message that
fix set out to kill, so we finish the job here.

The plan: let the codegen commands take the spec as a positional argument (like `validate`, `expand`, `flatten`,
`mixin` and `diff` already do), make the not-found message say what it looked for, and fix the duplicated
sentinel upstream in `go-openapi/loads`.

## Context

**Bug 1 — the positional spec is silently swallowed.**
None of the codegen subcommands read positional args: `Execute(_ []string)` in `model.go`, `server.go`,
`client.go`, `cli.go`, `operation.go`, `support.go`, `markdown.go`. go-flags collects the argument, nobody uses it,
`--spec` stays empty, and `findSwaggerSpec("")` falls back to discovering `./swagger.{json,yml,yaml}` in the
current directory. In a tree that has no such file the run ends on `couldn't find a swagger spec` while the spec
the user named sits right there. Verified identical on `32754bee7` (the commit before #3455), so it is not a
regression — it is a long-standing inconsistency with the spec-analysis commands, which all take the spec
positionally. `generate spec` (specgen) is the exception that must keep its own meaning for args: they are
the Go packages to scan.

Second-order wart on the same path: `findSwaggerSpec` reports `couldn't find a swagger spec` even when an
explicit `--spec` was given, without naming the file it failed to stat, and without saying where it looked when
it fell back to discovery.

**Bug 2 — `loaderrs error` twice.** In `go-openapi/loads` (v0.25.0, still on its master) the loader chain
already attaches the package sentinel — `loaders.go:205`, `errors.Join(err, ErrLoads)` — and `spec.go:123`
joins `ErrLoads` a second time on the result. `errors.Join` renders one error per line, so the sentinel shows up
twice under the real cause:

```
open nope.json: no such file or directory
loaderrs error
loaderrs error
```

On top of the duplication, `ErrLoads`'s text (`"loaderrs error"` — typo included) is an `errors.Is` marker that was
never meant to be read by a user.

## Trajectory

1. ✅ Accept the spec as a positional argument on the codegen commands
2. ✅ Say what could not be found when the spec is missing
3. ✅ 🏁 Cover both with tests
4. ✅ 📚 Document the argument form
5. ✅ Fix the duplicated sentinel in `go-openapi/loads`, bump the dependency here
   * ✅ merged upstream as #165 "fix(errors): fix error wrapping", released in v0.25.1
   * ✅ `go-openapi/loads` bumped to v0.25.1 here

## Actions

### 1. ✅ Positional spec argument (go-swagger)

* `cmd/swagger/commands/generate/shared.go`: `createSwagger` takes the command args; a new helper resolves the
  spec from them.
  - no args: unchanged behaviour (`--spec`, else discovery)
  - one arg and no `--spec`: the arg is the spec
  - one arg **and** `--spec`: error, the spec is given twice
  - more than one arg: error, too many arguments
* Thread args through `Execute` for `model`, `server`, `client`, `cli`, `operation`, `support`, `markdown`.
* Leave `generate spec` alone: its args are the packages to scan.

### 2. ✅ Better "not found" message (go-swagger)

* `generator/spec.go`, `findSwaggerSpec`: name the file when an explicit spec was given; list the candidates
  and point at `--spec` when discovery came up empty.

### 3. ✅ 🏁 Tests

* Command-level: positional spec generates, `--spec` + arg errors, two args errors, arg-less runs unchanged.
* `findSwaggerSpec`: both message shapes.

### 4. ✅ 📚 Documentation

* `docs/usage/*.md` for the affected commands: show `swagger generate <cmd> [spec]` alongside `--spec`.

### 5. ✅ Upstream fix in `go-openapi/loads`

* Drop the redundant `errors.Join(err, ErrLoads)` in `spec.go` — the loader chain already attaches it.
* Give `ErrLoads` a message fit for a user (`cannot load spec`), keeping it usable with `errors.Is`.
* Test that a failed load reports the cause once and still satisfies `errors.Is(err, ErrLoads)`.
* Release, then bump `go-openapi/loads` in go-swagger.

## Achievements

### go-swagger — branch `worktree-fix-spec-not-found` (2026-08-14) ⭐⭐

1. ✅ Positional spec argument on `model`, `server`, `client`, `cli`, `operation`, `support`, `markdown`
   * `specFromArgs` in `cmd/swagger/commands/generate/shared.go`, called from `createSwagger`
   * the spec given twice, or extra arguments, are errors naming both values
   * `generate spec` untouched: its args are still the packages to scan
   * `Usage()` per command, so `--help` reads `swagger [OPTIONS] generate model [model-OPTIONS] [spec]`
2. ✅ `findSwaggerSpec` names what it could not find
   * `could not find the swagger spec "./nope.json"` for an explicit spec
   * `could not find a swagger spec: none of swagger.json, swagger.yml, swagger.yaml in <cwd>.
     Specify the spec with --spec (-f) or as an argument` for a failed discovery
3. ✅ 🏁 Tests: `Test_Shared_SpecFromArgs`, `TestMarkdownSpecArgument`, two subtests on `TestSpec_FindSwaggerSpec`
4. ✅ 📚 Docs: usage lines in `docs/generate/{model,server,client,cli}.md` and `docs/usage/markdown.md`,
   plus a "Specifying the spec" section in `docs/usage/generate.md`
5. ✅ `go test ./cmd/... ./generator/...` green, `golangci-lint run --new-from-rev master` clean

### go-openapi/loads — merged as #165, released v0.25.1 (2026-08-14) ⭐⭐

1. ✅ `errLoads` helper attaches the sentinel once, as a single-line `%w: %w` wrap instead of `errors.Join`
2. ✅ `ErrLoads` reworded to `cannot load spec`
3. ✅ 🏁 Tests: sentinel counted once in the chain, and an end-to-end `Spec()` on a missing file
4. ✅ Result: `cannot load spec: open ./nope.json: no such file or directory`, one line,
   still `errors.Is`-able against both `ErrLoads` and `fs.ErrNotExist`
5. ✅ Full `go test ./...` and `golangci-lint run` green in that repo
6. ✅ `go-openapi/loads` bumped to v0.25.1 in go-swagger, full `go test ./...` green
   * the local branch `fix/duplicated-loader-sentinel` is now a stale checkpoint: it differs from that repo's
     master only by dependency and CI bumps master gained since, so it can be deleted

## Appendix — assessment

* Making the codegen commands accept a positional spec is additive: no invocation that works today changes
  meaning, since positional args were ignored on exactly those commands.
* The one behaviour that becomes stricter: passing extra arguments now fails instead of being silently dropped.
  That is the point of the fix, but it can surface in a script that passed stray args and got away with it.
* ⛔ Out of scope, found while reproducing, worth their own issues:
  - `generate markdown --output` with an **absolute** path silently loses its leading separator: the output is
    joined onto the target (`filepath.Join(target, output)`), so `--output=/tmp/x.md` writes `tmp/x.md` under the
    target. Pre-existing, identical on `32754bee7`.
  - `generate spec` reports a scan failure twice: once through its slog handler, once by returning the error to
    the flags parser, which prints it. That is a real double print, in go-swagger this time — but a different one
    from the reported bug.
