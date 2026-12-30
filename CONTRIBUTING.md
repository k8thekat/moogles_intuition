# Contributing to "Moogles Intuition" project.
Temporary placeholder....


### Commit Message Structure
---

The generated changelog is built from commit bodies by `neko-changelog` (neko_devkit's workflow), so the
shape below is what the tooling parses — not just a preference.

```
# file_name.py
- Change 1
- Change 2
-- Change 2 sub-change 1

$ Only this line is omitted from the changelog, because it starts with `$`
$ A line after it is kept unless it also starts with `$`, so prefix every line to hide
```

- One `# file_name.py` block per file touched.
- Sub-changes are flush-left `--` (commit messages are not rendered as markdown).
- The subject line of the commit names the overall change; no separate theme key needed.
- Append `*w/Claude` to the file name when Claude wrote code in that file (not comments or docs).
- Do not add `Co-Authored-By` trailers — they pollute the generated changelog.


### Version Bumps
---

Bump `moogle_intuition/__init__.py`'s `__version__` before tagging; `pyproject.toml` reads it via
`version = { attr = "moogle_intuition.__version__" }`. `neko-changelog` leaves `CHANGELOG.md` as it is while
that version still matches the one at the top of it.
