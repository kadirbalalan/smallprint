"""Extractors with one known fault each: the report has to name exactly that fault."""
import re

import pytest

from smallprint import ExtractorError, check
from smallprint.check import FAILED, KEPT_OUT, LEAKED, NOT_READ
from tests.test_pages import read


def outcomes(extract, *only):
    return {r.page.id: r.outcome for r in check(extract, list(only) or None).results if not r.good}


def test_dropping_tables():
    found = outcomes(lambda html: read(re.sub(r"<table.*?</table>", "", html, flags=re.S)))
    assert found == {"table-cell": "lost", "cells-glued": "lost", "layout-table": NOT_READ}


def test_dropping_bold_text():
    found = outcomes(lambda html: read(re.sub(r"<strong>.*?</strong>", "", html)))
    assert found == {"inline-not": "changed"}


def test_deleting_tags_without_a_space():
    html_to_text = lambda html: re.sub(r"<[^>]+>", "", html)  # noqa: E731
    found = outcomes(html_to_text, "cells-glued", "footnote-price", "drop-cap", "inline-not")
    assert found == {"cells-glued": "glued", "footnote-price": "glued"}


def test_a_space_for_every_tag():
    found = outcomes(lambda html: re.sub(r"<[^>]+>", " ", html), "cells-glued", "footnote-price", "drop-cap")
    assert found == {"drop-cap": "split"}


def test_a_leak():
    found = outcomes(lambda html: read(html.replace("<noscript>", "").replace("</noscript>", "")))
    assert found == {"noscript": LEAKED}


def test_nothing_is_called_kept_out_when_the_page_was_not_read():
    report = check(lambda html: "Please enable cookies to continue.")
    assert {r.outcome for r in report.results} == {NOT_READ}
    assert KEPT_OUT not in {r.outcome for r in report.results}
    assert not report.ok and len(report.problems()) == len(report.results)


@pytest.mark.parametrize("nothing", ["", "  \n", None])
def test_empty_output(nothing):
    assert set(outcomes(lambda html: nothing).values()) == {NOT_READ}


def test_a_crash_is_a_result():
    def crash(html):
        raise RuntimeError("no parser")
    result = check(crash, ["drop-cap"]).results[0]
    assert (result.outcome, result.note) == (FAILED, "RuntimeError: no parser")


def test_bytes_are_refused():
    assert "bytes" in check(lambda html: b"text", ["drop-cap"]).results[0].note


def test_the_plain_twin_clears_the_html():
    """This tool drops every short paragraph, so the quotation is not to blame."""
    def drops_short_paragraphs(html):
        return read(re.sub(r"<p>[^<]{0,80}</p>", "", html))
    result = check(drops_short_paragraphs, ["blockquote"]).results[0]
    assert result.outcome == "lost" and "not the only cause" in result.note


def test_allow_and_fail_on():
    report = check(lambda html: re.sub(r"<[^>]+>", "", html), ["cells-glued", "footnote-price", "comment"])
    assert [r.page.id for r in report.problems()] == ["cells-glued"]
    assert report.problems(allow=["cells-glued"]) == []
    assert [r.page.id for r in report.problems(["must", "debatable"])] == ["cells-glued", "footnote-price"]


def test_exported_names():
    assert issubclass(ExtractorError, Exception)
