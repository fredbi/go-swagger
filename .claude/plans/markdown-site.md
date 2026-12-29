> [!NOTE]
> Last revision: 2026-12-14 — command, templates, tests and usage page committed (`0749e4a6f`). The example is merged (examples#171, 2026-12-20). Facts marked "tested" come from throwaway
> experiments with Hugo v0.153.3 and go-flags v1.6.1.

# Multi-page markdown for Hugo: `generate markdown site`

## Summary

`swagger generate markdown site` writes a folder of markdown pages that Hugo can build: one page per operation, one per model, and
an index page per folder. Pages hold plain markdown, front matter and Hugo's built-in shortcodes only, so any theme can render them.

The templates are a new set, separate from `markdown/docs.gotmpl`, and walk the same `GenApp` model. Users who want more than the
neutral pages override the templates. An example in `go-swagger/examples` shows how.

`generate markdown` (one file) does not change.

## Context

From Fred (2026-12-14): same base command or a subcommand; another entry point in `generator`, with a target folder; a new set of
templates; no assumption on the theme; neutral enough to adapt later to other generators such as Jekyll.

What exists already:

* The renderer has the sections we need: `application`, `operation_groups`, `operations`, `models`. For markdown, the last three are
  empty today. Path templates (`templates/filepaths/`) place one file per item, and a `layout:` in the config file can replace them.
* `mdAnchor` gives stable ids (`#model-pet`, `#addpet-200`). They can serve in both commands.

What does not work as it is:

| # | Fact | Consequence |
|---|---|---|
| 1 | Hugo leaves `[Pet](../models/pet.md)` as it is, and the link is dead (tested on v0.153.3). relearn resolves it, and so does Hugo from v0.171.0 (new default `useEmbedded: fallback`) | plain `.md` links (Fred, 2026-12-14); the usage page documents the setting for older versions |
| 2 | `relref` fails the build when the page is missing (tested): `REF_NOT_FOUND` | not used: our links come from the page index, and the tests check them |
| 3 | `relref "models/pet.md"` fails from a page in another folder (tested) | a link depends on the page that holds it |
| 4 | A description holding `{{< foo >}}` breaks the Hugo build (tested) | escape shortcodes in the text of the spec |
| 5 | Hugo drops raw HTML by default (tested), and `mdBlock` writes `</br>` in tables: words get glued together | no HTML in these pages |
| 6 | `PET.md` and `pet.md` give one page, without a warning (tested). macOS and Windows have one file | make file names unique |
| 7 | A model named `Index` gives `index.md`: Hugo then hides the other pages of the folder (tested) | reserve that name |
| 8 | The renderer mangles file names for Go: `_index` becomes `index`, `user_test` becomes `user_test_swagger` (tested) | no mangling here |
| 9 | `GenOperationGroup` has a Go package name (`pet_store`), not the tag (`Pet Store`) | find the tag for titles |

## Design

### 1. Command

```
swagger generate markdown site -f swagger.yml -t ./content/api
```

* `site` is a subcommand of `generate markdown`, and `generate markdown` still runs alone (`subcommands-optional`, tested).
* `site` **uses the options of its parent** instead of declaring them again. With two copies, `generate markdown -f x.yml site` loses
  `-f` silently, and `--help` lists every option twice (both tested).
* `--target` is the folder. `--output` means nothing here: an error when it is set.
* `--markdown-anchors` defaults to `attributes` for `site`, because Hugo reads `{#id}` by default.
* ❌ A spec file named exactly `site`, given as an argument, now needs `-f site`. I accept that.

### 2. Pages

```
content/api/
  _index.md                     title, description, version, license, contact, security schemes
  operations/
    _index.md                   table of all operations
    pet/
      _index.md                 description of the tag, table of its operations
      add_pet.md                one operation: parameters, responses, its inlined models
  models/
    _index.md                   table of models
    pet.md                      one model, with its inlined models
```

* An operation with several tags has one page, under its first tag, as in generated code.
* Operations without a tag go directly in `operations/`, as in generated code. Changed from `operations/default/` in the first draft.
* The spec lives in one folder, so a site can hold several APIs, or add one to its existing pages.
* We write no `hugo.yaml` and no layout: the user owns the site.

**Front matter**: `title`, `linkTitle`, `description`, `weight`, and `params` with the facts a layout may want (`kind`, and for an operation
`method`, `path`, `operationId`, `tags`). These are standard Hugo keys. Strings are written as JSON strings, which YAML accepts.
`weight` follows the order of the generated model, so menus sort the same way with every theme.

### 3. Links

Before it renders, the generator computes the path of every page with the path templates, and keeps an index: kind and name → page and
anchor. Templates then ask for a target:

* `pageRef "model" "Pet"` returns `../../models/pet.md#model-pet`, relative to the current page, or `#model-pet` on the same page.
* `markdown/site/link.gotmpl` writes a plain `[Pet](../../models/pet.md)`. Every link between pages comes from it. A Jekyll set would replace
  the front matter and the escaping. `Ref` escapes the path, for layouts with blanks or parentheses in file names.

Two benefits: links stay right when a user changes the folders with custom path templates, and the index gives file names that are
unique (rows 6 and 7): `pet.md`, then `pet-2.md`, in a stable order.

`pageRef` needs to know the current page. Pages are rendered one after the other, so the renderer holds it, and `--parallel` has no
effect on this command. The alternative is to pass the page with `dict` through every recursive template: heavier for people who write
templates, and markdown needs no speed (no Go formatting).

### 4. Templates

```
templates/markdown/site/
  index.gotmpl  operations.gotmpl  group.gotmpl  operation.gotmpl  models.gotmpl  model.gotmpl     one per kind of page
  frontmatter.gotmpl  link.gotmpl  schema.gotmpl  params.gotmpl  responses.gotmpl                  shared parts
templates/filepaths/markdown/site/…                                                                where each page goes
```

* Small files on purpose: a user overrides `operation.gotmpl` or `link.gotmpl` alone, with `--template-dir`.
* Each page template receives the page (kind, title, weight), the whole `GenApp`, and its own item. An operation page can then show the
  host, or the description of its tag. Today a `GenOperation` cannot reach the `GenApp`.
* `docs.gotmpl` stays as it is: moving its parts into shared files would break those who override it.

### 5. Generator

`GenerateMarkdownSite(modelNames, operationIDs, opts)`, with the option `ForMarkdownSite()`. It builds the `GenApp`, builds the index, then
walks the sections. It does not go through `Generate()`, which needs a Go module in the target.

Pages of removed operations stay in the folder, as with generated code. The docs tell the user to empty the folder first.

## Trajectory

1. ✅ Review of this design with Fred
2. ✅ Command and entry point: subcommand, `GenerateMarkdownSite`, page index, `pageRef`, file names
3. ✅ Templates
4. ✅ Tests [🏁]
   * every link points at a page and an anchor that exist, on the specs of `TestMarkdownAnchors` and on one fixture with rows 4 to 9
   * build these sites with Hugo by hand, default config and no theme: no error, no warning
   * overrides: `link.gotmpl` alone, and a `layout:` with other folders
5. ✅ Docs [📚]: usage page, section in the docgen guide. No separate guide: the usage page covers it. Nothing to migrate
6. 📝 Example in `go-swagger/examples`, as an introduction to custom templates [📚]. Design below, for review

### Design of the example

```
markdown-site/
  README.md            the two commands
  swagger.yml          a petstore
  neutral/             built-in templates. Plain .md links: GitHub shows these pages as they are
  relearn/             same spec, custom templates and layout
  templates/markdown/site/*.gotmpl      only the templates that we change
  config.yml           the changed layout
```

* Steps of the guide, from small to large: (1) generate, no template; (2) one small template: the HTTP method as a colored badge;
  (3) `response.gotmpl`: one tab per response; (4) required authentication in a `notice`; (5) other folders, with `layout:`.
* **In the doc site**: a new page `guides/customizing-codegen/markdown-site.md`, and `relearn/` mounted below it in `hugo.yaml`. Readers
  browse the real result. `neutral/` is not mounted: the page links to it on GitHub. This avoids two copies of the petstore in the menu.
* Versions: Hugo v0.153.3 and relearn 9.0.3, pinned in that repo. So `notice`, not `callout`, until the Hugo upgrade.
* Regeneration: two more commands in `hack/tools`, which empties both folders first.
* ❌ CI there installs `swagger@master`, so the example can be merged only after PR #3597. Until then: a branch, generated with the
  worktree binary.

## Actions

Decided with Fred (2026-12-14):

1. ✅ One page per operation, one folder per tag. Same options as the codegen commands: `--tags`, `--skip-tag-packages` (no tag folder),
   `--operation`, `--model`
2. ✅ The example uses relearn, so that our doc site can integrate it
3. ✅ No "Go type" column in the neutral pages for now

Left:

1. ✅ Committed as `0749e4a6f`, not pushed. Page links tested with Hugo v0.172.3 without any setting: 9,715 pages, no dead page link
2. ✅ Links from the first page to the operations, the tags and the models, for plain markdown viewers (asked by Fred). Committed
   `910fbe11f`. `pageRef` takes `tag` and `page` too
3. ✅ Authentication of the operation pages: `05b52565a`. 🔍 `docs.gotmpl` (single file) still leaves out inherited requirements, and mixes up
   "A and B" with "A or B"
4. ✅ Examples repo: `markdown-site` merged, examples#171 (2026-12-20).
   ✅ The doc site builds again: go-swagger/examples#164, merged 2026-12-14. Check the `lines` of the guides after each regeneration: they
   drift without an error. 🔍 The edit links lack `docs/doc-site/` on every page
5. ♥️ The help of `site` lists `--output`, which it rejects

## Achievements

* ✅ `generate markdown site` (2026-12-14) ⭐⭐. 403 specs of `testdata` generate 9,715 pages, and Hugo builds them without error. Every
  dead link comes from the text of a spec. 46 specs fail to generate, before any page is rendered
* ✅ Checked with relearn: no warning, menu and breadcrumbs work

* ✅ Facts 1 to 9 checked before the design (2026-12-14)

## Appendix: open points

* ✅ Solved as described, with a fixture. Shortcode escaping (row 4): `{{</* foo */>}}` works in text and in code, but needs the closing `>}}`. An HTML entity works for a lone
  `{{<`, in text only. Fixture needed for both
* ✅ Line breaks in tables (row 5): replaced by a space. Long descriptions lose their paragraphs there
* 🔍 This adds a page index and literal file names to the renderer: two more lines for the `genapp` gap list
* ♥️ Jekyll: not in v0.38.0
