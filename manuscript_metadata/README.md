# Public manuscript metadata

This directory contains source records used to maintain and validate the public manuscript:

| File | Purpose |
| --- | --- |
| `book.json` | Canonical nine-part, 39-chapter titles and source paths. |
| `interfaces.json` | Local schema declarations and version boundaries, checked against their source files. |
| `chapter_references.json` | Source metadata, support scope and historical verification records for chapters 5–8 and 28–30. This register covers those seven chapters only. |

Run these commands from the repository root:

```sh
uv run --frozen --extra test python scripts/book_catalog.py --write
uv run --frozen --extra test python scripts/book_catalog.py --check
uv run --frozen --extra test python scripts/audit_chapter_references.py
```

`--write` updates the public figure, reference and author indexes and produces a local `catalog.json`. That JSON is generated from the chapter sources, ignored by Git, and not required by `--check`, tests or the website build. The reference audit writes local reports under the ignored `editorial/chapter_references/` directory.

Assignments, completion status and page budgets belong under the ignored `private_materials/` directory. Public checks must run without those private files.
