> [!NOTE]
> Last revision: 2026-12-27 (rev 5: PR go-swagger/go-swagger#3662 merged, done)

# Shared playground migration

## Summary

Move `hack/codegen-playground` onto `@go-openapi/playground` v0.2.0, as go-yaml (PR #21) and codescan (PR #214) did.
The app keeps its own parts (presets, share links, A/B compare, the change list, the build-check line) and drops the
parts the library now owns: worker plumbing, run loop, theme, styles and twelve components. The Hugo shortcode comes
from the library's release through `fetch-playground.sh`.

Branch `feat/shared-playground`, worktree `.worktrees/feat/shared-playground`, on top of `release-v038` (`f704e6800`).
It merges after v0.38.0 (end of this week).

## Context

- Library plan: `go-openapi/playground/.claude/plans/shared-playground-library.md`, step 6.2. Feedback goes to its
  Appendix H.
- codescan's migration plan (`go-openapi/codescan/.claude/plans/shared-playground-migration.md`) is the model: three
  commits (Go envelope, web app, doc site), then a before/after browser comparison on every example.
- `hack/codegen-playground` is already a module of its own, built through `go work init . ./hack/codegen-playground`.
  It is not released, so requiring `github.com/go-openapi/playground` there costs nothing.
- Today: 6 794 lines over Go, TypeScript, Svelte and CSS. Expect to delete about 3 000.

Differences from the two earlier apps:

- `Envelope.Timings` is `{runMs, typecheckMs}`: it clashes with `envelope.Base`'s `timings[]` and must go.
  `runMs` includes the type check today; with `Base` the steps become `generate` (or `validate`, `markdown`) and
  `typecheck`.
- Severity `info` (a run's summary): v0.2.0 has it now.
- A failed run keeps its files: `keepResultOnError: true`.
- Diffs: `OutputPane` passes `original` to its own Editor. Use the library's `DiffEditor`.
- Share links and presets wait for the run: `runAndWait` maps to `session.whenIdle()`.

## Trajectory

1. ✅ PR go-swagger/go-swagger#3662 merged into `master` 2026-12-27. Commits f5bc7cb7c, 5a6cedad0, 01cbafe10
2. ✅ Library v0.2.1 for the drawer chip colours (Appendix B), bumped here
3. ✅ Go: `play.Envelope` embeds `envelope.Base`
4. ✅ Web app on the library
5. ✅ Doc site: shortcode from the pinned release
6. ✅ Before/after comparison in headless Chrome, standalone and under `hugo153 server`

## Actions

1. 📝 **Go envelope**
   - Require `github.com/go-openapi/playground` v0.2.0 in `hack/codegen-playground/go.mod`.
   - `Envelope` embeds `envelope.Base`; drop `Timings`. Record `Since(action, start)` before the type check and
     `Since("typecheck", tcStart)` after it; set `Runtime: envelope.Measure()` in `cmd/swaggerplay`.
   - Write with `envelope.Write`. Fix `play_test.go`, `wasm_test.go` and any contract test.
2. 📝 **Web app**
   - Worker on `serve`: `dir('/work', …)` for the spec, `readBack` for `/work/out` (drops `outfiles.ts`), `ctx.time`.
     Keep the diagnostics mapping (`code || source`).
   - Store on `WasiSession` with `keepResultOnError`. Keep presets, share, compare and `pick`/`pickChanged` in the app.
   - Replace Booting, DiagnosticsDrawer, Editor, FileTree, SplitPane, StatusBar, ThemeToggle, Toolbar, Examples, Help,
     OptionsPanel with the library's. OptionsPanel: map `flags.json` onto OptionGroup, Toggle, TextOption, ChoiceOption.
   - Keep ChangeList, OutputPane (on `DiffEditor`, `Tabs` `end`, `pg-pane*`), SpecPane.
   - Delete `lib/editor.ts`, `filetree.ts`, `theme.svelte.ts`, `outfiles.ts` and their tests, and `styles/`. Check what
     `format.ts` holds before deleting it. Rename the CSS prefix to `pg-`.
   - `main.ts`: `mountAll(App, { selector: '[data-swagger-playground]' })`. `vite.config.ts`: `playgroundConfig`.
   - `dist`: `playground-pack` replaces `scripts/dist-to-hugo.mjs` (it keeps `README.txt` too).
   - 🔍 Colours: go-swagger's tokens against the library's. Override `--pg-*` in an unlayered rule only where the
     difference is deliberate.
3. 📝 **Doc site**
   - `hack/doc-site/hugo/fetch-playground.sh` pinned to v0.2.0, SHA-256
     `08faef47544163d4afe4bf3befed543de2a2901a3fe91de9216923d7cc90bb31` (same tarball as v0.1.2).
   - `hugo.yaml`: the mount, and `params.playground`: mount `data-swagger-playground`, wasm `swaggerplay.wasm`,
     staticRoot `themes/go-swagger-static`, height `calc(100vh - 9rem)`, scrollOn `[#&](preset|s)=`, build, noscript.
   - Delete `layouts/shortcodes/playground.html`; `try.html` stays. Add the fetch step to `update-doc.yml`; update the
     Hugo README.
4. 📝 **Comparison** [🏁]
   - Every preset: files, sizes, diagnostics by severity, build line, memory. Share link round trip, `#preset=` links
     from `try.html`, A/B pin and compare, option change, edit rerun, drawer pick, file tree, dark mode, narrow width.
   - 🔍 Stop a run in flight: time the longest preset. A Stop button is worth it only if a run takes several seconds.
   - 🔍 Memory: note the peak per preset. wasm memory never shrinks, so a worker keeps its peak.
   - Bundle size before and after.

## Achievements

- ✅ Go: steps `validate`, `generate`, `typecheck` via `env.Since`; `Runtime` from `envelope.Measure()`; `envelope.Write`.
  `wasm_test.go` checks runtime and steps. ⭐⭐
- ✅ Web: worker on `serve`/`dir`/`readBack` (26 lines); store on `WasiSession` with `keepResultOnError`; App on the
  library's Toolbar, Examples, Notice, SplitPane `stackBelow`, DiagnosticsDrawer, StatusBar; `GenerateOptions` on
  OptionsPanel/Toggle/ChoiceOption/TextOption; `PlayHelp` on Help; OutputPane on Booting, Editor, DiffEditor, FileTree,
  `pg-pane*`. 11 components, 5 lib files, `styles/` and `dist-to-hugo.mjs` deleted. +717 / −4 012 lines. ⭐⭐⭐
- ✅ Doc site: `fetch-playground.sh` v0.2.0, `params.playground`, mount, workflow step; old shortcode deleted.
- ✅ Comparison: 4 presets × (link + 6 actions) = 28 runs identical before/after, standalone and in Hugo (verdict,
  packages, files, chips). Time 36.1 s vs 35.2 s. Interactions all pass: option, pin, diff, share round trip, edit,
  type-error pick (line 96 highlighted), tree with error dots, help, theme (system and Relearn variant), narrow stack.
  Bundle 526 kB / 179 kB gz vs 517 / 175.
- ✅ 🔍 Stop: longest run 2.0 s (first, with fetch and compile). No Stop button needed.
- ✅ 🔍 Memory: 46–156 MB per run, each run a fresh instance, so no growth in the worker. Nothing to do.

## Appendix B: found during the migration

- ❌ Library bug since v0.1.0: drawer chips lose their severity colours. `.pg-pill-*` sit in `pg.base`; the unlayered
  `.pg-root :where(button, .pg-btn)` beats them. Fix ready in the library (uncommitted): pills move out of the layer,
  after the button rules; a browser test fails without it. Affects go-yaml and codescan too.
- Pre-existing, not ours: polymorphism + CLI gives 7 type errors (generator bug); `playground.md` line 44 uses
  `{{< relref >}}` where Hugo wants `{{% relref %}}` (two warnings, on master too); the toolbar brand wraps to three
  lines under ~1000 px, and under ~820 px the right end of the toolbar overflows.
- The noscript line lost its link to Install: `params.playground.noscript` is config, so no `relref`.

## Appendix A: open points

- ✅ PR target: `master`, now that v0.38.0 is out. (Was: `release-v038` exists only on `fredbi/go-swagger`, so a PR on `go-swagger/go-swagger` cannot target it.
  Options were to wait for #3597 and target `master`, or PR into the fork.)
