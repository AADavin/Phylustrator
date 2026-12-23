"""Every gallery example still runs against the library as it is, without a warning, and saves one
PNG. The gallery shows each script as it is printed, so a change to the API that breaks one breaks
the published page: this catches it before the page is rebuilt."""

import os
import pathlib
import subprocess
import sys

import pytest

ROOT = pathlib.Path(__file__).resolve().parent.parent
GALLERY = ROOT / "gallery"
SCRIPTS = sorted((GALLERY / "examples").glob("*/*.py"))


def test_the_gallery_has_examples():
    assert len(SCRIPTS) >= 10


@pytest.mark.parametrize("script", SCRIPTS, ids=lambda p: f"{p.parent.name}/{p.stem}")
def test_an_example_runs_quietly_and_saves_one_figure(script, tmp_path):
    for f in (GALLERY / "data").iterdir():
        os.symlink(f, tmp_path / f.name)
    run = subprocess.run([sys.executable, "-W", "error", str(script)], cwd=tmp_path,
                         capture_output=True, text=True)
    assert run.returncode == 0, run.stderr
    made = [p for p in tmp_path.iterdir() if p.suffix == ".png" and not p.is_symlink()]
    assert len(made) == 1 and made[0].stat().st_size > 1000


def test_an_example_reads_only_files_the_gallery_ships():
    """A data file an example names must exist, or a reader who downloads it cannot run it."""
    import ast

    kinds = (".nwk", ".tsv", ".gff", ".fasta")
    for script in SCRIPTS:
        for node in ast.walk(ast.parse(script.read_text())):
            if isinstance(node, ast.Constant) and isinstance(node.value, str) \
                    and node.value.endswith(kinds):
                assert (GALLERY / "data" / node.value).is_file(), f"{script.name} reads {node.value}"


def test_the_published_page_lists_every_example():
    """``web/`` is built on a laptop and committed; an example added without a rebuild would be
    missing from the site."""
    page = (ROOT / "web" / "gallery.html").read_text()
    for script in SCRIPTS:
        name = script.stem.split("_", 1)[1]
        assert f'data-id="{name}"' in page, f"rebuild the gallery: {name} is not on the page"
        assert (ROOT / "web" / "figures" / f"{name}.png").is_file()
