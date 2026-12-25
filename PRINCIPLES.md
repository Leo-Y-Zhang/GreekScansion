# Principles
Checked: 2026-12-25

One page for the next person who changes this code, and for anyone asked to explain it.

## Product principles
- It reads a line of Greek hexameter and says what the metre settles, and only that: one reading fits, several fit, none
  fits, or the search was too large.
- Several readings are never cut down to the first one, and a line without a reading is never given one.
- "Unique" means unique under the rules written here. It is not the word of an edition, and Homer breaks one of the rules:
  see the first open row.
- Left out on purpose: a dictionary of vowel lengths, other metres, and run-together vowels across two words.

## Design principles
- What the spelling does not say is carried on as "either" and never guessed, `src/greekscan/quantity.py`.
- The metre is a list of 32 foot patterns, and a reading is tried against each of them, `src/greekscan/metre.py`.
- Vowels are run together only when the line does not scan without it, and as seldom as will do, `scan` in
  `src/greekscan/metre.py`.
- A letter that is not known stops the line. Leaving it out would take a sound away without a trace,
  `src/greekscan/orthography.py`.
- The table in the README is written by a program and compared on every push, `verify_all.py`.

## Threat model
Worth protecting: the word "unique". A wrong scansion looks just like a right one, and who knows no Greek cannot see the
difference. Nobody attacks this; the danger is a missing rule. Left out on purpose: speed on large texts.

| What could go wrong | What stops it | Proof |
| :-- | :-- | :-- |
| The check accepts everything, so that every line is certified | A right line is spoilt at one place after the other, and each time it must be refused. Seen red with a check that always says yes | `tests/test_metre.py::test_flipping_any_single_weight_is_caught`, `tests/test_metre.py::test_dropping_a_syllable_is_caught` |
| A length that the spelling leaves open is decided by the program, and a line becomes unique for no reason | Alpha, iota and upsilon, and a stop before l or r, must come out as undecided. Seen red with either one decided | `tests/test_phonology.py::test_a_dichronon_standing_open_is_undecided`, `tests/test_phonology.py::test_stop_plus_liquid_is_left_undecided` |
| A letter from another alphabet, a Latin o for an omicron, is dropped, and the rest scans | The line is refused and the letter is named. Seen red without the refusal | `tests/test_metre.py::test_a_letter_it_cannot_read_is_named_rather_than_dropped` |
| Several readings fit and the first one is called unique | The three lines of the sample must give two unique and one ambiguous. Seen red with this very mistake | `tests/test_cli.py::test_standard_input_is_utf8_whatever_the_console_uses` |
| The rules change and the table in the README does not | The table is computed again and compared. Seen red with one number changed | `.github/workflows/ci.yml::python verify_all.py` |
| A certificate is wrong. In front of the names Zakynthos and Skamandros Homer leaves a short vowel light, and the program always counts it as heavy. Odyssey 9.24 comes out as "unique" with two vowels run together that are two syllables; without that the program finds no reading at all | Nothing. The README says so | OPEN: leave a short vowel in front of a word that begins with z or sk undecided, and test it with this line |
| A pair of vowels is missing in the list of diphthongs, or one too many is in it. Without eta-upsilon, or with omega-upsilon added, all 196 tests stay green | Nothing for these pairs | OPEN: one test for each of the eight pairs, and one for the pair that is left out |
| The sample is not what Homer wrote. Its three lines are quoted from memory, and the table rests on them alone | Nothing. The README says so | OPEN: compare them with an edition, and measure on a real text, as `STUDY.md` plans |
