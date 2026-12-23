# The examples gallery

The site at <https://aadavin.github.io/Phylustrator/> is `web/`: a landing page and an examples
gallery. Each example is one script that reads a small data file and saves one figure. The gallery
shows the script as it is, so what a reader copies is what drew the figure.

## Build it

```bash
pip install -e ".[dev]" pillow
python gallery/make_data.py      # only when the data change; it is seeded, so it writes the same files
python gallery/build.py          # runs every example, writes web/gallery.html, web/index.html, web/figures/, web/data/
```

Commit `web/` after a build. The `Site` workflow publishes it on every push to `main`.
`tests/test_gallery.py` runs every example with warnings as errors, and fails when an example is
missing from the built page.

## Layout

| Path | What it holds |
|---|---|
| `examples/<n>_<section>/<n>_<id>.py` | one example; the docstring's first line is its title, the rest its caption |
| `data/` | the files the examples read, written by `make_data.py`; all synthetic |
| `build.py` | the sections, their order and blurbs, and the gallery page's look |
| `index.template.html` | the landing page; `build.py` fills in the version |

**Add an example:** write a script in a section's folder, with a docstring, that saves one `.png`.
The number in its file name sets its place. The list of functions under its title is read from the
script. **Add a section:** a new folder, and a line in `SECTIONS` in `build.py`.

Every tree and genome here is synthetic or generic. The repository is public, so no example names a
private project's data.
