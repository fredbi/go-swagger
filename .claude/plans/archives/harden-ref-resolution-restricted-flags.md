> [!NOTE]
> **Archived 2026-12-13** — done: `--restricted` and `--rooted` both work (verified 2026-12-08). The "blocked on upstream" notes below are obsolete.

# Plan: Harden $ref resolution — `--restricted` / `--rooted` flags + remote-ref validation warnings

**Branch:** `feat/security-follow-up` — commits `a2a0219f` (initial wiring) + `c8630b4d` (global-loader fix; "hit a wall" WIP marker). Not yet on `master`.
**Status:** 🚧 partial — `--restricted` ✅ works; `--rooted` ⏸️ **blocked on upstream** (go-openapi/spec + analysis)
**Owner:** Fred (+ Claude)
**Created:** 2026-06-10
**Last updated:** 2026-06-11

Status legend: ⬜ todo · 🚧 in progress · ✅ done · ⏸️ blocked · ❌ dropped

---

## 0. Implementation findings (2026-06-11) — READ FIRST

A first pass wired both flags (commit `a2a0219f`) and a follow-up verified them
adversarially. Outcome:

- **`--restricted` ✅ works end-to-end** — after one fix (below). A remote `$ref`
  to a non-public address (e.g. `169.254.169.254`) is now refused **instantly at
  dial** during flatten, via `loads.RestrictedHTTPClient()`.
- **`--rooted` ⏸️ cannot be made usable from go-swagger alone.** It correctly
  *rejects* escaping/absolute refs, but it **also rejects legitimate in-root
  cross-file local refs**, making it useless for real multi-file specs.

### The fix that made `--restricted` work (committed in `c8630b4d`)

The options in commit `a2a0219f` were attached to the **per-document** loader
(`loads.WithLoadingOptions`). That loader only governs the initial root-document
read and `Document.Expanded()` — **neither of which codegen uses**. Codegen
resolves `$ref`s through `analysis.Flatten`, which resolves through the
**package-global** `spec.PathLoader`. So the committed options guarded the one
read that is *not* the attack surface; every transitive `$ref` was unprotected
(verified: metadata endpoint was actually contacted, 14 s hang).

Fix added in `generator/spec.go`: `specAnalyzer.installSecurityLoaders()` builds
a confined global loader chain from the same options (granular: `--rooted` and
`--restricted` stay independent) via `loads.SetLoaders` +
`NewDocLoaderWithMatch`, called once at the top of `validateAndFlattenSpec`.
No revert/defer — the CLI installs once and exits (per Fred). This also covers
`validate.Spec` (`spec.go:255` resolves via the global loader too).

### Why `--rooted` is blocked — two independent upstream shortcomings

Verified by direct experiment (Go 1.26, `os.Root`):

1. **`os.Root` rejects *every* absolute path**, even one pointing *inside* the
   root (`path escapes from parent`). It only accepts root-relative paths.
2. **`go-openapi/spec` (expander)** resolves every relative `$ref` to an
   **absolute** path (against CWD) before calling `PathLoader`. So a cross-file
   local ref `defs.json` → `/abs/cwd/defs.json` → `os.Root` rejects it. This
   breaks `loads.Document.Expanded()` itself, **even when CWD == root**.
3. **`go-openapi/analysis`**: `FlattenOpts` has **no `PathLoader` field**;
   `ExpandOpts()` hardcodes `PathLoader: nil`. There is no way to inject a
   per-operation confined loader — flatten can *only* use the global
   `spec.PathLoader`. (This is also why per-document options never reached
   codegen.)

Net: `--rooted` works for same-document refs (`#/definitions/X`) and correctly
blocks escaping/absolute refs, but **legitimate in-root cross-file local refs
always fail** until upstream changes land.

### Upstream work required before re-integrating `--rooted`

- **`go-openapi/swag` `loading`**: make the `os.Root` `ReadFileFunc` relativize
  an absolute path that falls under the root (`filepath.Rel`, reject only on
  `..`) instead of rejecting it outright. *Necessary but not sufficient.*
- **`go-openapi/spec`**: the expander must not hand absolute paths to a
  root-confined loader — resolve relative refs relative to the root/base, not CWD.
- **`go-openapi/analysis`**: add `PathLoader` (or loading-options) plumbing to
  `FlattenOpts`/`ExpandOpts()` so a confined loader can be injected per-operation
  rather than relying on global mutation. (Removes the need for the
  `SetLoaders` global hack on the go-swagger side, too.)
- Then: bump deps here, apply the `normalize()` fix (do **not** absolutize the
  spec path when `--rooted` is set — make it root-relative), un-gate `--rooted`,
  add the cross-file fixture tests.

### go-swagger follow-ups deferred with `--rooted`

- `generator/prepare.go:195` `normalize()` does `g.Spec = filepath.Abs(pth)`,
  which feeds `os.Root` an absolute (→ rejected) path. Must be root-relative
  when `--rooted` is set.
