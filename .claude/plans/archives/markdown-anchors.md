> [!NOTE]
> **Archived 2026-12-13** — done. Not checked: link behaviour on a file rendered by GitHub itself. ♥️ if asked: kramdown slugs, `--markdown-anchors=none`.
> Last revision: 2026-12-10 (implemented)

# Markdown anchors

## Summary

`swagger generate markdown` puts every link target in an inline `<span id="...">` inside the heading. Renderers that
strip or escape raw HTML fold the span into the heading's own slug (`#span-iduserspan-user`) and every internal link
misses (#2612). We replace the spans with plain markdown and add the command's first knob:

```
--markdown-anchors=github|attributes   (default: github)
```

* `github`: no explicit ids. Headings hold only names we control; links use a `slugify` func that matches the auto
  ids of GitHub, GitLab, VS Code and Hugo (default `autoHeadingIDType: github`).
* `attributes`: `{#id}` on headings, ids as today, free-text headings. For Hugo (on by default), Pandoc,
  kramdown/Jekyll, MkDocs `attr_list`.
* The `<span>` output is dropped. Ships in v0.38.0; release notes must say anchors change.

## Context

Decided with Fred (2026-12-10): default `github`, drop `html`, value name `attributes` (names the syntax, not a
renderer).

Today (`generator/templates/markdown/docs.gotmpl`), ids and heading text disagree, so auto ids alone cannot replace
the spans:

| Target | id today | heading today | GitHub auto id |
|---|---|---|---|
| model | `user` | `User` | `user` |
| operation | `add-pet` | `Add a new pet to the store (*addPet*)` | `add-a-new-pet-to-the-store-addpet` |
| response | `add-pet-405` | `405 - Invalid input` | `405---invalid-input` |
| response schema | `add-pet-405-schema` | `Schema` | `schema`, `schema-1`, … |
| inlined model | `pet-category` | `**PetCategory**` (bold, no heading) | none |
| tag | `tag-pet` | `pet` | `pet` |

Ids come from `dasherize` (`mangler.CommandName`). Existing defects, in both modes:

* an operation `user` and a model `User` both get id `user`;
* inlined models are bold text, so in `github` mode they have no id at all;
* the "All endpoints" tag headings (`###  pet`) collide with model `Pet` in `github` mode.

The slug problem ("the title can be just anything"): GitHub-style slugging lowercases, keeps letters (any script),
digits, `-`, `_` and spaces, turns spaces into `-`, and suffixes duplicates with `-1`, `-2`. Renderers agree on that
core and disagree on emoji, some punctuation, inline markup and duplicate handling. We avoid the disagreements
instead of emulating each renderer: in `github` mode a heading never contains free text (summaries, descriptions,
markup) and never repeats.

## Trajectory

1. 📝 Option plumbing
   * `GenOpts.MarkdownAnchors` (string enum), functional option, `--markdown-anchors` on `generate markdown`,
     config-file key. Reject unknown values. Default `github`.
2. 📝 Template funcs
   * `slugify`: GitHub-style slug, as above. Pinned by a table test with github-slugger's cases for the characters
     spec names can hold (unicode letters, `.`, `_`, `-`, spaces, digits first).
   * `mdAnchor`/`mdHeading` helpers (names TBD) so the template states "heading text + id" once and the mode picks the
     rendering: `### text {#id}` or `### text` with links to `#slugify(text)`.
3. 📝 Template rewrite (`docs.gotmpl`)
   > Decided 2026-12-10: in `github` mode a link target's heading is a kind label plus the Go name. Go names are
   > identifiers (slug = lowercase name) and the generator already makes them unique, so renderers cannot disagree
   > and never add `-1`. Labels keep kinds apart and away from the fixed headings.

   * `github` mode headings: `### Model: OwnerInfo` (`#model-ownerinfo`), `### Operation: PetsList`
     (`#operation-petslist`), `##### PetsList 200`, `###### PetsList 200 schema`, inlined `#### Model: PetCategoryInline`.
     Spec name, operationId, method + path and summary go on the line under the heading.
   * Tags: no label, no link points at them; a tag heading cannot clash with a labelled target.
   * `attributes` mode keeps today's heading text and `dasherize` ids; inlined models become headings too.
   * Every `](#...)` link goes through the same helper as its target.
   * Data behind the choice (424 swagger 2.0 specs in `testdata`): tag~model slug collisions in 37 specs, op~model in
     12, tag~op in 12; model names equal to a fixed heading slug (`version` ×6, `contact` ×2, `schema`, `license`,
     `tags`). "Prefix only on collision" rejected: adding a model would rename another target's anchor.
   * Today links and headings agree only through `dasherize` normalization (`Owner.Info` and `OwnerInfo` both give
     `owner-info`): auto ids need the exact heading text on the link side, which only knows the Go name.
4. 🏁 Tests
   * Generator test per mode on `testdata/enhancements/184` plus a fixture with the hard cases: `user` op vs `User`
     model, tag vs model, unicode and dotted names, inlined models, same status code in many operations.
   * A link checker in the test: collect every heading's id (explicit `{#id}`, or `slugify` of the heading text with
     duplicate suffixes), then assert every internal `](#x)` resolves. Guards against drift between links and targets.
   * 🔍 Render check: run the `github` output through goldmark (already a Hugo dependency, maybe not ours) with
     `autoHeadingIDType: github` and compare ids. Only if it adds no heavy test dependency.
