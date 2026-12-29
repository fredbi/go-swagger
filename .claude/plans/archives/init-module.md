> [!NOTE]
> **Archived 2026-12-13** — done, released in v0.37.0 (#3585). Left: a package-level `genapp.EnclosingModule`, part of the renderer work (release plan, step 5).
> Last revision: 2026-12-09

# init-module

## Summary

Add an opt-in option to `swagger generate {server,client,model,cli}` that writes a `go.mod` in the target folder.
The go.mod carries a module path and a go directive, and no requirements. It uses `genapp.InitModule` from
go-openapi/codegen, which needs no Go toolchain.

The tests then drop their `exec go mod init` helpers (four copies) and call `genapp.InitModule`, or let the
option do the work.

Target: v0.37.0 (late addition). Closes #1813.

## Context

- `genapp.InitModule(dir, opts...)` was merged in codegen PR #80 (`7389fbf`, pushed to origin/master), on top of v0.0.10.
  - Options: `WithModulePath`, `WithGoVersion` (defaults to the minor release of the toolchain that built swagger),
    `WithToolchain`, `WithRequire`, `WithReplaceExisting`.
  - It writes through `os.Root` and returns `fs.ErrExist` when a go.mod is already there.
  - `genapp.TidyModule` exists too, but it runs `go mod tidy`, which needs the toolchain and the network.
- The module path matters before rendering. `language.BaseImport` (`generator/internal/language/golang.go:110`)
  walks up from the target to find a go.mod and falls back to GOPATH. With no go.mod and a target outside GOPATH,
  generation fails with "target must reside inside a location within $GOPATH/src or be a module".
- `GenOpts.Prepare` calls `ensureTarget` (`generator/prepare.go:433`) after the spec has been resolved and before
  any `BaseImport` call. The go.mod goes right after it.
- Test helpers that run `go mod init` today:
  - `generator/internal/gentest/testutils.go:115` `GoModInit` (11 call sites in `generator/`, including
    `harnessTarget` in `generate_harness_test.go:148`);
  - `generator/build_test.go:82` (`GoExecInDir(..., "mod", "init", module)`);
  - `hack/codegen_nonreg_test.go:606` `GoModInit` (a copy of the gentest one);
  - `hack/server_runtime_nonreg_test.go:81`;
  - `cmd/swagger/commands/generate/utils_test.go:30` `gomodinit`.
- Dependency: the codegen commit is already upstream. Pin a **pseudo-version** of `7389fbf` (no local replace
  needed, so the branch can be pushed as is). Tag codegen v0.0.11 before v0.37.0 and bump to it.

## Trajectory

1. ✅ Dependency: bump `github.com/go-openapi/codegen` to the `9c12f6c` pseudo-version
2. ✅ Option
   * `GenOpts.InitModule bool` and `GenOpts.ModulePath string`, with `WithInitModule(path)` functional option
   * CLI: `--init-module` (bool) and `--module-path` (string), in the shared group
   * config file: `module: {init: true, path: ...}` 🔍 (decide whether it belongs in `.swagger.yml`)
   * Prepare: after `ensureTarget`, call `genapp.InitModule(g.Target, ...)` when the option is set
3. ✅ Behaviour rules (settled, see Appendix)
   * target inside an enclosing module: skip with a log line; error if `--module-path` was given
   * default module path: sanitized base name of the target, as `gentest.SanitizeGoModPath` does now
   * go.mod already in the target: leave it, log it, carry on
   * `--dump-data` and `Seed()`: write nothing
4. 🏁 Tests
   * unit: option set/unset, existing go.mod, enclosing module, invalid module path, dump-data
   * replace the four `exec go mod init` helpers with `genapp.InitModule`
   * `harnessTarget` and the nonreg harness: use the option itself, so the suite exercises it
   * keep `go mod tidy` and `go build` as they are (they need the toolchain anyway)
5. 📚 Docs: flag in the usage pages, a line in the v0.37 release notes, the quick-start can drop its `go mod init` step
6. ⏳ PR #3585 open (Fixes #1813); codegen pinned at a pseudo-version until its next release

## Actions

1. ✅ Bump codegen pseudo-version, check `go build ./...` and the gofumpt/mangling submodules still agree
2. ✅ Implement option + CLI flags + Prepare hook, with unit tests
3. ✅ Swap the test helpers (gentest, hack nonreg, hack server runtime, cmd utils_test, build_test)
4. ✅ Docs
5. ⛔ Tag codegen v0.0.11 before v0.37.0: Fred keeps the pseudo-version; codegen gets released later with other changes

## Achievements

Branch `feat/init-module` pushed to the fork (2 commits on origin/master `8537aef9a`), codegen pinned at `9c12f6c` (pseudo-version).

1. ✅ `GenOpts.InitModule` / `ModulePath`, `WithInitModule`, `DefaultModulePath` (`generator/module.go`); Prepare hook after
   `ensureTarget`; `language.EnclosingModule` reuses the go.mod walk of `BaseImport`
2. ✅ CLI `--init-module`, `--module-path` (implies init) on every go-producing generate command
3. ✅ Tests: unit (`generator/module_test.go`), CLI (`cmd/.../generate/module_test.go`); `gentest.GoModInit`, hack nonreg
   `GoModInit`, cmd `gomodinit`, `build_test` now call `genapp.InitModule`; `server_runtime_nonreg_test` uses the flags
   * ⛔ harness `opts.InitModule = true`: 19 sanitize-harness callers rely on `harnessTarget` writing the go.mod; kept it
4. ✅ Docs: usage help blocks, `codegen_options.md`, server/client quick-starts, troubleshooting
5. ✅ codegen defect found: `WithModulePath` used `module.CheckPath`, which rejects `srv-out` (no dot) where `go mod init`
   accepts it. Fixed on codegen branch `fix/genapp-module-path-no-dot` (`module.CheckImportPath` + test), not pushed.
   Merged as go-openapi/codegen#81; the local replace is gone.
7. ✅ Playground: `generateArgs` passes `--init-module --module-path example.com/play` (a user `--module-path` wins);
   `resetOut` no longer writes a go.mod; typecheck reads the module from the generated go.mod; go.mod is listed.
   Panel: "Go module" group with `module-path`; the command line shown always names the module.
8. ✅ Defect found by the wasm run: the go.mod walk failed on EBADF at `/go.mod` (outside WASI preopens).
   `resolveGoModFile` now skips a go.mod it cannot stat, as the go command does (`findModuleRoot`).
6. 🔍 genapp gap: `EnclosingModule` is a `GoGenApp` method and `genapp.New` requires templates. A package-level
   `genapp.EnclosingModule(dir)` would let go-swagger drop `language.EnclosingModule`.

## Appendix: settled (2026-12-09)

1. **Target inside an existing module:** skip with a log line. Error only when `--module-path` was given explicitly.
2. **Requirements:** none. Reading the versions swagger was built with is possible but creates more problems than it
   solves. `go mod tidy` does the job.
3. **go directive:** genapp's default. An option may come later if someone needs one.
4. **Scope:** server, client, model, cli. Not markdown, not spec.
