"""The licences: where the metre is known to overrule the spelling.

The lines are Homer's, and the foot patterns are David Chamberlain's
(`corpus/iliad.tsv`), so each case checks this program against somebody else.
"""

import pytest

from greekscan.licence import INITIAL_CLUSTER, LENGTHENED, SHORTENED, licences
from greekscan.metre import scan
from greekscan.quantity import HEAVY, LIGHT, weights_for
from greekscan.syllable import syllabify, variants


def offered(text):
    syllables = syllabify(text)
    return licences(syllables, weights_for(syllables))


@pytest.mark.parametrize("line, feet, licence, syllable", [
    ("ποσσὶ δ’ ὑπὸ λιπαροῖσιν ἐδήσατο καλὰ πέδιλα,", "DDDDD|", LENGTHENED, "πο"),
    ("ἐς πεδίον προχέοντο Σκαμάνδριον· αὐτὰρ ὑπὸ χθὼν", "DDDDD|", INITIAL_CLUSTER, "τοσ"),
    ("ἔνθ’ ἔβαλ’ Ἀνθεμίωνος υἱὸν Τελαμώνιος Αἴας", "DDDDD|", SHORTENED, "συι"),
])
def test_a_line_that_needs_one_licence_is_read_with_it(line, feet, licence, syllable):
    assert scan(line, "never").unscannable
    result = scan(line)
    assert result.unique and result.feet() == feet
    assert result.departures == [(licence, syllable)]


def test_a_licensed_syllable_is_shown_with_the_weight_it_takes():
    line = "ποσσὶ δ’ ὑπὸ λιπαροῖσιν ἐδήσατο καλὰ πέδιλα,"
    assert scan(line, "never").weights[3] == LIGHT
    assert scan(line).weights[3] == HEAVY


def test_two_licences_that_would_each_do_leave_the_line_ambiguous():
    """Iliad 2.24. Chamberlain lengthens the last syllable of παννύχιον; a
    synizesis in it makes a hexameter too, and was once certified as unique."""
    result = scan("οὐ χρὴ παννύχιον εὕδειν βουληφόρον ἄνδρα")
    assert result.ambiguous
    assert {r.feet: [name for name, _ in r.departures] for r in result.readings} == {
        "SDSSD|": ["lengthened"], "SSSSD|": ["synizesis"]}


def test_zakynthos_is_no_longer_certified_with_a_synizesis():
    """Odyssey 9.24, once `unique` with -ηε- run together. Now both repairs are seen."""
    result = scan("Δουλίχιόν τε Σάμη τε καὶ ὑλήεσσα Ζάκυνθος,")
    assert {r.feet: r.departures for r in result.readings} == {
        "DDDSD|": [(INITIAL_CLUSTER, "σαζ")], "DDDSS|": [("synizesis", "ληεσ")]}


def test_only_the_syllable_that_opens_a_foot_is_lengthened():
    # Light where the second half of a spondee has to be heavy: τε before τω.
    assert scan("τω τε τωτετε τωτετε τωτετε τωτετε τωτε").unscannable
    assert scan("τωτω τε τε τωτετε τωτετε τωτετε τωτε").unscannable


@pytest.mark.parametrize("text, expected", [
    ("τετω", [None, None]),  # inside a word
    ("τε τω", [LENGTHENED, None]),
    ("τον ἔτω", [LENGTHENED, None, None]),
    ("τε στω", [None, None]),
    ("τε ζω", [INITIAL_CLUSTER, None]),
    ("τε σκω", [INITIAL_CLUSTER, None]),
    ("τη ζω", [None, None]),  # long, so heavy without the cluster
    ("τεζω", [None, None]),
    ("τοιος", [SHORTENED, None]),
    ("τοι ος", [None, None]),  # already undecided: epic correption
])
def test_what_is_offered_and_what_is_not(text, expected):
    assert offered(text) == expected


def test_a_synizesis_is_not_shortened_as_well():
    merged = next(s for s in variants("τεωος") if s[0].synizesis)
    assert licences(merged, weights_for(merged)) == [None, None]


def test_nothing_is_offered_for_an_empty_line():
    assert licences([], []) == []
