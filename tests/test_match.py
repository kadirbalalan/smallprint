import pytest

from smallprint import match

PRICE = "Children under 12 9 euros"


@pytest.mark.parametrize("output", [
    "The deposit is not refundable after May.",
    "The deposit is **not** refundable after May.",
    "THE DEPOSIT IS _not_ REFUNDABLE\nAFTER MAY",
    "The deposit is <strong>not</strong> refundable after&nbsp;May.".replace("&nbsp;", "\u00a0"),
    "The [deposit](https://example.com/a_(b) \"what is this\") is not refundable after May.",
    "| The deposit | is not refundable | after May |",
])
def test_markup_does_not_count_as_a_change(output):
    assert match.find("The deposit is not refundable after May.", output).outcome == match.KEPT


def test_a_dropped_word_is_reported_with_what_the_output_says():
    found = match.find("The deposit is not refundable after the first of May.",
                       "Pay now. The deposit is refundable after the first of May. Thank you.")
    assert found == match.Match(match.CHANGED, "The deposit is refundable after the first of May")


@pytest.mark.parametrize("output, said", [
    ("Children under 129 euros", "Children under 129 euros"),
    ("eurosChildren under 129 eurosSeason", "eurosChildren under 129 eurosSeason"),
])
def test_glued_cells(output, said):
    assert match.find(PRICE, output) == match.Match(match.GLUED, said)


@pytest.mark.parametrize("output", ["| Children under 12 | 9 euros |", "Children under 12\n9 euros",
                                    "<td>Children under 12</td><td>9 euros</td>"])
def test_separated_cells(output):
    assert match.find(PRICE, output).outcome == match.KEPT


def test_a_footnote_number_glued_to_a_price():
    assert match.find("The plan costs 199", "The plan costs 1991 euros").outcome == match.GLUED
    for fine in ("The plan costs 199^1^ euros", "The plan costs 199¹ euros", "The plan costs 199[1] euros",
                 "The plan costs 199<sup>1</sup> euros"):
        assert match.find("The plan costs 199", fine).outcome == match.KEPT


def test_a_split_word():
    assert match.find("Never mix them.", "N ever mix them.") == match.Match(match.SPLIT, "N ever mix them")
    assert match.find("Never mix them.", "**N**ever mix them.").outcome == match.KEPT


def test_a_word_that_is_glued_and_split_counts_as_glued():
    assert match.find("Never mix them.", "N evermix them.").outcome == match.GLUED


def test_invisible_characters_inside_a_word():
    assert match.find("It is nonrefundable.", "It is non\u00adrefund\u00adable.").outcome == match.INVISIBLE


def test_escaped_markdown():
    assert match.find("rsync --dry-run /photos", r"rsync \-\-dry\-run /photos").outcome == match.KEPT


def test_words_scattered_over_the_text_are_not_a_match():
    text = "The bridge is old. " * 3 + "It must hold. Do not carry it. Vehicles stop above. 3.5 tonnes of sand."
    assert match.find("The bridge must not carry vehicles above 3.5 tonnes.", text).outcome == match.LOST


def test_short_phrases_are_never_called_changed():
    assert match.find("Sold until March", "Sold March").outcome == match.LOST


def test_an_empty_phrase_is_a_mistake():
    with pytest.raises(ValueError):
        match.find("...", "text")


@pytest.mark.parametrize("between", ",.-")
def test_a_comma_between_two_cells_makes_one_number(between):
    assert match.find(PRICE, f"Children under 12{between}9 euros").outcome == match.GLUED


def test_a_decimal_point_that_is_lost():
    assert match.find("Not above 3.5 tonnes.", "Not above 3 5 tonnes.").outcome == match.SPLIT
    assert match.find("Not above 3.5 tonnes.", "Not above 35 tonnes.").outcome == match.CHANGED
    assert match.find("The plan costs 199", "The plan costs 199.1 euros").outcome == match.GLUED


def test_exact_phrases():
    command = "rsync --archive --dry-run /photos"
    assert match.find(command, f"Run this:\n\n    {command} /backup", exact=True).outcome == match.KEPT
    assert match.find(command, r"rsync \-\-archive \-\-dry\-run /photos", exact=True).outcome == match.KEPT
    assert match.find(command, "rsync –archive –dry-run /photos", exact=True) == match.Match(
        match.CHANGED, "rsync –archive –dry-run /photos")


@pytest.mark.parametrize("output", [
    '{"title": null, "text": "Pay now.\\nNever mix them.\\nEver."}', '[["Never mix", 1], {"a": "Never mix them."}]',
    "Never&nbsp;mix&#32;them.", "[N]{.first-letter}ever mix them.", "Ne\u0301ver mix them. Never mix them.",
])
def test_other_ways_to_write_the_same_text(output):
    assert match.find("Never mix them.", output).outcome == match.KEPT


def test_something_that_only_looks_like_json():
    assert match.find("Never mix them.", "[Never mix them.").outcome == match.KEPT
