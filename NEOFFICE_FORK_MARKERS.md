# Neoffice fork markers — manifest

Every change we make to code we did not write carries a `//// Neoffice` comment
that says **why** (see `CLAUDE.md`, rule "mark every change to code that is not
ours"). At the next upstream merge, `grep -rn "////"` must give the complete map
of our intent versus theirs.

Some changes cannot carry a comment: a JSON DocType, an image, a `.po`, a
generated bundle, a symlink, an attribute in the middle of a multi-line opening
tag. **This file is their marker.** `scripts/fork_markers.py` (from
`bvisible/neoffice-ci`) treats a non-commentable file as marked once this
manifest names its full path, skips every artifact named in the first column of
an `| Artifact |` table, and accepts the marker of an attribute change on its
element, within three lines above the `<tag` line.

---

## wiki

`bvisible/wiki`, branch `version-15` · upstream `frappe/wiki`.

### The base, and how it was established

Do not trust the branch name: this fork does **not** descend from
`upstream/master`, and its merge-base with `upstream/develop` is not where our
divergence starts either. What actually happened:

| Fact | Value |
| --- | --- |
| **BASE** | `0a6025159289bcdaae26d727ada34764370ac765` — *"Merge pull request #730 from frappe/develop"*, 2026-07-28 |
| Where BASE lives | tip-of-the-line we merged: contained in `upstream/version-3` **and** in `origin/version-15` (`git merge-base --is-ancestor` says yes for both) |
| Why it is the true base | its tree (`5802a89b…`) is **byte-identical** to `upstream/develop`'s `df34ebf388` — the merge took upstream's tree wholesale, so `BASE..HEAD` is exactly our post-merge divergence |
| `upstream/master` | stale v2 line (tip `2372f85`, 2025-12-18); merge-base with us is `0432467`, 2025-11-24 — **not** our base |
| `upstream/develop` | tip `67fef5e` (2026-09-04); merge-base with us is `df34ebf388` = BASE's tree |
| `upstream/version-3` | tip `3ce7fe9` (2026-09-02), **36 commits ahead of BASE** — this is what the next merge brings |

The August 2026 "wiki v3" merge is commit `11c5340` (*merge: frappe/wiki v3.0.0
into version-15*), 493 upstream commits.

### Attribution — proof, not assumption

* `git rev-list origin/version-15 ^BASE` = **92 commits** (9 of them merges).
* **65** of those 92 are reachable from no upstream ref → genuinely ours
  (`git rev-list … --not --remotes=upstream`).
* The other **27** are upstream's, dated 2025-09-18 → 2025-11-24, all from the
  old `master` (v2) line, pulled into this branch by a later merge of
  `upstream/master`. They are divergence **from `version-3`'s point of view**
  and will conflict, so they are marked as such rather than claimed:
  `wiki/wiki/doctype/wiki_page/sqlite_search.py` (upstream `4885211`, *"fix: add
  retry logic to search"*) is the one that survived into a code hunk.
* `(cherry picked from commit …)`: **0** occurrences — nothing here is a
  backport.
* Authors of the 92: Jérémy Christillin 56 (+1), Rucha Mahabal 22,
  github-actions[bot] 4, neoservice 3, 18alantom / Rushabh Mehta / Sidhanth
  Rathod / Vishwajeet Singh Thakur / siduck / Daniel 1 each.
* `git blame` (without `-w`) was run on every unmarked hunk to source its
  reason; hunks whose blame lands on the merge commit `11c5340` are
  conflict-resolution lines and say so.

### Counts

| | code hunks | marked | unmarked | non-commentable files |
| --- | --- | --- | --- | --- |
| **Before** (HEAD = `aeeba48`) | 168 | 85 | 83 | 7 |
| **After** | 168 | 154 | 14 | 7 (named below) |

The 85 pre-existing markers came with the v3 merge and the fixes that followed
it; they were kept verbatim. The 14 that remain are listed below — every one of
them is a place where a comment cannot physically go.

---

### Non-commentable files — this manifest is their marker

#### `wiki/wiki/doctype/wiki_space/wiki_space.json`

* **Added field `public_read`** (Check, default `0`, in the *Access control*
  section): *"Readable without an account"*. Requires
  `Wiki Settings.enable_public_wiki`; ticking it adds the Guest role to the
  space's role table, unticking removes it. This is the switch that makes a
  client wiki public — **the single most important divergence in this file**.
* **`field_order` re-shuffled** (general/navbar/logo/access-control blocks
  reordered, `main_revision` moved). This was desk form-builder drift, not a
  decision. **Resolved at the 3.3.0 merge (2026-10-03)**: the file is upstream's,
  byte for byte, plus `public_read` re-inserted after `access_control_section`
  (field object and `field_order` entry). Next merge: same recipe.
* Trailing newline: dropped at the 3.3.0 merge (upstream's file ends without one).

#### `wiki/wiki/doctype/wiki_settings/wiki_settings.json`

* **Added section `public_access_section`** + **added field `enable_public_wiki`**
  (Check, default `0`): *"Allow access without an account"*. Off by default —
  a fresh instance's wiki is private until someone says otherwise. It is the
  master switch above `Wiki Space.public_read`.
* **`field_order` re-shuffled** (`javascript` / `section_break_mmtu` /
  `feedback_tab` / `feedback_submission_limit` moved). Drift again — take
  upstream's order and re-insert the two new entries.

#### `wiki/wiki/doctype/wiki_group_item/wiki_group_item.json`

* **Added fields `published` and `allow_guest`** (Check, `default 0`,
  `fetch_from` `wiki_page.published` / `wiki_page.allow_guest`,
  `fetch_if_empty 1`, `in_list_view 1`). They surface the two flags in the *Wiki
  Sidebars* grid so a manager can publish or open a whole space from one screen.
  The write-back is `wiki/wiki/doctype/wiki_space/wiki_space.js` (marked there).
* `modified` bumped to 2026-02-23.

#### `wiki/wiki/doctype/wiki_page/wiki_page.json`

* `in_list_view: 1` added on **`published`** and on **`allow_guest`** — the two
  flags the sidebar grid needs.
* `make_attachments_public: 1`, `search_fields: "title"`, `row_format:
  "Dynamic"`, `modified` bumped: **framework re-serialisation**, not ours. Take
  upstream's values at the merge.
* Trailing newline added at EOF.

> **Merge advice for the four DocTypes above**: `public_read`,
> `enable_public_wiki`, `published` and `allow_guest` are field *additions* to
> core DocTypes. They belong in a fixture of Custom Fields (the way
> `neoffice_custom_fields` does it for erpnext), not in the upstream JSON —
> every upstream field edit conflicts with them today. Until that move, restore
> them by hand after each merge and check `field_order`.

#### `package.json`

* `"build"` is **gated**: it skips when `wiki/public/frontend/assets` already
  exists, unless `FORCE_REBUILD=1`. Instances have 4 GB of RAM and a real
  `yarn build` OOM-kills them; they pull the artifacts instead.
* Upstream's `"build"` is kept verbatim as **`"build:force"`**.
* `"_comment_neoffice"` is a dummy key holding the `////` marker, because JSON
  has no comments.

#### `neoffice-divergence.json`

Added file, generated. Inventory of every `//// Neoffice` marker block in the
tree; `scripts/neoffice-divergence.py` (also added, marked in its docstring)
fails CI when one disappears. Re-bless with
`python3 scripts/neoffice-divergence.py --update`. Nothing upstream to merge.

#### `wiki/locale/fr.po`, `wiki/locale/main.pot`

Added files: the French catalogue of the app and the reader (≈780 messages) and
the POT it is generated from. Upstream ships no `locale/` for this app. The tool
skips `locale/`; at a merge, regenerate the POT and re-run
`bench update-po-files` rather than resolving conflicts by hand.

---

### Committed build artifacts — mark the source, never the artifact

This fork uses **commit-the-build**: the instances pull compiled assets and never
run `yarn build`. The decision itself is marked at its source — `.gitignore`
(the lines that un-ignore them) and `package.json` (the gate). The artifacts
below carry no marker on purpose; a marker in them would be wiped by the next
build and silently turn the check red.

| Artifact | Built from |
| --- | --- |
| `wiki/public/frontend/**` (682 files: js, css, maps, fonts) | `frontend/` via vite, by `.github/workflows/build-frontend.yml` |
| `wiki/www/wiki-app.html` | same |
| `wiki/public/css/tailwind.css` | `wiki/public/css/main.css` via `yarn tailwind:build` |
| `wiki/public/css/frappe-ui-tokens.css` | `scripts/generate-public-theme.mjs`, via `yarn theme:generate` |
| `wiki/public/css/frappe-ui-prose.css`, `wiki/public/css/frappe-ui-code.css` | `scripts/generate-public-prose.mjs`, via `yarn theme:generate` |
| `wiki/public/js/wiki-highlight.bundle.js` | `frontend/src/public/highlight.js` via `frontend/vite.highlight.config.js` |

`wiki/public/css/neoffice-wiki.css` is **not** in this list: it is hand-written
reader CSS of ours, carries its own header marker, and is loaded by
`wiki/templates/wiki/layout.html` (marked there).

> `fork_markers.py` reads this table: every path in its first column (full path
> or glob) is skipped as build output. Name a new artifact here by its full
> path — a bare file name excuses nothing. Until neoffice-maintenance#354 the
> tool ignored the table, and the four stylesheets above were reported on every
> full-history run.

---

### Unreachable hunks — a comment cannot go there

A comment may never sit **between the attributes of a multi-line opening tag**.
For each hunk below, the marker is on the enclosing element instead, and the
hunk is named here. `fork_markers.py` accepts that placement as long as the
marker ends within three lines above the element's `<tag` line; this table is
for the reader.

| Hunk | Change | Marker lives on |
| --- | --- | --- |
| *(3.5.0 merge)* `header.html` `title=`, `feedback_widget.html` `placeholder=`, `mobile_header.html` `aria-label=` | **gone**: upstream translates these strings itself since 3.4.0 (#827); the files are upstream's | — |
| *(3.5.0 merge)* `ImageNodeView.vue` `:width` / `:style` / `@click` of `<img>` | **gone**: upstream's 3.4.0 image menu (caption, alignment, drag to resize, dark version) replaces our size buttons and lightbox; the read mode is server HTML with `image-viewer.js` | — |
| *(3.3.0 merge)* `frontend/src/pages/SpaceDetails.vue` — `:readonly` / `:spaces` of `<SpaceTreePanel>` | **gone**: upstream moved the space state into `stores/space.js` (`isReadonly` there covers git-synced and read-only users, our reader flag sets `canContribute = false`) and the switcher options come from `composables/useSpaceSwitcher.js`, so no attribute is ours any more | — |
| `wiki/frappe_wiki/doctype/wiki_document/wiki_document.py` canonical address (`_public_url`, `canonical_url` in `get_web_context`) | upstream builds it from the site's `host_name` (the hub's own name) | the manual under its own public host would be declared a copy of a page elsewhere: `wiki_canonical_host` (site_config) wins when set, unset = upstream | the `//// Neoffice` comments on `_public_url` and on the `canonical_url` line |
| `wiki/templates/wiki/includes/mobile_header.html` — the sheet's two tabs « Pages » / « On this page » (`sheetTab`, `tocItems`, `readHeadings()`, `goToHeading()`) | upstream's sheet holds the page tree only, and its header « On this page » dropdown reads `$root.headings` (which is the component itself) so it never shows: a phone could not jump to a section | the `{#- //// Neoffice` comment above the tabs and the `// //// Neoffice` comments in the component; styles `.neo-sheet-*` in `neoffice-wiki.css` section 9 |

### Not markable at all

* `wiki/public/node_modules` — a **symlink**, retargeted from an upstream
  developer's absolute path (`/Users/mdhussain/Frappe/benches/…`) to the
  relative `../../node_modules`. A symlink cannot hold a comment.
  ⚠️ Upstream has since **untracked this symlink entirely**
  (`6c5b6dc`, *"fix: untrack broken wiki/public/node_modules symlink"*): at the
  next merge, take the deletion — our fix becomes moot.

### Whitespace-only divergence — take upstream at the merge

* `.gitignore`, last line: trailing newline added (upstream ends the file
  without one). Marked, but there is nothing of ours to keep.
* `wiki/wiki/doctype/wiki_page/wiki_page.json` and `wiki_space.json`: same,
  trailing newline at EOF.

---

### Added files (no upstream equivalent)

Each carries a header marker unless noted.

| File | Purpose |
| --- | --- |
| `frontend/src/components/NeoCockpitBridge.vue` | mounts the shared Neoffice chrome |
| `frontend/src/components/NeoCockpitWikiSidebar.vue` | wiki flavour of the cockpit sidebar, falls back to upstream's `LibrarySidebar.vue` (was `Sidebar.vue` before 3.3.0) |
| `frontend/src/composables/useSpaceSwitcher.js` | the options of the space switcher in both headers (`SpaceSidebar.vue`, the non-compact header of `SpaceTreePanel.vue`) |
| `scripts/neoffice-divergence.py` | the divergence guard (docstring carries the marker) |
| `wiki/frappe_wiki/patches/init_public_read_from_guest_role.py` | seeds `public_read` from the existing Guest role |
| `wiki/frappe_wiki/patches/redirect_bare_wiki_route_to_app.py` | per-instance `/wiki` redirect |
| `wiki/frappe_wiki/doctype/wiki_revision_item/patches/add_revision_doc_key_index.py` | index on `(revision, doc_key)` |
| `wiki/public/css/neoffice-wiki.css` | reader styling (wider article, image sizes, captions) |
| `wiki/public/js/neoffice-images.js` | the reader shows an image between 400 and 1000px wide (a dialog, a panel) at 70% of its real size; loaded from `layout.html` (marked there). Needed because the editor's S/M/L/XL width is not written to the markdown |
| `frontend/src/components/tiptap-extensions/image-markdown-neoffice.test.js` | our image tests (#1085), next to upstream's `image-markdown.test.js` since 3.5.0 (both sides had added a file of that name) |
| `wiki/api/test_og_image_warm_up.py` | no OG card is warmed where Frappe has no card renderer (neither Chromium nor satori) |
| `wiki/public/js/neoffice-video.js` | a click on a clip opens it in a large window over the page (carries the playing position both ways); the browser's full-screen button is taken off the small player; markup of the window in `layout.html` (marked there), styles in `neoffice-wiki.css` section 8, one new msgid `Click to enlarge` |
| `wiki/frappe_wiki/patches/__init__.py` | **empty on purpose, unmarked** — a package marker, nothing to explain |
| `wiki/www/wiki-sitemap.xml`, `wiki/www/wiki_sitemap.py` | the sitemap of the public manual (only what a signed-out visitor can read, under `wiki_canonical_host`); the manual's host maps `/sitemap.xml` onto it |

### `.github/` — listed here, never marked

`fork_markers.py` skips `.github/` in both directions: it refuses added lines
there even when they are comments, so a header marker cannot be written. All
five workflow files are ours, with no upstream equivalent:

| Workflow | What it does |
| --- | --- |
| `build-frontend.yml` | builds the SPA on GitHub and commits the artifacts back (commit-the-build). Since 3.3.0 it first fetches `frappe/ui` (pinned commit) next to the repository: `frontend/package.json` links `@framework/ui` to `../../frappe/ui` |
| `fork-markers.yml` | this discipline, run on every push to `version-15` |
| `neoffice-divergence.yml` | runs `scripts/neoffice-divergence.py` on push and PR |
| `tests.yml` | fleet CI (wave 2) via `bvisible/neoffice-ci` |
| `upstream-preview.yml` | weekly bench on upstream `frappe`/`erpnext` (tracker #138) |

---

### The 3.3.0 merge (2026-10-03) — what moved in the divergence map

Branch `merge/upstream-v3.3.0` (merge of the tag `v3.3.0`, `04c3cacb`; merge-base with
our line `3ce7fe97`, the v3.1.0 era; 355 upstream commits, 23 conflicting files). Full
account: Obsidian `Neoffice/Wiki-Plateforme/30-Fusion-Amont-Du-Wiki-V3-3-0-Sur-Une-Branche-…`.

| Our change | Before | After the merge |
| --- | --- | --- |
| Reader branch of the SPA (published-only endpoints, no capabilities call, no Back / mode strip / settings for a reader) | `pages/SpaceDetails.vue`, `components/Sidebar.vue`, `components/SpaceList.vue`, `components/WikiDocumentPanel.vue` | `stores/space.js` (`isReader`, `publicInfo`, `switcherSpaces`), `components/SpaceSidebar.vue`, `components/SpaceTreePanel.vue`, `pages/SpaceDetails.vue`, `components/WikiDocumentPanel.vue`, `router.js`. `Sidebar.vue` and `SpaceList.vue` are deleted upstream: a non-author never loads the SPA (`wiki_app.py` redirects them), so the list shim has no screen left |
| Cockpit chrome | `layouts/MainLayout.vue`, `slot #sidebar` | `layouts/MainLayout.vue`, `slot #rail` (beside `SpaceSidebar` in the `#sidebar` slot) |
| OS-following theme | `composables/useTheme.js` rewritten, `DiffViewer.vue`, `MermaidBlockView.vue` | **upstream's**: frappe-ui `useColorScheme` does the same. Ours keeps a 4-line carry-over of `wiki-theme-pref` into frappe-ui's `theme` key |
| Space settings gear / action behind `can_write` | `SpaceTreePanel.vue` (`canManageTabs`) | `SpaceTreePanel.vue` and `SpaceSidebar.vue` (`spaceStore.canWriteSpace`) |
| v15 search re-index fallback | `wiki_sqlite_search.py`, `test_wiki_change_request.py` | **upstream's** (`e8dd2b8d`: `index_doc` directly, same as ours; `drain_search_index_queue` helper) |
| Orphan documents are not readable by anyone | `wiki_document.py` `check_space_access` | same, now over upstream's `get_space_name()` helper (upstream still returns early for orphans) |
| Published-only space switcher | `wiki_document.py` `_spaces_for_switcher` | same, plus `space_icon`, `space_color`, `avatar` (upstream's `space_mark` reads them) |
| Public sitemap | `wiki_sitemap.py` | same, now also leaves out `disable_indexing` pages |

New divergence that exists only because of Frappe v15 (every one is a bug on v15, none a choice):
`wiki/patches/update_desktop_icon_link.py` (v16 `icon_type` column), `wiki/telemetry_scan.py`
(`is_pulse_enabled` is v16), `wiki/api/search.py` (ambiguous `ORDER BY modified`), `wiki/tests/test_telemetry.py`
(a Guest is redirected by our `wiki_app.py` before the shell). Drop each at the move to v16.

### The 3.5.0 merge (2026-11-13) — what moved in the divergence map

Merge of the tag `v3.5.0` (`b7d60511`; merge-base with our line `04c3cacb` = v3.3.0; 342 upstream
commits, 33 conflicting files). Full account: Obsidian `Neoffice/03-DevOps/` (note of the 13.11 merge).
Measured with `fork_markers.py check --base v3.5.0 --head <merge> --upstream-base v3.5.0`: **0**
unmarked hunk. Baseline re-blessed: 287 marked blocks in 79 files.

| Our change | Before | After the merge |
| --- | --- | --- |
| Reader strings in `_()` (header, buttons, feedback, toc, mobile header, sidebar SPA half) | ours, marked line by line | **upstream's** (#827 translates the reader templates) |
| Page actions in the top bar (`pageActions` store, `wikiHeaderActions`) | `header.html`, `document.html` | **upstream's** quiet row above the title (#925: pencil, copy, `⋯` menu with PDF and AI); our reason (the split button pushed the heading) is gone with it |
| v15 guards: OG cards, `ORDER BY modified`, `update_desktop_icon_link`, `response_headers`, `requires-python` | ours | **upstream's** (3.4.0 "install and run on Frappe v15"; cards drawn by satori where Chromium is missing) |
| Published-only space switcher | `_spaces_for_switcher()` | **upstream's** `get_switcher_spaces()` (#861, same rule) |
| Search index idempotent on v15 | our `index_doc` override | upstream's `index_doc`, made conditional again (a rolled-back save keeps its row) |
| Staff tree cache field `<root>|with-private` (#2234) | cleared with the whole key | upstream clears per field: `clear_wiki_tree_cache` clears our field too |
| `get_wiki_tree` filtered for non-writers | ours | upstream's full-tree cache for writers, published-only tree per call for the others |
| Image class (`img-md`…) kept through a save (#1085) | `<img width class>` for any width or class | `<img class>` only when the image has a class; a width, an alignment or a dark version take upstream's `<picture>`; pre-merge `<img width>` still read; a resize drops a size class (`ImageNodeView.vue`, `sizedWidth`) |
| Vendored Pele (Mermaid replacement) | — | `wiki/public/js/third_party/pele/` (fleet nginx denies `/vendor/`); Mermaid removed upstream |

### The 3.7.0 merge (2026-12-11) — what moved in the divergence map

Merge of the tag `v3.7.0` (`4ddc7dc06`; merge-base with our line = v3.5.0 `b7d605113`; 243 upstream commits,
13 conflicting files). Measured with `fork_markers.py check --base <our tip> --head <merge> --upstream-base v3.7.0`:
0 unmarked hunk.

What upstream changed that matters to us:

- **The HTML rendered from page content is sanitized** (`wiki/wiki/markdown.py`, `nh3`, #928): an author of a page
  could no longer put a script into the page. Comes with the merge; `nh3~=0.3.7` joins `pyproject.toml` (it was
  already on osiris). Our reader templates render through the same function, so nothing of ours bypasses it.
- The search index holds what a reader sees (`_get_reader_text`, rendered HTML to text) and the patch
  `rebuild_search_index` rebuilds it once per site at the next `migrate`.
- v3.6 / v3.7: editing starts on Edit (the change request is named at submission), reordering pages in read mode,
  a whole space as one cached PDF, a page-title suffix per space, an apps switcher, `user_type` in the user info.

| Our change | Before | After the merge |
| --- | --- | --- |
| Mount the app after the French catalogue lands (`translationsReady`, 2026-08) | ours: `translation.js` returned the fetch, `main.js` awaited it | **upstream's**: `index.html` fetches the catalogue with the language of the page and `main.js` mounts on `window.translationsLoaded`; our function and its marker are gone |
| Brand title `Wiki Neoffice` | `index.html` | kept, next to upstream's new script (contract below) |
| Reader branch of the space store (`isReader`, `publicInfo`) | `liveTreeData` adapted the public tree node by node (`adaptReadonlyNode`) | `liveTree` feeds `publicInfo.data.tree` to upstream's `createTreeModel().applyServerTree()`, the same code as the editor's tree; `adaptReadonlyNode` and its `toPublished` import are gone |
| Reader branch of the document panel | `useStartEditing` returned a `request` for a naming dialog | upstream's `starting` flag; our `userStore` / `isReader` lines stay |
| `frappe.db.commit()` out of `migrate_to_wiki.py` (#2863) | removed by us, marker explaining | **removed upstream too**; the contract stays |
| Image menu label, upload error (i18n) | inline | upstream reformatted the menu: our `__('Replace image')` is in its multi-line form |
| Tests of the manual's ranking | `test_wiki_sqlite_search.py` (a file we added) | upstream added a file of the same name for its index tests: **theirs keeps the name**, ours moved to `test_neoffice_manual_search.py` |
| `make_attachments_public` of `Wiki Page` | `wiki_page.json` | kept (the JSON cannot carry a marker); `modified` follows upstream's date so a migrate re-syncs it |
| `patches.txt` | our block last | upstream's two new patches above, our block still last |

### What the next merge will fight over

> The paragraph below was written before the 3.3.0 merge (when `upstream/version-3`
> was 36 commits ahead of BASE). The merge settled the rows it names; the table stays
> as the list of files where our divergence sits, updated where the merge changed it
> (see the section above).

Files touched on **both** sides at the time (ours: 67 source files, theirs: 44):

| File | Upstream's change | Ours |
| --- | --- | --- |
| `frontend/src/composables/useTheme.js` | *(3.3.0: frappe-ui `useColorScheme`)* | upstream's file + a 4-line carry-over; expect a small conflict at most |
| `wiki/utils.py` | `dcc5592` *assign Wiki User role without triggering nested User.save()* | our early return that refuses the role to Website Users (WI-00297) — same function |
| `wiki/public/node_modules` | `6c5b6dc` *untrack the symlink* | our relative retarget — take the deletion |
| `wiki/templates/wiki/layout.html`, `document.html` | `1132fc8` *reader column widths on wide screens* | `neo-wiki-article` class + our CSS `<link>` + brand `<title>` + our `neoffice-images.js` and `neoffice-video.js` script tags + the `#video-viewer` window |
| `wiki/templates/wiki/includes/toc.html`, `sidebar.html`, `mobile_header.html` | `bbcc5b6` editor TOC, `6bbefb9` per-space tab flag | i18n wrapping |
| `wiki/templates/wiki/document.html`, `includes/header.html`, `macros/buttons.html` | page-actions menu (Edit / Copy, PDF, open in an AI) beside the title, logic in the `wikiPage` Alpine component | **03.10**: the logic lives in an Alpine **store `pageActions`** (`wikiPage` delegates to it) so the actions can sit in the top bar, which is outside `wikiPage`'s scope; `header.html` renders them with the same macros and gets `x-data="wikiHeaderActions"`; the in-article menu stays for 640–1023px (`lg:hidden`). `buttons.html`: the primary Copy label wrapped in `_()` |
| `wiki/templates/wiki/includes/sidebar.html` | the SPA half of the TOC (`updateToc`) hardcodes `On this page` | wrapped in `_()` — upstream's server-rendered half already was |
| `wiki/templates/wiki/includes/sidebar.html` (second hunk set) | sidebar fixed at `18rem`, titles cut to one line (`truncate`), fold button invisible until hovered | width from the CSS variable `--neo-sidebar-w` (18rem stays the fallback) set by a script before the sidebar paints from `localStorage['wiki-sidebar-width']`; drag handle `#wiki-sidebar-resize` (240–520px, double-click resets, arrow keys) at the end of the sidebar; its script; two new msgids in `fr.po`/`main.pot`. Titles wrap and the fold button is always faintly visible: `neoffice-wiki.css` section 7 |
| `wiki/templates/wiki/includes/toc.html` | `On this page` column, always drawn from `lg` (300px) | button `#wiki-toc-toggle` + a small script: between 1024 and 1499px the column is not drawn and the button opens the list as a panel (CSS in `neoffice-wiki.css`); `render_icon` import added |
| `wiki/public/css/neoffice-wiki.css` (our file) | `tailwind.css` ships `.prose { max-width: 65ch }` and no `!max-w-none` | `#wiki-content.prose { max-width: none }`, 100ch prose measure, article to 1440px, TOC 260px and hidden under 1500px, image viewer 94vw — **if upstream rebuilds `tailwind.css` with `!max-w-none` the first rule becomes redundant, not wrong** |
| `wiki/public/css/neoffice-wiki.css` (our file, images and figures) | a capture filled the whole article column (up to 1440px) while the text above it stopped at 100ch, about 940px | `#wiki-content img` and `figure` stop at `--neo-text-width` (100ch, the same variable as the paragraphs) and sit on the text's left edge; an `img-*` class still wins; a click opens the image large. Our own file: nothing to merge |
| `wiki/public/css/neoffice-wiki.css` (our file, tables) | the theme's `.prose table { table-layout: fixed }` (made for the editor, whose tables carry column widths) | `#wiki-content table:not(:has(colgroup)) { table-layout: auto }`: a markdown table sizes its columns by content again. Our own file: nothing to merge |
| `wiki/public/css/neoffice-wiki.css` (our file, table width and the text-width variable) | a table ran at the full article width (up to 1440px) while the text above it stopped at 100ch, and a font-relative custom property was re-resolved in each consumer's own font (a table stopped at 809px, the text at 944px) | `@property --neo-text-width` typed `<length>` (resolved once, inherited as pixels) and a table of up to five columns stops at it; six columns or more keep the whole article. Our own file: nothing to merge |
| `wiki/public/css/neoffice-wiki.css` (our file, Full HD layout and phones) | on a 1920px screen the article ran to 1440px with the text at 944px on its left: a 330px empty band before the right-hand column; the "On this page" entries wrapped on three lines; a table of several columns was squeezed on a phone | text 1000px, article 1100px centred from 1700px, the title line / previous-next buttons / footer line up with the text, "On this page" 320px from 1800px, tables scroll sideways inside their own box under 768px. Our own file: nothing to merge |
| `wiki/public/css/neoffice-wiki.css` (our file, clips) | the clips carry `width="720"` in their markup | `#wiki-content video` is as wide as the text (`--neo-text-width`), never wider, left-aligned like the captures; the click opens it large. Our own file: nothing to merge |
| `frontend/src/stores/space.js` | the space's resources, tree and capabilities (3.3.0 moved them here from `SpaceDetails.vue`) | the reader branch (`isReader`, `publicInfo`, `switcherSpaces`) |
| `frontend/src/components/SpaceSidebar.vue`, `SpaceTreePanel.vue`, `pages/SpaceDetails.vue` | the drill-in navigation (3.3.0) | reader gates (`!spaceStore.isReader`), `canWriteSpace` on settings, the space switcher |
| `frontend/src/components/WikiDocumentPanel.vue` | the page's single action row (3.3.0) | reader branch (`makeWikiDocResource`) + PDF button |
| `wiki/api/__init__.py`, `wiki/frappe_wiki/doctype/wiki_document/wiki_document.py` | v3 fixes | `allow_guest`, published-only endpoints, PDF, OG guard |
| `wiki/wiki/doctype/wiki_space/wiki_space.json` | field changes | `public_read` + reordered `field_order` |
| `.gitignore` | upstream keeps ignoring the build | we un-ignore it — **never take upstream's version blindly** |
| `package.json` (develop only) | script changes | the build gate |
| `wiki/patches.txt` (develop only) | new patches | our three patches |

---

## Auto-marked (fork-markers workflow)

- `wiki/wiki/doctype/wiki_feedback/wiki_feedback.json` — removed the `Guest` and `All` role permission rows (`create`, `write`): they opened the REST collection to any anonymous visitor or portal account, past the rate limit of `submit_feedback`, which now inserts the row itself with `ignore_permissions`; no `has_permission` hook or query condition on this doctype; the patch `feedback_goes_through_its_endpoint` removes the copies frozen in Custom DocPerm (neoffice-maintenance#531)
- `wiki/wiki/doctype/wiki_page_patch/wiki_page_patch.json` — removed the `Guest: read` role permission row (blanket read for anyone, including anonymous visitors) — a signed-in account only sees its own patches (`All` carries `if_owner`), so Guest was strictly wider than authenticated access; no hook or query condition in v3 depends on this doctype (b7925b9f "fix(permissions): a proposed wiki edit was readable by anybody, with no account")

## Contracts

What an upstream merge must not bring back (`scripts/fork_contracts.py` of `bvisible/neoffice-ci`).

| Contract | Rule | Pattern | Why |
| --- | --- | --- | --- |
| `wiki/wiki/doctype/wiki_feedback/wiki_feedback.json` | absent | `"role": "(Guest\|All)"` | #531: feedback goes through `submit_feedback` only, no visitor or portal account writes into the collection |
| `wiki/wiki/doctype/migrate_to_wiki/migrate_to_wiki.py` | absent | `^\tfrappe\.db\.commit\(\)` | neoffice-maintenance#2863: a commit in the class body runs when the module is imported and commits the request or the test that loads the controller |
| `frontend/index.html` | present | `<title>Wiki Neoffice</title>` | 2026-12-11: the tab of a client's manual reads the brand, upstream ships « Frappe Wiki » |
| `frontend/src/stores/space.js` | present | `publicInfo\.value\?\.data\?\.tree` | 2026-12-11: a reader's tree comes with the public space (no editor resource, no permission error for a visitor) |
| `package.json` | present | `"build": "if \[ -d 'wiki/public/frontend/assets' \]` | 2026-12-11: commit-the-build, an instance never rebuilds the SPA (4 GB of RAM) |

### Features of ours a merge must not take away

Written on 2026-12-31. The 3.0.0, 3.3.0 and 3.4.0 merges had taken away or weakened six features our authors used: upstream rewrote
the screens that held them, its version of the file came in whole, and nothing conflicted. Someone missed one of them in December.
They are back, and every visible feature of ours has its row here, so that the push of a merge turns red (job `contracts` of
`fork-markers.yml`). **Red: put the feature back in the screens upstream has now**, with its `//// Neoffice` mark; the code of
before the merge says what it did. A row changes only when the feature moved, and goes only when it was dropped on purpose, with
the reason in the commit. **A new visible feature gets its row in the commit that builds it.** The name in front of the reason is
the one the marks in the code give.

| Contract | Rule | Pattern | Why |
| --- | --- | --- | --- |
| `wiki/api/text_search.py` | present | `def search_text\(` | editor-text-search (4e95c05b): The editor finds a page by the words of its text, with the sentence around them: in the list of pages and in the palette. Upstream's two searches read titles and addresses only. An author looks for a sentence. Lost with the 3.0.0 merge, put back on 2026-12-31. |
| `wiki/api/text_search.py` | present | `def excerpt_around\(` | editor-text-search: see above |
| `frontend/src/components/WikiDocumentList.vue` | present | `<TextSearchResults` | editor-text-search: see above |
| `frontend/src/components/WikiDocumentList.vue` | present | `useTextSearch\(` | editor-text-search: see above |
| `frontend/src/components/CommandPalette.vue` | present | `useTextSearch\(query\)` | editor-text-search: see above |
| `frontend/src/lib/commandPalette.js` | present | `id: 'texts'` | editor-text-search: see above |
| `wiki/templates/wiki/layout.html` | present | `window\.matchMedia\('\(prefers-color-scheme: dark\)'\)\.matches \? 'dark' : 'light'` | reader-follows-system-theme (e6f5e334): A reader who never chose light or dark gets what their computer shows, and an open page follows it. Upstream shows everybody the light theme. Lost with the 3.0.0 merge, put back on 2026-12-31. |
| `wiki/templates/wiki/includes/sidebar.html` | present | `window\.matchMedia\('\(prefers-color-scheme: dark\)'\)\.addEventListener\(` | reader-follows-system-theme: see above |
| `frontend/src/components/NeoCockpitWikiSidebar.vue` | present | `Search the wiki` | menu-search-new-space-pins (ADR-015): Our left menu offers the search, « New Space » and the pinned spaces; a space is pinned from the list of spaces. Our menu replaces upstream's LibrarySidebar.vue, which holds them. What a merge adds to that file has to be offered in ours too. |
| `frontend/src/components/NeoCockpitWikiSidebar.vue` | present | `New Space` | menu-search-new-space-pins: see above |
| `frontend/src/components/NeoCockpitWikiSidebar.vue` | present | `Pinned` | menu-search-new-space-pins: see above |
| `frontend/src/components/NeoCockpitWikiSidebar.vue` | present | `openWikiSettings\(` | menu-search-new-space-pins: see above |
| `frontend/src/pages/AllSpaces.vue` | present | `togglePin\(` | menu-search-new-space-pins: see above |
| `frontend/src/pages/AllSpaces.vue` | present | `data-testid="pin-space"` | menu-search-new-space-pins: see above |
| `frontend/src/components/tiptap-extensions/ImageNodeView.vue` | present | `data-testid="image-size-bar"` | image-size-buttons (e5c5ae93): S, M, L, XL, 100% and a width in pixels under a selected image of the editor. The captures of a page need the same width; upstream leaves a corner to drag. Lost with the 3.4.0 merge, put back on 2026-12-31. |
| `frontend/src/components/tiptap-extensions/ImageNodeView.vue` | present | `setTypedWidth` | image-size-buttons: see above |
| `frontend/src/components/tiptap-extensions/ImageNodeView.vue` | present | `value: 320` | image-size-buttons: see above |
| `frontend/src/components/tiptap-extensions/ImageNodeView.vue` | present | `value: 960` | image-size-buttons: see above |
| `wiki/templates/wiki/document.html` | present | `x-teleport="#neo-page-actions-bar"` | page-actions-in-top-bar (0d1aac9d): Edit, Copy, PDF and the « ⋯ » menu stay in the reader's top bar from 1024px up. In upstream's title row they leave the screen with the title. Asked for in October 2026, lost with the 3.4.0 merge, put back on 2026-12-31. |
| `wiki/templates/wiki/document.html` | present | `data-testid="page-pdf"` | page-actions-in-top-bar: see above |
| `wiki/templates/wiki/includes/header.html` | present | `id="neo-page-actions-bar"` | page-actions-in-top-bar: see above |
| `wiki/public/css/neoffice-wiki.css` | present | `\.neo-page-eyebrow` | page-actions-in-top-bar: see above |
| `frontend/src/components/PublishPagesDialog.vue` | present | `keysToChange\(` | publish-several-pages (2835dcf4): Every page of a space with its state, ticked and published or unpublished together. Upstream publishes one page at a time, from its own menu. Our wiki v2 did it in bulk; built again for v3 on 2026-12-31. |
| `frontend/src/components/PublishPagesDialog.vue` | present | `requireEditing\(` | publish-several-pages: see above |
| `frontend/src/components/WikiDocumentList.vue` | present | `<PublishPagesDialog` | publish-several-pages: see above |
| `frontend/src/components/WikiTree.vue` | present | `'publish-several'` | publish-several-pages: see above |
| `wiki/wiki/doctype/wiki_space/wiki_space.py` | present | `def sync_public_read_with_guest_role\(` | guest-row-and-checkbox-agree (2026-12-31): Taking the Guest role out in the app's Access panel closes the space to visitors; adding it opens it. The checkbox « public_read » is ours and the panel, upstream's, does not know it: until 2026-12-31 it put the row straight back. |
| `wiki/wiki/doctype/wiki_space/wiki_space.py` | present | `had_guest` | guest-row-and-checkbox-agree: see above |
| `wiki/frappe_wiki/doctype/wiki_change_request/draft_preview.py` | present | `wiki-preview` | draft-preview (778d98dc): The « Preview » button of the editor: a draft drawn by the reader itself, for who may edit it. Upstream has no way to see a page before it is published. Our v2 had one. |
| `frontend/src/lib/draftPreview.js` | present | `export function draftPreviewUrl\(` | draft-preview: see above |
| `wiki/templates/wiki/includes/draft_preview_bar.html` | present | `neo-draft-preview` | draft-preview: see above |
| `wiki/templates/wiki/macros/sidebar_tree.html` | present | `data-neo-changed=` | draft-preview: see above; the dot on the pages of the draft, in the menu |
| `wiki/public/css/neoffice-wiki.css` | present | `\.wiki-tree \.wiki-row \{` | reader-menu-titles-wrap (2cdc982a): A long title of the reader's menu goes on a second line. Upstream cuts it with an ellipsis, and the titles of the manual are sentences. The 3.5.0 merge renamed the rows and our rule drew nothing until 2026-12-31. |
| `wiki/templates/wiki/macros/sidebar_tree.html` | present | `class="wiki-row` | reader-menu-titles-wrap: see above; the class our rule aims at |
| `frontend/src/router.js` | present | `WikiPrettyPath` | pretty-addresses (v3): /wiki/<space>/<page> opens the right page of the app. Addresses given before v3 are in mails and in the help of the ERP. |
| `frontend/src/composables/useSpaceSwitcher.js` | present | `export function useSpaceSwitcher\(` | space-switcher-in-editor (v3): The name of the space is a menu of the other spaces. Upstream only has an arrow back to the list. |
| `frontend/src/components/SpaceTreePanel.vue` | present | `switcherOptions` | space-switcher-in-editor: see above |
| `frontend/src/components/WikiDocumentPanel.vue` | present | `downloadPdf` | pdf-from-the-editor (v3): The PDF of a page from the editor, made by Chrome. wkhtmltopdf breaks our tables and captures. |
| `wiki/frappe_wiki/doctype/wiki_document/wiki_document.py` | present | `pdf_generator="chrome"` | pdf-from-the-editor: see above |
| `frontend/src/layouts/MainLayout.vue` | present | `NeoCockpitWikiSidebar` | neoffice-menu (ADR-015): The Neoffice menu around the app, upstream's own as the fallback. The same navigation on every Neoffice screen. |
| `wiki/www/wiki_app.py` | present | `_reader_url_for_app_path` | readers-kept-out-of-the-app (v3): A reader who opens an address of the app is sent to the public page. The app is an authoring screen. |
| `wiki/permissions.py` | present | `enable_public_wiki` | public-access-switches (v3): One switch for the site and one for each space decide who reads without an account. Upstream hides it in a Guest row of the roles table. |
| `wiki/wiki/doctype/wiki_settings/wiki_settings.json` | present | `enable_public_wiki` | public-access-switches: see above |
| `wiki/wiki/doctype/wiki_space/wiki_space.json` | present | `public_read` | public-access-switches: see above |
| `wiki/frappe_wiki/doctype/wiki_document/wiki_document.py` | present | `is_wiki_author` | edit-pencil-for-authors (v3): Only an author sees the pencil of a page, and the wiki's tile among the apps. Upstream shows them to every account. |
| `wiki/utils.py` | present | `check_app_permission` | edit-pencil-for-authors: see above |
| `wiki/templates/wiki/layout.html` | present | `neoffice-wiki\.css` | wide-article (0d1aac9d): The article is wider than upstream's, its captures and tables too. A manual made of screen captures cannot be read at 613px. |
| `wiki/templates/wiki/document.html` | present | `neo-wiki-article` | wide-article: see above |
| `wiki/public/css/neoffice-wiki.css` | present | `\.neo-wiki-article` | wide-article: see above |
| `wiki/public/css/neoffice-wiki.css` | present | `img-xs` | image-classes (#1085): img-xs to img-full, captures of windows at 70%, a list beside its capture. The pages of the manual are written with them. |
| `wiki/public/css/neoffice-wiki.css` | present | `img-full` | image-classes: see above |
| `wiki/public/css/neoffice-wiki.css` | present | `neo-side` | image-classes: see above |
| `wiki/public/js/neoffice-images.js` | present | `neo-side` | image-classes: see above |
| `frontend/src/components/tiptap-extensions/image-markdown.js` | present | `renderImageTag` | image-classes: see above |
| `wiki/templates/wiki/layout.html` | present | `video-viewer` | clips-in-a-large-window (v3): A film takes the width of the text and opens large on a click. A film of a whole screen is not readable at the width of a column. |
| `wiki/templates/wiki/layout.html` | present | `neoffice-video\.js` | clips-in-a-large-window: see above |
| `wiki/public/js/neoffice-video.js` | present | `video-viewer` | clips-in-a-large-window: see above |
| `wiki/templates/wiki/includes/sidebar.html` | present | `--neo-sidebar-w` | sidebar-dragged-wider (v3): The list of pages can be dragged wider, and the width is remembered. Our titles are sentences. |
| `wiki/templates/wiki/includes/mobile_header.html` | present | `On this page` | phone-sheet-two-tabs (v3): On a phone the menu has two tabs, Pages and On this page. The table of contents could not be reached on a phone. |
| `wiki/templates/wiki/document.html` | present | `neoffice_icon\.png` | neoffice-brand (#1316): Neoffice's icon and name on the browser tab. The public manual is read by every customer. |
| `wiki/frappe_wiki/doctype/wiki_document/wiki_sqlite_search.py` | present | `_get_title_boost` | manual-search-ranking (2026-10-04): The search puts the page that answers first: words that say nothing are ignored, « avoir » finds « note de crédit ». Upstream's ranking put it far down. |
| `wiki/frappe_wiki/doctype/wiki_document/wiki_sqlite_search.py` | present | `_variants` | manual-search-ranking: see above |
| `wiki/frappe_wiki/doctype/wiki_document/wiki_sqlite_search.py` | present | `SYNONYMS` | manual-search-ranking: see above |
| `frontend/src/lib/uiLocale.js` | present | `export function applyUiLocale\(` | dates-in-the-authors-language (v3): The dates of the app follow the language of the account. They were in English for everybody. |
| `wiki/locale/fr.po` | present | `msgid "Search the wiki"` | french-catalogue (v3): The app and the reader in French. Our authors and our customers read French. |
| `wiki/locale/fr.po` | present | `msgid "In the text"` | french-catalogue: see above |
| `wiki/locale/fr.po` | present | `msgid "Publish or unpublish several pages"` | french-catalogue: see above |