- The `--rooted` flag help typo (`\t` in the description) is fixed in tree.
- Tests: keep them to what works for now (`--restricted` remote-blocked,
  `--rooted` escape-rejected, same-file resolves); add cross-file once upstream
  lands.

---

## 1. Context & relationship to prior work

This is the **second round** of untrusted-spec hardening. The first round
(branch `fix/sanitize-gen-code`, shipped) closed *code-injection* sinks — a
hostile spec can no longer inject Go into the generated **artifacts**
(identifiers, struct tags, comments, CLI string literals), and the README /
docs now warn users to review untrusted specs.

That first round deliberately left two exposures as **inherent, not fixable at
the sink**, and called them out in the `## Security` doc note:

1. **Remote `$ref`s** — a spec can pull in documents over the network or from
   absolute local paths during loading/flattening.
2. **`x-go-type`** — a spec can name an arbitrary importable package.

This round addresses (1): give users *control* over what the loader is allowed
to reach, and *warn* by default when a spec reaches outside its own document.
(`x-go-type` stays a documented, opt-in capability — out of scope here.)

The upstream building blocks already exist (added, but **not enabled by
default**, in `go-openapi/swag`'s `loading`/`netutils` packages and
`go-openapi/loads`; a new check in `go-openapi/validate`). This plan is about
**wiring them into the `swagger` CLI** and documenting them.

> ⚠️ Confirm the exact upstream option/function names and minimum versions at
> implementation time. Observed at planning time: `swag/loading` exposes
> `WithFS(fs.FS)` (rooting) and `WithHTTPClient(*http.Client)` (network control)
> on v0.26.0; the dedicated restricted/rooted convenience options and the
> `validate` remote-ref check may require a dependency bump. **First task of the
> session: pin the versions that carry the final APIs.**

---

## 2. Goals / non-goals

**Goals**
- `--rooted` flag: confine all `$ref` resolution to the local directory tree
  rooted at the spec's location (or an explicit root). No escaping via `..`,
  absolute paths, or symlinks; no network.
- `--restricted` flag: forbid (or tightly constrain) remote network fetches
  during loading/flattening/expansion.
- A validation **warning** (on by default) when a `$ref` crosses a hostname
  boundary or reads an absolute local file path.
- Document all three, plus the residual `x-go-type` caveat already noted.

**Non-goals**
- Changing default *behaviour* of `$ref` resolution (back-compat: default stays
  permissive; the warning is informational only, not an error).
- Sandboxing `x-go-type` imports (documented, out of scope).
- A full content-security model / spec signing.

---

## 3. Stream A — `--restricted` and `--rooted` generate flags

### A.1 Scope of commands
Apply to every command that loads a spec and resolves refs:
`generate {server|client|model|operation|spec|cli|markdown}`, plus the
spec-processing commands that resolve refs: `flatten`, `expand`, `mixin`,
`validate`, `diff`. ⬜ confirm the full command set against
`cmd/swagger/commands/`.

### A.2 Flag semantics

| Flag | Meaning | Upstream option (confirm names) |
|---|---|---|
| `--rooted[=<dir>]` | Resolve refs only within `<dir>` (default: the spec's directory). Reject refs escaping the root or using the network. | `loading.WithFS(os.DirFS(root))` or upstream "rooted" option |
| `--restricted` | Disallow remote network loads (and absolute local paths). | restricted `*http.Client` via `loading.WithHTTPClient`, or upstream "restricted networking" option |

- `--rooted` implies `--restricted` (a root with no network).
- Both off by default → current behaviour, zero churn.
- ⬜ decide: are they orthogonal, or is `--rooted` a stricter superset? Lean:
  `--restricted` = no network; `--rooted` = no network **and** filesystem
  containment. Document the combination matrix.

### A.3 Integration points
- Thread the chosen `loading.Option`s (and/or `loads` options) from CLI flags
  down to **every** spec-load site. ⬜ inventory: `loads.Spec` / `loads.Embedded`
  / analysis (`flatten`/`expand`) call sites in `cmd/` and `generator/`.
- Centralise: a single helper that turns `(restricted, rooted, root)` into the
  loader options, used everywhere, so we don't miss a load path (same lesson as
  the comment-sink sweep — one chokepoint, not N).
- Plumb through `GenOpts` so `generate` commands and the programmatic API both
  honour it.

### A.4 Tests
- Fixtures with: a remote `$ref` (http), an absolute-path `$ref`, a `..`-escape
  `$ref`, and a same-dir `$ref`.
- Assert `--restricted`/`--rooted` **reject** the first three and **allow** the
  last; assert default (no flags) still resolves all (back-compat).
- Reuse the `generate_harness` style (temp module, real generation).

---

## 4. Stream B — remote-ref validation warning (on by default)

