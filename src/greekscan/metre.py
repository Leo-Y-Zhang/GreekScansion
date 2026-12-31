"""The metre as a grammar, and scansion as a search for certificates.

Dactylic hexameter is six feet. The first five are a dactyl (- u u) or a
spondee (- -). The sixth has two syllables, the first heavy and the second
anceps - either weight is legal there. That is the whole grammar, and there are
only 32 foot patterns in it.

From that follows the idea the project rests on. A scansion needs no published
scansion to be checked against, because the metre is the check: a candidate
either satisfies the grammar at every position or it does not. When exactly one
reading of a line fits, the line has scanned itself, and that reading is a
certificate - no authority required.

A reading is a syllabification *and* a foot pattern, because the spelling does
not always fix the syllable count: two adjacent vowels may be run together by
synizesis. The search is complete within the candidate-site limit. The
payoff is that when only one survives, the metre has decided not just the feet
but whether synizesis applied - and `Result.synizesis` says where.
"""

from __future__ import annotations

from itertools import product

from .licence import LENGTHENED, SYNIZESIS, licences
from .orthography import unread_letters
from .quantity import EITHER, HEAVY, LIGHT, weights_for
from .syllable import MAX_SYNIZESIS_SITES, Syllable, capped_sites, syllabify, variants

DACTYL = (HEAVY, LIGHT, LIGHT)
SPONDEE = (HEAVY, HEAVY)
#: The sixth foot: heavy, then anceps. EITHER expresses the anceps exactly - it
#: accepts a syllable of either weight.
FINAL_FOOT = (HEAVY, EITHER)

MIN_SYLLABLES = 5 * len(SPONDEE) + len(FINAL_FOOT)  # 12, every foot a spondee
MAX_SYLLABLES = 5 * len(DACTYL) + len(FINAL_FOOT)  # 17, every foot a dactyl

_PATTERNS: list[tuple[tuple[str, ...], ...]] | None = None


def foot_patterns() -> list[tuple[tuple[str, ...], ...]]:
    """All 32 legal foot sequences, each a tuple of six feet."""
    global _PATTERNS
    if _PATTERNS is None:
        _PATTERNS = [
            tuple(list(feet) + [FINAL_FOOT]) for feet in product((DACTYL, SPONDEE), repeat=5)
        ]
    return _PATTERNS


def _compatible(observed: str, required: str) -> bool:
    """Whether an observed weight can fill a required slot.

    EITHER observed is an undecided syllable and fills anything; EITHER
    required is the final anceps and anything fills it.
    """
    return observed == EITHER or required == EITHER or observed == required


def _departures(pattern, line_weights: list[str], offers: list[str | None]) -> dict[int, str] | None:
    """The licences a pattern needs, by syllable, or None when it does not fit."""
    if sum(map(len, pattern)) != len(line_weights):
        return None
    slots = [(slot, place == 0) for foot in pattern for place, slot in enumerate(foot)]
    needed = {}
    for index, (observed, offer, (required, opens_foot)) in enumerate(
        zip(line_weights, offers, slots)
    ):
        if _compatible(observed, required):
            continue
        # Only the syllable that opens a foot is lengthened.
        if offer is None or (offer == LENGTHENED and not opens_foot):
            return None
        needed[index] = offer
    return needed


def scansions(line_weights: list[str]) -> list[tuple[tuple[str, ...], ...]]:
    """Every foot pattern consistent with one sequence of syllable weights."""
    nothing = [None] * len(line_weights)
    return [p for p in foot_patterns() if _departures(p, line_weights, nothing) is not None]


class Reading:
    """One complete account of a line: how it divides, and how it scans."""

    __slots__ = ("syllables", "weights", "pattern", "licensed")

    def __init__(self, syllables: list[Syllable], line_weights: list[str], pattern,
                 licensed: dict[int, str]) -> None:
        self.syllables = syllables
        #: As this reading takes them: a licensed syllable has its other weight.
        self.weights = [
            {HEAVY: LIGHT, LIGHT: HEAVY}[w] if i in licensed else w
            for i, w in enumerate(line_weights)
        ]
        self.pattern = pattern
        #: Syllable index -> the licence it needs (see `licence`).
        self.licensed = licensed

    @property
    def feet(self) -> str:
        return "".join("D" if foot == DACTYL else "S" for foot in self.pattern[:5]) + "|"

    @property
    def synizesis(self) -> list[str]:
        """The syllables in this reading that exist by synizesis."""
        return [s.text for s in self.syllables if s.synizesis]

    @property
    def departures(self) -> list[tuple[str, str]]:
        """Every place this reading leaves the spelling: (licence, syllable)."""
        return [
            (SYNIZESIS if s.synizesis else self.licensed[i], s.text)
            for i, s in enumerate(self.syllables)
            if s.synizesis or i in self.licensed
        ]


