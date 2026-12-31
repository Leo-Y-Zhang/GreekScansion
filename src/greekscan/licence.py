"""Where Homer's metre is known to overrule the spelling.

`quantity` says what the spelling gives each syllable. Epic verse departs from
that in a few well-described ways, and a line that needs one of them does not
scan at face value. Synizesis changes the syllable count and lives in
`syllable`; the three here change one weight:

  * lengthened - a short syllable that ends a word is counted heavy at the start
    of a foot, often where a digamma or a second consonant has been lost:
    ἀρνύμενος (ϝ)ἥν, ὑπὸ λιπαροῖσιν.
  * initial cluster - ζ or σκ opening a word leaves a short vowel before it
    light, because the name would not fit a hexameter otherwise: ὑλήεσσα
    Ζάκυνθος.
  * shortened - a long vowel or diphthong before another vowel inside a word is
    counted light: υἱός, οἷος.

Each is only an offer. `scan` takes one up when the spelling alone gives no
hexameter, counts it like a synizesis, and reports the line as ambiguous when
two different departures would do. Offering synizesis alone makes every other
licence look like a synizesis that is not there.
"""

from __future__ import annotations

from .quantity import HEAVY, LIGHT, vowel_is_long
from .syllable import Syllable

SYNIZESIS = "synizesis"
LENGTHENED = "lengthened"
INITIAL_CLUSTER = "initial cluster"
SHORTENED = "shortened"

#: Word openings that may leave the short vowel before them light.
LIGHT_CLUSTERS = frozenset({"ζ", "σκ"})


def licence(syllable: Syllable, following: Syllable, weight: str) -> str | None:
    """The licence by which a syllable may take the other weight, if there is one."""
    between = syllable.coda + following.onset
    ends_in_vowel = syllable.nucleus[-1].word_final

    if weight == LIGHT:
        # Open by the spelling, so at most one consonant stands between.
        return LENGTHENED if ends_in_vowel or (between and between[0].word_final) else None
    if weight != HEAVY or syllable.synizesis:
        return None
    if not between:
        return None if ends_in_vowel else SHORTENED
    cluster = "".join(letter.char for letter in between)
    if ends_in_vowel and cluster in LIGHT_CLUSTERS and not vowel_is_long(syllable):
        return INITIAL_CLUSTER
    return None


def licences(syllables: list[Syllable], line_weights: list[str]) -> list[str | None]:
    """One entry per syllable. The last needs none: its slot takes either weight."""
    offers = [
        licence(syllable, following, weight)
        for syllable, following, weight in zip(syllables, syllables[1:], line_weights)
    ]
    return offers + [None] * (len(syllables) - len(offers))
