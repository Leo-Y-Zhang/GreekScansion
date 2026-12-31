"""Reading Greek text as sounds rather than as glyphs.

Scansion depends on the phonology, so the first job is to discard everything
that cannot change syllable weight while keeping the diacritics that can:
the iota subscript and circumflex, which mark a long vowel; a macron or breve,
where an editor has supplied the length outright; and the diaeresis, which
states that two vowels are *not* a diphthong and so changes the syllable count.
An accent or breathing says the same when it stands on the first of the two,
because Greek writes both on the second vowel of a diphthong: ὀιστός is ὀϊστός.

Everything here is deliberately conservative. Where a decision belongs to the
metre rather than to the spelling - whether a dichronon is long, whether a stop
plus liquid closes the syllable before it - this module records the ambiguity
instead of resolving it, and `quantity` carries it forward.

One pass builds the Letters, so there is no index arithmetic to keep aligned
between "which vowels had a diaeresis" and "which letters survived".
"""

from __future__ import annotations

import unicodedata

YPOGEGRAMMENI = "ͅ"
MACRON = "̄"
BREVE = "̆"
DIAERESIS = "̈"
CIRCUMFLEXES = frozenset({"\u0302", "\u0342"})
KEPT_MARKS = frozenset({YPOGEGRAMMENI, MACRON, BREVE, DIAERESIS}) | CIRCUMFLEXES
#: Grave, acute, smooth and rough breathing. Only where they stand matters.
ACCENTS_AND_BREATHINGS = frozenset({"\u0300", "\u0301", "\u0313", "\u0314"})

VOWELS = frozenset("αεηιουω")

#: ε and ο are short wherever they stand; η and ω are long wherever they stand.
ALWAYS_SHORT = frozenset("εο")
ALWAYS_LONG = frozenset("ηω")
#: The dichrona: length is not recoverable from the spelling alone.
DICHRONA = frozenset("αιυ")

#: Vowel pairs forming a single heavy nucleus. υι is included; ωυ is
#: vanishingly rare in hexameter and is omitted rather than guessed at.
DIPHTHONGS = frozenset({"αι", "αυ", "ει", "ευ", "ηυ", "οι", "ου", "υι"})

CONSONANTS = frozenset("βγδζθκλμνξπρστφχψ")
#: ζ, ξ and ψ each stand for two consonants, so they always close what precedes.
DOUBLE_CONSONANTS = frozenset("ζξψ")
STOPS = frozenset("βγδκπτθφχ")
LIQUIDS = frozenset("λρ")

#: What may stand inside a word without ending it: an apostrophe for a vowel
#: written away, and the brackets and daggers of an editor.
INSIDE_A_WORD = frozenset("'’᾽[](){}<>⟨⟩⟦⟧†")

#: Final and lunate sigma, and the symbol code points some editions and fonts use.
VARIANT_FORMS = str.maketrans("ςϲϐϑϕϖϰϱ", "σσβθφπκρ")


class Letter:
    """One sound, carrying the length information its spelling actually gives."""

    __slots__ = ("char", "marks", "accented", "word_final", "word_initial")

    def __init__(self, char: str) -> None:
        self.char = char
        self.marks = ""
        #: Carries an accent or breathing of its own.
        self.accented = False
        self.word_final = False
        self.word_initial = False

    @property
    def is_vowel(self) -> bool:
        return self.char in VOWELS

    @property
    def is_consonant(self) -> bool:
        return self.char in CONSONANTS

    @property
    def explicitly_long(self) -> bool:
        return (
            YPOGEGRAMMENI in self.marks
            or MACRON in self.marks
            or any(mark in CIRCUMFLEXES for mark in self.marks)
        )

    @property
    def explicitly_short(self) -> bool:
        return BREVE in self.marks

    @property
    def blocks_diphthong(self) -> bool:
        """A diaeresis on the second vowel means the pair is two syllables."""
        return DIAERESIS in self.marks

    def __repr__(self) -> str:  # pragma: no cover - debugging aid
        return f"Letter({self.char!r}, marks={self.marks.encode('unicode_escape')!r})"


def _sounds(text: str) -> str:
    """Lower case, one code point per letter, marks split off."""
    return unicodedata.normalize("NFD", text.lower()).translate(VARIANT_FORMS)


def unread_letters(text: str) -> list[str]:
    """The letters in a line that are not Greek letters this module knows.

    A Latin `o` typed for an omicron, or a digamma. Dropping one takes a sound
    out of the line without a trace, so `scan` refuses the line instead.
    Modifier letters are left out: U+02BC is an apostrophe.
    """
    return sorted({
        ch for ch in _sounds(text)
        if unicodedata.category(ch) in ("Ll", "Lo") and ch not in VOWELS | CONSONANTS
    })


def letters(text: str) -> list[Letter]:
    """Split a line into Letters: Greek sounds only, in order.

    Elision is honoured where the text marks it. An apostrophe means a vowel
    was written away, so it is simply not there to be counted - nothing special
    is needed beyond dropping the punctuation. *Unwritten* synizesis is not
    handled, and the README says so.
    """
    out: list[Letter] = []
    at_word_start = True
    for ch in _sounds(text):
        if unicodedata.combining(ch):
            if out and ch in KEPT_MARKS:
                out[-1].marks += ch
            if out and ch in ACCENTS_AND_BREATHINGS:
                out[-1].accented = True
            continue
        if ch in VOWELS or ch in CONSONANTS:
            letter = Letter(ch)
            letter.word_initial = at_word_start
            out.append(letter)
            at_word_start = False
        else:
            # Whitespace and punctuation end a word. A soft hyphen or another
            # invisible format character (Cf) does not.
            if ch in INSIDE_A_WORD or unicodedata.category(ch) == "Cf":
                continue
            if out:
                out[-1].word_final = True
            if ch.isspace() or ch in ".,;:!?·":
                at_word_start = True
    if out:
        out[-1].word_final = True
    return out


def is_diphthong(first: Letter, second: Letter) -> bool:
    """Whether two adjacent vowels form one heavy nucleus.

    A diaeresis on the second vowel, or an accent, breathing or explicit length
    mark on the first, says the editor read them apart.
    """
    if not (first.is_vowel and second.is_vowel) or first.word_final:
        return False
    if second.blocks_diphthong or first.accented:
        return False
    if first.explicitly_long or first.explicitly_short:
        return False
    return (first.char + second.char) in DIPHTHONGS
