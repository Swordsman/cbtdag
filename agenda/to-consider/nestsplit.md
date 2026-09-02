# nestsplit — section-addressed markdown tool

**Source:** Type 0, 2026-09-02. Planning session on branch
`claude/hook-hardlock-investigation-qi501v`.

## The problem

Markdown documents in this repo are structured by headers, but no tool treats
headers as what they are: nested containers. Reading a section means knowing its
line range and passing that to multiedit. Grepping a document returns flat
line hits with no structural context. There is no way to ask "what sections does
this document have" without reading the whole file and parsing visually.

Headers already define a tree. The tool makes the tree addressable.

## The proposal

`nestsplit.py`, symlinked at the repo root as `nestsplit`, treating markdown
headers as a nested directory-like structure. Operations:

- **`tree`** — print the header hierarchy as a tree, like `tree` prints
  directories. Shows nesting depth, header text, line ranges.
- **`ls`** — list immediate children of a section (or the document root).
- **`read`** — extract a section's content by header path. A section includes
  everything from its header to the next header at the same or higher level.
- **`write`** — replace a section's content, addressed by header path.
- **`grep`** — search within a section (or the whole document), returning
  matches with their section path as context.
- **`check`** — validate structural conventions: no skipped heading levels,
  no duplicate siblings, consistent nesting.

## Addressing syntax

Sections addressed by slash-separated header text, mirroring directory paths:

```
./nestsplit tree doc.md
./nestsplit read doc.md "## Layout/Packaging"
./nestsplit ls doc.md "## Operating rules"
./nestsplit grep doc.md "multiedit" --section "## Communication"
./nestsplit write doc.md "## Tests" --text "New content here.\n"
```

The leading `##` in the path segment is optional shorthand — matching is by
text, and level is inferred from the document structure.

## Relationship to multiedit

nestsplit is an adjunct, not a replacement. Multiedit addresses content by
block index and marker strings. nestsplit addresses content by semantic
structure — header paths. They solve different problems:

- multiedit: "replace this specific text in this block" — surgical, precise,
  works on any file format.
- nestsplit: "read the Tests section" — structural, markdown-specific, treats
  headers as the addressing scheme they already are.

nestsplit could be called from multiedit (as a subcommand), or standalone.
The integration question is open.

## Convention-as-code

The `check` subcommand codifies markdown conventions mechanically:

- No skipped heading levels (h1 → h3 with no h2)
- No duplicate sibling headings at the same level
- Consistent nesting depth
- Custom rules per-repo (configurable)

This makes well-structuredness a property that can be verified, not just
hoped for. A document that passes `check` is one nestsplit can address
unambiguously.

## Design questions

1. **Content boundaries.** A section's content runs from its header to the next
   header at the same or higher level. What about trailing content after the
   last subsection? Include it in the parent, or treat it as orphaned?

2. **Write semantics.** Does writing a section replace everything under that
   header (including subsections)? Or just the content before the first
   subsection? Both are useful — needs a flag or convention.

3. **Frontmatter.** YAML frontmatter (if present) is not a section. The tool
   needs to handle it without treating `---` as a header.

4. **ATX only.** Setext-style headers (underlined with `===` or `---`) are
   valid markdown but rare in this repo. Support them or require ATX (`#`)?
   Recommendation: ATX only, `check` flags setext as a convention violation.

## What this does NOT cover

- Implementation (planning only this session)
- The daemon integration (context-window-daemon.md covers that)
- Non-markdown file formats

