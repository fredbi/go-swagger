> [!NOTE]
> Last revision: 2026-12-26 — #3635 merged: go-swagger runs on codegen v0.0.13.
> Codegen side done: G1–G7 closed on codegen `feat/genapp-for-go-swagger` (one squashed
> commit, pushed to the fork, not released). The switch starts on branch `feat/genapp-renderer` (worktree from master
> `58df508de`), built against that codegen branch through a local `go.work`. Fred: release codegen v0.0.12 only once
> the switch works. Earlier, 2026-12-15: the switch and `--tidy` go to v0.39.0; `--init-module` does not imply `--tidy`.

# Renderer on genapp

## Summary

go-swagger renders, formats and writes files with its own `renderer` (`generator/renderer.go`). The plan is to hand that
job to `github.com/go-openapi/codegen/genapp`. This study tests `genapp` against what go-swagger needs. The goal is to
challenge `genapp`: if the port is smooth, it goes in v0.38.0; if the gaps are wide, we rework `genapp` and move the
switch to v0.39.0.

go-swagger already calls `genapp.InitModule` for `--init-module`. Fred wants `genapp.TidyModule` too.

**Verdict, in short:** the core of `genapp` fits — stateless rendering, atomic writes, `os.Root`, the import report. Five
gaps need changes in `genapp` (G1–G5), and the switch brings four changes users will see (B1–B4). I recommend: ship
`TidyModule` in v0.38.0, fix `genapp` in codegen now, and switch the renderer in v0.39.0. Details in Trajectory.

## Context

* `genapp` API: `New(WithTemplates, WithOutputPath, WithRoot, WithFormatOptions, WithImportsReporter, WithSkipFormat,
  WithSkipFormatFunc)`; `Render(w, name, data)`; `RenderFile(target, name, data)`; `EnclosingModule`, `PackagePath`,
  `ModuleRequired` (methods); `InitModule`, `TidyModule` (methods and package functions); `ImportSet`.
* go-swagger's `renderer.writeTo` does: `SkipExists` check, render, `MkdirAll`, format (per template `SkipFormat`), then
  `VerifyFile` callback or `os.WriteFile`. `location()` resolves folder and file name from the layout's path templates.
* What stays in go-swagger whatever happens: `location()` (path templates, `literalPaths`, file name mangling, the
  unmangled names of `markdown site`), sections, diagnostics counts.
* `--parallel` is not a gap: a `GoGenApp` holds no state between calls, and the templates repository is already shared.

## Trajectory

1. ✅ Gap list (this document). Fred moved the work to v0.39.0 (2026-12-15)
2. ✅ `genapp` changes in codegen: G1–G7 on `feat/genapp-for-go-swagger`, not released (see codegen's
   `genapp-for-go-swagger.md`)
3. ✅ Switch the renderer on `feat/genapp-renderer`, against the codegen branch (Actions, "The switch")
4. ✅ `PackagePath` replaces `language.BaseImport` (`7f5b5b36b`)
5. ✅ Regen-diff against master `58df508de`, both binaries built in the scratchpad (2026-12-25):
   * `hack/codegen-testdata.yaml`: 115 specs, 653 runs (minimal and full flatten; model, server, client; no expand),
     0 failures on both sides, 20,734 files byte-identical, same modes
   * examples (`go run . regen` in two clones of `go-swagger/examples`): byte-identical, `go test ./...` passes on both.
     34 files differ in mode only: tracked files regen does not clean, 664 on master, 644 on the branch (see B4)
   * the `HasSuffix` change in step 4 touched no fixture
6. ✅ codegen v0.0.12 released by Fred; `1f8a8362b` bumps it in `go.mod` and the playground, `go.work` removed.
   Full `go test ./...` passes without `go.work`, codescan tests included
7. ✅ `--tidy` on `genapp.TidyModule` (merged, #3630); `cmd.imports` from `ImportSet` (branch `feat/import-set`,
   `ea1660706`)
8. ✅ 📚 Migration guide (`5305726ff`, branch `doc/migration-v0.39` on top of `feat/import-set`): page
   `migrate/v0.39/generated-files.md` with B1–B4, `codegen.skipped-file`, `cmd.imports`, `--tidy`, the go.mod and
   `HasSuffix` changes; 5 rows in the v0.39 index. Facts checked by smoke test; site built with Hugo and Relearn 9.6.0

