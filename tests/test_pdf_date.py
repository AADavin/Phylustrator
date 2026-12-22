"""A PDF dated SOURCE_DATE_EPOCH gives the same bytes on every save (#111)."""

from __future__ import annotations

import re
import time
import zlib

import pytest

from phylustrator.trees import loads, plot

pytest.importorskip("cairosvg")


def _created(pdf: bytes) -> bytes:
    """The PDF's creation date, from whichever stream cairo compressed it into."""
    for stream in re.findall(rb"stream\r?\n(.*?)endstream", pdf, re.S):
        try:
            text = zlib.decompress(stream)
        except zlib.error:
            continue
        found = re.search(rb"/CreationDate \((?:D:)?(\d+)", text)
        if found:
            return found.group(1)
    found = re.search(rb"/CreationDate \((?:D:)?(\d+)", pdf)
    assert found, "no creation date in the PDF"
    return found.group(1)


def _figure():
    return plot(loads("((A:1,B:1):1,C:2);"))


def test_two_saves_give_one_file(tmp_path, monkeypatch):
    monkeypatch.setenv("SOURCE_DATE_EPOCH", "0")
    _figure().save(tmp_path / "a.pdf")
    time.sleep(1.1)
    _figure().save(tmp_path / "b.pdf")
    first, second = (tmp_path / "a.pdf").read_bytes(), (tmp_path / "b.pdf").read_bytes()
    assert first.startswith(b"%PDF") and first == second
    assert _created(first) == b"19700101000000"


def test_without_it_the_pdf_carries_today(tmp_path, monkeypatch):
    monkeypatch.delenv("SOURCE_DATE_EPOCH", raising=False)
    _figure().save(tmp_path / "a.pdf")
    year = int(_created((tmp_path / "a.pdf").read_bytes())[:4])
    assert abs(year - time.gmtime().tm_year) <= 1         # local time, near new year


def test_a_bad_value_is_said(tmp_path, monkeypatch):
    monkeypatch.setenv("SOURCE_DATE_EPOCH", "yesterday")
    with pytest.raises(ValueError, match="SOURCE_DATE_EPOCH"):
        _figure().save(tmp_path / "a.pdf")
