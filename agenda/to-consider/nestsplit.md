# nestsplit: section-addressed markdown tool

**Source:** Type 0, 2026-09-02. Planning session on branch
`claude/hook-hardlock-investigation-qi501v`.

**No emdashes.** Use commas, semicolons, colons, parens, or line breaks.

## The problem

Markdown documents in this repo are structured by headers, but no tool treats
headers as what they are: nested containers. Reading a section means knowing
its line range and passing that to multiedit. Grepping returns flat line hits
with no structural context. No way to ask "what sections does this document
have" without reading the whole file.

Headers already define a tree. The tool makes the tree addressable.

## The proposal

`nestsplit.py`, symlinked at the repo root as `nestsplit`, treating markdown
headers as a nested directory-like structure. Operations:

- **`tree`**: print the header hierarchy like `tree` prints directories.
  Shows nesting depth, header text, line ranges.
- **`ls`**: list immediate children of a section (or the document root).
- **`read`**: extract a section's content by header path. Includes everything
  from its header to the next header at the same or higher level.
- **`write`**: replace a section's content, addressed by header path.
- **`grep`**: search within a section (or the whole document), returning
  matches with their section path as context.
- **`check`**: validate structural conventions. No skipped heading levels,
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

The leading `##` is optional shorthand; matching is by text, level is inferred
from the document structure.

## Relationship to multiedit

Adjunct, not replacement. Different addressing schemes for different problems:

- multiedit: "replace this specific text in this block." Surgical, precise,
  format-agnostic.
- nestsplit: "read the Tests section." Structural, markdown-specific, treats
  headers as the addressing scheme they already are.

Can be called from multiedit (as a subcommand) or standalone. Integration
question is open.

## Convention-as-code

The `check` subcommand codifies markdown conventions mechanically:

- No skipped heading levels (h1 to h3 with no h2)
- No duplicate sibling headings at the same level
- Consistent nesting depth
- Custom rules per-repo (configurable)

Well-structuredness becomes verifiable, not hoped for. A document passing
`check` is one nestsplit can address unambiguously.

## Design questions

1. **Content boundaries.** A section runs from its header to the next header
   at the same or higher level. Trailing content after the last subsection:
   include in the parent, or treat as orphaned?

2. **Write semantics.** Replace everything under the header (including
   subsections), or just content before the first subsection? Both useful;
   needs a flag or convention.

3. **Frontmatter.** YAML frontmatter is not a section. Must handle `---`
   without treating it as a header.

4. **ATX only.** Setext-style headers (underlined with `===`/`---`) are valid
   markdown but rare here. Recommendation: ATX only, `check` flags setext
   as a convention violation.

## Out of scope

- Implementation (planning only this session)
- Daemon integration (`context-window-daemon.md` covers that)
- Non-markdown file formats