5. 📚 Docs
   * `usage/generate_markdown.md`: the flag, and which renderer wants which mode.
   * Regenerate `usage/markdown/petstore.md` with `--markdown-anchors=attributes` (our site is Hugo with
     `parser.attribute.title: true`).
   * Release notes: anchors change in `github` mode; `<span>` output is gone; custom `docs.gotmpl` overrides are not
     affected.
6. 📝 Commit with `* closes #2612`.

## Actions

1. ✅ Collision scheme settled (step 3): labels + Go names.
2. ✅ Plumbing + `slugify` (`funcmaps.Slugify`, `MarkdownFuncMap`; mode resolved in `Prepare`, config `markdown.anchors`).
3. ✅ Template rewrite, link checker written first (`TestMarkdownAnchors`).
4. ✅ Docs, `petstore.md` regenerated with `attributes`. Committed 9765eff81 (`* closes #2612`).
5. 📝 Release notes: anchors changed (`#add-pet` → `#operation-addpet`, `#pet` → `#model-pet`), `<span>` output gone,
   inlined models are headings.

## Achievements

* ✅ Decided 2026-12-10 (second round): ids are the same in both modes (`#model-pet`, `#operation-addpet`, `#addpet-200`,
  `#addpet-200-schema`). Today's `dasherize` ids collided (`user` op vs `User` model), so "attributes keeps today's
  ids" was dropped. `mdAnchor` = `slugify(mdTitle(...))`; the mode only picks the heading layout (`mdAnchors`).
* ✅ Model headings use `.GoName` (an aliased definition's `.GoType` is its target's type). ⭐⭐
* ✅ Tags carry no id in either mode (no link points at them).
* ✅ Verified: link checker on 3 specs × 2 modes; Hugo render (defaults) resolves all 430 links of the same 6 documents
  and leaks no `{#`; our site's petstore page: 47 links, all resolve. Mutation (title from spec name) caught. ⭐⭐⭐

## Appendix: open points

* ❌ `github` mode changes every operation/response anchor; anyone deep-linking into generated docs on GitHub breaks
  once. Accepted, release notes.
* 🔍 GitHub prefixes ids with `user-content-` and relies on its JS for `#x` navigation; auto ids work, but check the
  link behaviour on a real GitHub-rendered file before release.
* ✅ Hugo: `attributes` needs `markup.goldmark.parser.attribute.title`, which Hugo enables by default (since v0.81).
  The docs only need to say not to turn it off.
* ♥️ Later, if asked: per-renderer tweaks (kramdown slugging differs), a `--markdown-anchors=none`.