### B.1 Behaviour
- `go-openapi/validate` now reports a **warning** (not an error) when a `$ref`:
  - points to a **different hostname** than the root document, or
  - reads from an **absolute local file path**.
- This is **on by default** in `swagger validate` and in the implicit
  validation that runs before `generate` (unless `--skip-validation`).
- It is a *warning*: it never fails generation by itself. Users who want it to
  be fatal can combine with existing strict/warn-as-error handling. ⬜ confirm
  go-swagger's warning surfacing path (it already prints validation warnings).

### B.2 Integration points
- ⬜ confirm the new check ships in the pinned `validate` version and is emitted
  through the existing `Result.Warnings` channel that `swagger validate`
  already renders.
- Ensure `generate`'s pre-validation surfaces these warnings (it should, for
  free, if it already prints warnings).

### B.3 Tests
- Spec with a cross-host `$ref` and one with an absolute-path `$ref` → assert the
  warning text appears; assert exit code unchanged (still success).

---

## 5. Stream C — documentation

- Expand the `## Security` section (README.md + docs/_index.md) added in round 1
  with a short "**Controlling `$ref` resolution**" subsection covering
  `--restricted` / `--rooted` and the default warnings.
- New docs page (or extend an existing generate page) under `docs/` describing
  the flags, the combination matrix, and the warning, with examples.
- Cross-link from the `$ref` bullet of the round-1 security note.
- ⬜ update CLI command help text (`go-flags` descriptions) for the new flags.

---

## 6. Sequencing (proposed)

1. ⬜ **Pin deps** carrying the final upstream APIs; record exact option names here.
2. ⬜ **Stream B first** (warnings) — smallest, on-by-default, no flag plumbing;
   validates the upstream check is wired and gives immediate user value.
3. ⬜ **Stream A** — the loader-option chokepoint helper, then thread flags
   through `GenOpts` and all load sites; tests.
4. ⬜ **Stream C** — docs + help text, once behaviour is settled.
5. ⬜ Add a `restricted-refs` adversarial fixture set to the existing sanitize
   harness if it fits (remote/absolute/escape refs).

---

## 7. Open questions (resolve at session start)

- ⬜ Exact upstream API surface + min versions (`swag`, `loads`, `validate`).
- ⬜ `--rooted` default root: spec dir vs cwd vs explicit-required?
- ⬜ Orthogonality of `--restricted` vs `--rooted` (matrix).
- ⬜ Should the validate warning also flag relative `..`-escapes, or only
  cross-host / absolute? (Stream B vs A overlap.)
- ⬜ Back-compat: confirm nothing currently *relies* on remote refs in CI
  fixtures that would start warning noisily.

---

## 8. Resumption checklist (post-2026-06-11 pause)

`--restricted` is functionally done on `feat/security-follow-up`; `--rooted` is
parked. To resume, work the upstream items first (Section 0 has the detail):

**Upstream (must land + tag before un-gating `--rooted`):**
- ⏸️ `go-openapi/swag` `loading`: `os.Root` `ReadFileFunc` should relativize an
  absolute path under the root instead of rejecting it (`filepath.Rel`, reject
  only on `..`). *Necessary but not sufficient.*
- ⏸️ `go-openapi/spec`: expander must resolve relative `$ref` relative to the
  root/base, not CWD — i.e. stop handing absolute paths to a confined loader.
- ⏸️ `go-openapi/analysis`: add a `PathLoader` (or loading-options) field to
  `FlattenOpts`, threaded through `ExpandOpts()`. This also lets go-swagger drop
  the `loads.SetLoaders` global-mutation hack and inject a confined loader
  per-operation.

**go-swagger (after the upstream bumps):**
- ⬜ `normalize()` (`generator/prepare.go:195`): when `--rooted` is set, make
  `g.Spec` root-relative instead of `filepath.Abs` (else `os.Root` rejects the
  root spec itself).
- ⬜ Reconsider whether to keep the `installSecurityLoaders` global hack or
  switch to per-operation `FlattenOpts.PathLoader` once analysis exposes it.
- ⬜ Un-gate `--rooted`; add cross-file local-ref fixtures (in-root resolves,
  escape rejected) on top of the `--restricted` remote-blocked test.

**Tests to add now (cover what already works on `feat/security-follow-up`):**
- ⬜ `--restricted`: remote `$ref` to a non-public address rejected at dial.
- ⬜ `--rooted`: escaping/absolute local `$ref` rejected; same-document `$ref`
  still resolves (no false positive). Use `t.Cleanup(loads.SetLoaders)` to undo
  the global loader mutation between cases.
- ⬜ Default (no flags): all refs still resolve (back-compat).

> Note: validate (Stream B warning) and the wider command set (flatten/expand/
> diff/mixin/validate) remain unwired — `--restricted`/`--rooted` are currently
> codegen-only. The global-loader fix happens to also confine `validate.Spec`
> when run inside generation, but the standalone `validate` command does not yet
> expose the flags.
