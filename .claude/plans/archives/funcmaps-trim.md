> [!NOTE]
> Last revision: 2026-12-05 (merged as #3551, `198ac9eb1`)

# Trim generator/internal/funcmaps and move generic functions to codegen

## Summary

After the codegen/mangling switch (#3550), `generator/internal/funcmaps` still holds a dispatcher (`funcmap.go`) and a
`golang` subpackage with 16 functions on top of `codegen/funcmaps/golang`. Survey which ones the templates still call,
move the generic ones to `go-openapi/codegen`, and keep in go-swagger only a thin dispatcher: the naming functions bound
to `naming.Mangler` (legacy mode needs them), the ones bound to `language.Options`, and the go-swagger-specific ones.

Branch: `refact/funcmaps-trim` from master `5bc8e8905`, worktree `.worktrees/refact/mangling`.

## Context

Calls counted in the 80 shipped templates (`generator/templates/**`, contrib included). Raw counts:
scratchpad `fm/usage.txt`.

| Function | Calls | Where it lives | Verdict |
|---|---|---|---|
| `pascalize`, `camelize`, `humanize`, `dasherize` | 573, 117, 83, 26 | golang, overrides codegen | stay: bound to `naming.Mangler` for legacy |
| `snakize`, `varname` | 14, 65 | dispatcher (`lang.MangleFileName`, `lang.MangleVarName`) | stay: same reason |
| `toPackagePath`, `toPackageName` | 41, 6 | dispatcher (`lang.ManglePackage*`) | stay: legacy package naming |
| `toPackage` | 0 | dispatcher | remove? |
| `imports` | 42 | dispatcher (`lang.Imports`) | same code as codegen `import`: alias it, drop `Options.ImportsFunc` |
| `arrayInitializer` | 3 | dispatcher (`lang.ArrayInitializer`) | move to codegen (JSON value to Go composite literal) |
| `assert` | 0 | dispatcher, debug | stay (debug), make it conditional or drop |
| `dropPackage`, `containsPkgStr` | 46, 13 | golang | move to codegen (qualified Go names) |
| `padSurround` | 9 | golang | move to codegen (Go return tuples) |
| `fold` | 2 | golang | move to codegen (strings) |
| `mdBlock` | 14 | golang | move to codegen, perhaps a markdown funcmap |
| `httpStatus` | 2 | golang, uses `runtime.Statuses` | 🔍 move needs a status table: `net/http` differs on 16 codes |
| `mediaGoName` | 6 | golang, uses `mangler.ExportedName` | stay: bound to `naming.Mangler` |
| `cleanupEnumVariant` | 5 | golang | stay: spells symbols in enum constants (`.` → `Dot`) |
| `hasSecure`, `hasInsecure` | 1, 1 | golang | stay: OpenAPI schemes |
| `inspect` | 0 | golang, `kr/pretty` | remove, or move to the debug map |
| `mediaTypeName` | 0 | golang | not a template function: `client.go`, `support.go` fetch it from the funcmap |
| CLI `flag*Var`, markdown `*DocType` | 56, 10 | `generator/cli.go`, `markdown.go` | stay: bound to `Gen*` types |

Codegen functions bound to its own `GoMangler` (`asFile`, `asModule`, `asPackage*`, `enumName`, `sentence`, `varName`)
have no template call, so legacy output does not depend on them.

`httpStatus`: `runtime.Statuses` differs from `http.StatusText` on 103, 203, 414, 416; has 122, 306, 420, 444, 449, 450,
499, 509, 598, 599 that `net/http` lacks; lacks 421, 42## Trajectory

1. ✅ codegen `8065b96` on `feat/funcmaps-from-goswagger` (worktree `codegen/.worktrees/funcmaps-from-goswagger`):
   `arrayInitializer`, `dropPackage`, `containsPkgStr`, `padSurround` in the go map; `fold`, `mdBlock` in the strings
   map. Bodies unchanged. 📝 PR, release.
2. ✅ go-swagger `44181c44d` on `refact/funcmaps-trim`, plus `f07d5d859` (local `replace`, drop after the release)
   * `internal/funcmaps/golang` merged into `internal/funcmaps`: `DefaultFuncMap` = codegen map + `namingFuncMap(lang)`
     + `goswaggerFuncMap()` (`cleanupEnumVariant`, `hasSecure`, `hasInsecure`, `httpStatus`) + `debugFuncMap()`
     (`assert`, `inspect`, kept by decision); `imports` = codegen `import`.
   * `toPackage` removed (decision). `mediaTypeName` gone: `media.go` calls `mediaMime` directly.
   * `language.Options`: `ImportsFunc`, `ArrayInitializerFunc` and their defaults removed.
3. ✅ 🏁 Tests
   * `generator.TestTemplates_FuncMap_ShippedTemplates` parses all 80 templates with the CLI + markdown map, both naming
     modes, sprig on/off; checked that it fails when a function is missing.
   * `funcmaps/dispatch_test.go`: naming functions call `language.Options` in both modes, `imports` = `import`,
     go-swagger functions, `assert`/`inspect`, builtins. `naming.TestPrefixForName` replaces the deleted one.
   * Regen: byte-identical to master in both modes (1,791 files on 12 specs, 856 on nested specs).
4. ✅ 📚 `template_layout.md` lists the functions go-swagger adds.

## Actions

1. ✅ codegen v0.0.8 released (sources match the tested worktree).
2. ✅ go-swagger: merged as #3551.

## Decisions

1. ✅ Remove `toPackage`; keep `assert` and `inspect` (to explore and debug templates).
2. ✅ `httpStatus` stays in go-swagger (`runtime.Statuses`).
3. ✅ `imports` is an alias of codegen's `import`.

## Achievements

1. ✅ Survey: call counts per function, origin, codegen overlap (`imports` = `import`), `httpStatus` table diff. ⭐⭐
2. ✅ Trim with zero output change, guarded by a parse test over every shipped template. ⭐⭐