## Actions

### The switch

Build setup: `go.work` in the worktree uses `.` and the codegen worktree. `/go.work` is gitignored, so `go.mod` stays
on v0.0.11 until the release.

1. ✅ **Share the formatter options.** `defaultGoFormatFunc` builds `WithImportGroups`, `WithForceImportsPruning`,
   `WithPackagesUnderSeveralNames` and gofumpt. Export that list from `language`, so `genapp.WithFormatOptions` gets
   the same options (study item 9)
2. ✅ **One `GoGenApp` per renderer and output path** (`renderer.app`), built on first use: `WithTemplates(g.templates)`,
   `WithOutputPath(g.Target)`, the formatter options (no local prefix with `skipImports`), and a skip func that
   returns false. go-swagger decides formatting per template, not per extension: `Unformatted(t.SkipFormat)`
   applies `TemplateOpts.SkipFormat`
3. ✅ **`writeTo` on `genapp`.** The target is `filepath.Rel(g.Target, dir/fname)`. `KeepExisting(t.SkipExists)`
   applies `SkipExists`, and `ErrKept` counts no written file. `VerifyFile` set: `RenderBytes`, then the callback.
   Otherwise `RenderFile`. go-swagger drops its `MkdirAll`, `os.WriteFile` and the unformatted overwrite in `format`
4. ✅ **Literal paths.** `generate markdown --output` (`literalPaths`) gets its own `GoGenApp`, with the output
   file's folder as output path
5. ✅ **Targets outside `--target`** from a custom layout (B1): refused, with an error naming the file, and documented
   in `template_layout.md` (Fred, 2026-12-25)
6. ✅ Tests: new `renderer_test.go`; `generator/...` passes with `go.work`. `cmd/...` passes with a temporary
   `replace` instead: under `go.work`, the codescan tests fail to load `./...` in their fixtures (not our change)
7. ✅ Commits `4e77dbdbf` (GoFormatOptions) and `56bdcdd09` (the switch), rebased on master after the v0.0.12 bump
   (`1f8a8362b`): every commit builds. Smoke test: server and client generated, built, regenerated with an edited
   `configure_todo.go` kept, 644/755 modes, `verify` clean then catching a drift, `markdown --output` outside the target


### Review fixes (Fred, 2026-12-25)

> Fred: `newRenderer` runs per model, operation and group, so the per-renderer app cache built a `GoGenApp` and
> resolved the base import for every item. Build the app once, from what is known at startup, and only call actions.

1. ✅ **One app per run** (`9581c1142`). `Prepare` resolves the import path, then `buildApp` builds the `GoGenApp`
   after the templates. The renderer calls `RenderBytes` or `RenderFile`; the cache and `splitTarget`'s literal-path
   case go: `generate markdown` already sets `--target` to the folder of `--output`. Testdata run 41 s → 31 s
   (master: 30 s), regen-diff still byte-identical on testdata and examples
2. ✅ **Import path once** (`b4b0d62e0`). The 7 `BaseImport` call sites read `GenOpts.targetImport()`. Tests that
   changed `Target` or `skipImports` after `Seed` now set them first (`withTemplate` rebuilds the app)
3. ✅ **Skipped files** (`f19fcf206`): a `skip_exists` file found in place gets an info diagnostic,
   `codegen.skipped-file`, naming the file and the template, in write and verify modes