class Result:
    """What the scanner concluded about one line, and why."""

    __slots__ = ("line", "readings", "plain_weights", "sites", "unread")

    def __init__(self, line: str, readings: list[Reading], plain_weights: list[str], sites: int,
                 unread: list[str] | None = None) -> None:
        self.line = line
        self.readings = readings
        self.plain_weights = plain_weights
        self.sites = sites
        #: Letters in the line that the scanner cannot read as Greek.
        self.unread = unread or []

    @property
    def candidates(self) -> list:
        return self.readings

    @property
    def weights(self) -> list[str]:
        """The unique reading's weights, or the plain reading's if not unique."""
        return self.readings[0].weights if self.unique else self.plain_weights

    @property
    def syllable_count(self) -> int:
        return len(self.weights)

    @property
    def unique(self) -> bool:
        return not self.search_incomplete and len(self.readings) == 1

    @property
    def ambiguous(self) -> bool:
        return not self.search_incomplete and len(self.readings) > 1

    @property
    def search_incomplete(self) -> bool:
        return self.sites > MAX_SYNIZESIS_SITES

    @property
    def unscannable(self) -> bool:
        return not self.search_incomplete and not self.readings

    @property
    def verdict(self) -> str:
        if self.search_incomplete:
            return "search incomplete"
        if self.unique:
            return "unique"
        return "ambiguous" if self.ambiguous else "unscannable"

    @property
    def synizesis(self) -> list[str]:
        return self.readings[0].synizesis if self.unique else []

    @property
    def departures(self) -> list[tuple[str, str]]:
        """What the unique reading needs beyond the spelling; usually nothing."""
        return self.readings[0].departures if self.unique else []

    @property
    def reason(self) -> str:
        """Why a line failed or was not searched, as far as can be told cheaply."""
        if self.search_incomplete:
            return (
                f"too many synizesis sites ({self.sites}; limit {MAX_SYNIZESIS_SITES}); "
                "search not attempted"
            )
        if not self.unscannable:
            return ""
        if self.unread:
            return "letter(s) not read as Greek: " + ", ".join(
                f"U+{ord(ch):04X}" for ch in self.unread)
        plain = len(self.plain_weights)
        if plain < MIN_SYLLABLES:
            return f"only {plain} syllables; the shortest hexameter has {MIN_SYLLABLES}"
        if plain > MAX_SYLLABLES and plain - self.sites > MAX_SYLLABLES:
            return (
                f"{plain} syllables and only {self.sites} place(s) where vowels could run "
                f"together; the longest hexameter has {MAX_SYLLABLES}"
            )
        return "syllable count is possible but no foot pattern fits the weights"

    def feet(self) -> str:
        """The certificate as D and S, or empty when the line is not unique."""
        return self.readings[0].feet if self.unique else ""


#: How far a reading may leave the spelling.
#:
#: "never"   - not at all. A line that needs a licence is reported unscannable,
#:             which is the honest answer about *this* scanner rather than about
#:             the text.
#: "minimal" - the default, and what an editor does: prefer the plain reading,
#:             and where it gives no hexameter, take the fewest departures that
#:             do. Synizesis and the licences in `licence` count alike, so a
#:             line that two of them would each mend is ambiguous.
#: "always"  - every synizesis at once, needed or not, and no other licence. The
#:             control: it shows what certificates cost when nothing is held back.
SYNIZESIS_MODES = ("never", "minimal", "always")


def scan(line: str, synizesis: str = "minimal") -> Result:
    """Scan one line over the readings the chosen policy allows."""
    if synizesis not in SYNIZESIS_MODES:
        raise ValueError(f"synizesis must be one of {SYNIZESIS_MODES}, not {synizesis!r}")

    sites = capped_sites(line)
    unread = unread_letters(line)
    plain_weights = weights_for(syllabify(line))
    if unread or sites > MAX_SYNIZESIS_SITES:
        return Result(line, [], plain_weights, sites, unread)

    readings_by_cost: dict[int, list[Reading]] = {}
    for syllables in variants(line, range(MIN_SYLLABLES, MAX_SYLLABLES + 1)):
        merges = sum(1 for s in syllables if s.synizesis)
        if merges and synizesis == "never":
            continue
        line_weights = weights_for(syllables)
        offers = [None] * len(syllables)
        if synizesis == "minimal":
            offers = licences(syllables, line_weights)
        for pattern in foot_patterns():
            licensed = _departures(pattern, line_weights, offers)
            if licensed is not None:
                readings_by_cost.setdefault(merges + len(licensed), []).append(
                    Reading(syllables, line_weights, pattern, licensed)
                )

    if synizesis == "minimal" and readings_by_cost:
        # Only the cheapest repair that works, so a line that scans as it is
        # spelled is never made ambiguous by being offered a licence.
        readings = readings_by_cost[min(readings_by_cost)]
    else:
        readings = [r for _, group in sorted(readings_by_cost.items()) for r in group]

    return Result(line, readings, plain_weights, sites)


def scan_all(lines: list[str], synizesis: str = "minimal") -> list[Result]:
    return [scan(line, synizesis) for line in lines if line.strip()]
