# Examples

## Minimal smoke test

```bash
python scripts/build_all.py examples/book.example.json --out-dir /tmp/ebook-minimal
```

The minimal example avoids external assets.

## Advanced capability test

```bash
python scripts/build_all.py examples/book.advanced.json --out-dir /tmp/ebook-advanced
```

The advanced example exercises rich inline text, external links, internal cross-references, footnotes, endnotes, tables, an informative image with alt text, callouts, code blocks, lists, stable anchors and EPUB accessibility metadata. Its image asset is packaged under `examples/assets/`.