4. ✅ **codegen follow-up: `InitModule` as an app action** (#3635, merged as `b73dde614`, on codegen v0.0.13).
   `Prepare`: templates, `buildApp` with `WithPackageImportGroup(!skipImports)`, `initModule` and `tidyModule`
   through the app, then `resolveImportPath`. gentest edits go.mod with `genapp.EditModule` and `WithReplace`; the
   build tests call `GoModTidy`. Regen-diff byte-identical (653 runs, 20,734 files); `--init-module` output identical;
   runtime nonreg passes. Nonreg codegen-testdata (449) and canary (65) ran on the codegen pin, then in CI ⭐⭐
5. ✅ `gentest.GoModTidy` predates the branch: its `go mod tidy` half moves to `genapp.TidyModule` with step 7; the
   `go mod edit -require` pinning has no `genapp` equivalent and stays

### Gaps in genapp (codegen changes)

1. ❌ **G1 Verify mode.** `swagger verify` sets `GenOpts.VerifyFile`: each file goes to a callback, nothing touches the
   disk. `RenderFile` always writes. `Render(w, …)` writes to memory but formats by app setting, not by target, so it
   does not give the bytes `RenderFile` would write.
   * Proposal: `RenderFile` option or app option `WithSink(func(target string, content []byte) error)`, or a
     `RenderBytes(target, name, data) ([]byte, error)` that applies the target rules
2. ❌ **G2 Format choice per template.** go-swagger skips formatting per template (`TemplateOpts.SkipFormat`, also a
   `skip_format` key users set in their config). `WithSkipFormatFunc` sees the target only, not the template.
   * Proposal: `WithSkipFormatFunc(func(target, template string) bool)`, or a per-call option on `RenderFile`
3. ❌ **G3 File modes.** `genapp` writes `0o640` files and `0o750` directories, and calls `Chmod`, which ignores the
   umask. go-swagger writes `0o644` / `0o755`, minus the umask. Generated code lands in repositories read by other
   users, containers and CI.
   * Proposal: default to `0o644` / `0o755`, drop the `Chmod` (the `O_CREATE` mode already goes through the umask), add
     `WithFileMode` / `WithDirMode`
4. ❌ **G4 Module lookup without an app.** `generator/module.go` checks the enclosing module before any file exists,
   and `genapp.New` needs a templates repository. `EnclosingModule` and `PackagePath` exist as methods only.
   * Proposal: package functions `EnclosingModule(dir)` and `PackagePath(dir)`, like `InitModule` and `TidyModule`
5. ❌ **G5 Module lookup under WASI.** go-swagger's `resolveGoModFile` skips a `go.mod` it cannot stat, because a WASI
   runtime returns `EBADF` outside its preopened directories. `genapp.readModulePath` fails on any error but
   `ErrNotExist`. The playground (`/work/out` under the preopen `/work`) walks up to `/go.mod` before `--init-module`
   writes one: with `genapp` it would fail
   * Proposal: skip an unreadable `go.mod` as the go command does. Also check that `os.Root` works on `wasip1` 🔍
6. ♥️ **G6 Doc.** `genapp/doc.go` says everything but `TidyModule` "reads the environment never"; `goPath()` reads
   `GOPATH` and the home directory. Fix the sentence
7. ♥️ **G7 Write-once files.** `SkipExists` keeps `configure_<name>.go` once written. go-swagger can keep the `Stat`
   before `RenderFile`, so this is no blocker. A `genapp` option would put the check inside the root, with the same
   link rules as the write

### Differences to settle by regen-diff

8. ✅ **Base import.** Settled by `7f5b5b36b`: `DefaultGoBaseImportErr` calls `genapp.PackagePath`, `initModule` calls
   `genapp.EnclosingModule`. Tests changed for: no `module` line fails; unreadable GOPATH or home gives `ErrNoModule`;
   a target at `GOPATH/src` itself fails ("." names no package; fixture moved one level down). Was:
   * go-swagger returns the module path alone when it already ends with the way down to the target (`HasSuffix`
     test). `genapp` always joins. The quirk looks like a bug; a regen-diff shows whether any fixture depends on it
   * go-swagger resolves symlinks on the target before matching GOPATH; `genapp` resolves them on GOPATH only
   * a `go.mod` with no `module` line: go-swagger ignores it, `genapp` returns an error (the go command fails too)
9. 🔍 **Formatter options.** go-swagger formats through `language.FormatContent` with `WithImportGroups`,
   `WithForceImportsPruning`, `WithPackagesUnderSeveralNames` and gofumpt. Pass the same through `WithFormatOptions`;
   the regen-diff must show zero diff

### Changes users see (migration guide)

10. ❌ **B1 Writes stay under the target.** `RenderFile` refuses an absolute target and one that climbs out with `..`.
    Path templates (`target:` in a config `layout:`) may point anywhere today. Two cases:
    * `generate markdown --output ../docs/api.md` (literal path): give it a `GoGenApp` with that folder as output path
    * a custom layout writing outside `--target`: refused. Fred decides: refuse and document, or `WithRoot` on a folder
      the user names
11. ❌ **B2 Symbolic links.** Writes go through `os.Root`: a link on the way to the target that leaves the root is
    refused (generating into a symlinked folder), and a link at the target is replaced by a file instead of written
    through
12. ✅ **B3 Format failure.** Today the unformatted code overwrites the target. With `genapp` the target keeps its old
    content and the unformatted code goes beside it, as `<file>.unformatted`. Better; one line in the guide
13. ✅ **B4 Atomic writes.** Each file is written to a hidden temporary file, then renamed. A killed run leaves
    `.<file>.<random>` files, which `go build` ignores. A regenerated file gets 0o644 minus the umask: master kept the
    mode of a file it overwrote (seen on 34 example files checked out at 664). A hard link to a generated file keeps
    the old content

### Wins

14. ✅ **Exact imports** (`ea1660706`). `buildApp` passes an `ImportSet` reporter; `GenOpts.ImportedPackages` drops
    the module's own packages (module path, else the GOPATH import path). `noticeImports` lists them, nothing when
    empty; the fixed list and the server's `extras` go. Accepted approximations (Fred, 2026-12-25): package paths, not
    modules; `skip_format` and `skip_exists` files add nothing. Docs: requirements, FAQ, options reference
15. ✅ Atomic writes, link checks, confinement, the `.unformatted` dump and Windows path checks come with `genapp`, tested
    there. go-swagger drops `os.WriteFile` and its own `MkdirAll`

### go mod tidy

16. ✅ **`--tidy`** on branch `feat/tidy` (2026-12-25), `53db7633d`: `GenOpts.Tidy` / `WithTidy`, run by `finish` after
    the summary of each `Generate*`, in the module dir from `EnclosingModule`. No `WithWorkspace`: tested, `go mod tidy`
    ignores `go.work`, listed or not, so `GOWORK=off` is right everywhere. `context.Background()`, no timeout (Ctrl-C
    kills it). `cmd.imports` is not printed with `--tidy`. Docs: options reference, troubleshooting, 7 help listings.
    `68de09bfa`: `gentest.GoModTidy` tidies with `genapp.TidyModule` (175 subtests). Smoke: new module and existing
    module under a foreign `go.work`, both build with `-mod=readonly`. `8c5c76191`: the `hack/` nonreg suites tidy
    with `--tidy` (codegen: on the last generation of each run; server runtime: on `generate server`). Original notes:
17. ✅ **Nonreg flatten runs alias one slice** (since `854f41485`, 2019), fixed in `0a79e22bb`: each run copies
    `template.GenOpts`. CI gets `-skip-expand` for codegen-testdata too (the job runs out of memory on GitHub
    runners): minimal flatten once per spec, as covered before, instead of twice. Pushed `feat/tidy` to the fork
    * Opt-in flag on the generate commands, e.g. `--tidy`. It changes the user's `go.mod` and needs a Go toolchain and
      the network: never by default. `--init-module` does not imply it (Fred, 2026-12-15)
    * Run it in the module directory: the target with `--init-module`, else the directory `EnclosingModule` returns
    * `GOWORK`: `genapp` runs with `GOWORK=off` unless `WithWorkspace(true)`. With `--init-module` the module is new and
      off is right. In an existing module the user's workspace may be what resolves their imports: pass
      `WithWorkspace(true)` there
    * Skip it with `--dump-data`, `verify` and seeded options, as `initModule` does
    * The generator has no `context.Context` today: use `context.Background()` with a timeout, or thread a context
      through `Generate*` (a larger change, v0.39.0)
    * When it runs, `cmd.imports` is redundant: print it only without `--tidy`
    * Tests: `gentest.GoModTidy` can call `genapp.TidyModule`

## Achievements

_None yet._

## Appendix: why I recommend v0.39.0 for the switch

* G1–G5 are small, but each one changes the `genapp` API: five codegen PRs, a tag and a bump, in the release week
* B1 and B2 change what users see on regeneration, for custom layouts and symlinked folders. They deserve a release note
  and some time on master before a tag
* The regen-diff (step 5) has not run. Items 8 and 9 can still turn up differences
* `TidyModule` (item 16) is independent and small: it fits v0.38.0 next to `InitModule`
