> [!NOTE]
> Last revision: 2026-12-22 — all merged. Left: bump runtime in go-swagger after its next release.

# `swagger serve`: several specs, page title, no browser

## Summary

Three enhancements kept from PR #2849 (2022, never reworked), implemented from scratch:

1. `serve` keeps running when it cannot open a browser
2. the page title comes from the spec
3. `swagger serve a.yaml b.yaml` serves several specs, with a selector in the page

Decided (Fred, 2026-12-22): one `--flavor` applies to all the served specs. The work has its own branch and worktree, and merges to
`master` before `release-v039`.

## Context

Checked on master `9b94a82d7`:

* Without `DISPLAY`, `serve` exits with code 1 and `no screen found`. Reported from containers in #1923 and #2656. Today the docs
  tell users to pass `--no-open`
* The page title is always "API Documentation": `serve` does not call `docui.WithUITitle`
* `serve` ignores every argument after the first, without an error

What each UI can do with several specs:

| UI | Selector | Source |
|---|---|---|
| Swagger UI | built in: `urls: [{url, name}]`, shown by the top bar. Names and URLs must be unique | its configuration docs |
| Redoc 3 | none in the HTML deployment docs: `<redoc>` has one `spec-url` | redocly.com, HTML deployment page |
| RapiDoc | `<rapi-doc>` has one `spec-url`. Not checked further | the `docui` template |

So Redoc, the default flavor of `serve`, needs a selector that we write.

Prototype, checked in headless Chromium (Redoc 3.4.2, Redoc 2, RapiDoc, Swagger UI 5.36.0, the current version):

* The four pages open the spec named in the query `?urls.primaryName=`. Swagger UI reads this query itself, ours copies it: the same
  link works with each flavor
* Redoc documents `scroll-y-offset` for a fixed header above the page. The sidebar also needs the CSS variables `--navbar-height` and
  `--navbar-stack-height`, which are internal to Redoc 3
* Redoc 3: a link to an operation scrolls to the right place, under the bar

Runtime v0.35.0 came out on 2026-12-21. `master` of go-swagger pins v0.34.1, `release-v039` pins v0.35.0. go-swagger pins released
versions only, so item 3 needs one more runtime release. Items 1 and 2 do not. runtime#316 (closed) asked for the list of specs.

## Trajectory

> One go-swagger PR for everything, merged with its separate commits (Fred, 2026-12-22).

1. ✅ **go-swagger**: items 1 and 2, committed on `feat/serve-enhancements`, local
2. ✅ **runtime**: `WithSpecURLs`, released in v0.35.1
3. ✅ **go-swagger**: pin the new runtime release in `go.mod`, on the same branch
4. ✅ **go-swagger**: several specs in `serve`, merged

## Actions

### 1. go-swagger: browser and title

1. ✅ `Execute`: log the error of `webbrowser.Open` and the URL to visit, keep serving
2. ✅ Pass `info.title` to `docui.WithUITitle`. Keep the default title when it is empty. With `--watch`, the title follows the spec
3. ✅ Tests [🏁]: a spec whose title contains HTML; no `DISPLAY`
4. ✅ Docs [📚]: `serve` page, `install-docker.md` and `faq_documenting.md`, which say that `serve` fails without a browser

### 2. runtime: `docui`

1. ✅ **Prototype** [🧪]: checked by Fred (2026-12-22)
   * Does the Redoc sidebar, which stays in view on scroll, leave room for a bar above it?
   * Do links to an operation (`#...`) still work after a change of spec?
   * Same page with `WithRedocV2`, and with RapiDoc
2. ✅ Option `WithSpecURLs`, a list of name and URL, for the three UIs
   * Swagger UI: `urls` in the template
   * Redoc and RapiDoc: our selector, a `<select>` that reloads the page with the chosen spec in the query. A bookmark then opens
     the same spec
   * Without the option, or with one spec, the page does not change by a single byte
   * `SpecURL` is set to the first spec, so that templates passed to `WithUITemplate` keep working
3. ✅ Tests [🏁]: the output without the option against the current one; names with HTML and JavaScript; duplicate names
4. ✅ Docs [📚]: `usage/standalone/doc-ui.md`

### 3. go-swagger: several specs

1. ✅ `serve` accepts several arguments. All use the same `--flavor`, `--flatten`, `--base-path`
2. ✅ One `docui.ServeSpec` per spec, chained. The specs keep the order of the command line, and the first one is the default
3. ✅ `--watch` watches the files of all the specs. If one of them does not load, the server keeps all the previous versions
4. ✅ `--no-ui` prints the URL of each spec
5. ✅ Tests [🏁]: two specs with the same title and version, two files with the same name in different folders, `--watch` on each spec
6. ✅ Docs [📚] and usage page

## Decisions (Fred, 2026-12-22)

* **Q1. URLs of the specs**: `/swagger.json` for the first, as today, and `/specs/{file name}.json` for the others, with a number when two
  files have the same name. A URL built from the title would change when the title is edited
* **Q2. Names in the selector**: `title version`, plus the file name when two specs have the same. `docui` adds a number as a last resort
* **Q3. Page title with several specs**: the title of the first spec
* Q4, one page per spec if the Redoc selector did not work: not needed

## Achievements

_None yet._

## Won't do

* ⛔ Code from PR #2849: it identifies specs by title and version, so two specs overwrite each other, and it picks the default spec at
  random from a map
* ⛔ `--auto-reload-specs`, polling: `--watch` does it on change. Remote specs are not reloaded: wait for a request
* ⛔ Graceful shutdown: a local doc server has nothing to save
* ⛔ `--spec-file`: arguments are enough. `--site-title`: the spec has the title
* ⛔ A copy of the UI middleware in go-swagger: it lives in runtime

## Appendix: pages that contact third parties

Checked on 2026-12-22 in headless Chromium, on pages served by `docui` v0.35.1 under a host name other than localhost:

| UI | Contacts, besides its assets | Turned off by |
|---|---|---|
| Redoc 3 | `otel.cloud.redocly.com/v1/traces`: usage telemetry | `disable-telemetry="true"` (tested) |
| Redoc 2 | nothing | |
| RapiDoc | nothing | |
| Swagger UI 5.36.0 | `validator.swagger.io/validator?url={spec URL}`: validation badge, not on localhost | `validatorUrl: null` (tested) |

Decided (Fred, 2026-12-22): both off by default. New `RedocOptions.Telemetry`, new `SwaggerUIOptions.SpecValidator`.
✅ Merged in runtime (#593), not released yet. No hurry for a release (Fred, 2026-12-22). go-swagger gets it with its next runtime bump.

✅ `go.sum` of `server-middleware`: fixed in runtime v0.35.1.
