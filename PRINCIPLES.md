# Principles
Checked: 2026-12-31

One page for the next person who changes this code, and for anyone asked to explain it.

## Product principles
- It reads a line of Greek hexameter and says what the metre settles, and only that: one reading fits, several fit, none
  fits, or the search was too large.
- Several readings are never cut down to the first one, and a line without a reading is never given one.
- "Unique" means unique under the rules written here and for the text as it is spelled. How often that is also a scholar's
  reading is measured on the whole Iliad, and the number stands in the README.
- Left out on purpose: a dictionary of vowel lengths, other metres, and run-together vowels across two words.

## Design principles
- What the spelling does not say is carried on as "either" and never guessed, `src/greekscan/quantity.py`.
- The metre is a list of 32 foot patterns, and a reading is tried against each of them, `src/greekscan/metre.py`.
- The spelling is left only when the line does not scan without it, and as seldom as will do. All four known ways to leave
  it count alike, so that none is taken for another, `src/greekscan/licence.py` and `scan` in `src/greekscan/metre.py`.
- A letter that is not known stops the line. Leaving it out would take a sound away without a trace,
  `src/greekscan/orthography.py`.
- The tables in the README are written by a program and compared on every push, `verify_all.py`.

## Threat model
Worth protecting: the word "unique". A wrong scansion looks just like a right one, and who knows no Greek cannot see the
difference. Nobody attacks this; the danger is a missing rule.

| What could go wrong | What stops it | Proof |
| :-- | :-- | :-- |
| The check accepts everything, so that every line is certified | A right line is spoilt at one place after the other, and each time it must be refused. Seen red with a check that always says yes | `tests/test_metre.py::test_flipping_any_single_weight_is_caught`, `tests/test_metre.py::test_dropping_a_syllable_is_caught` |
| A length that the spelling leaves open is decided by the program, and a line becomes unique for no reason | Alpha, iota and upsilon, and a stop before l or r, must come out as undecided. Seen red with either one decided | `tests/test_phonology.py::test_a_dichronon_standing_open_is_undecided`, `tests/test_phonology.py::test_stop_plus_liquid_is_left_undecided` |
| A letter from another alphabet, a Latin o for an omicron, is dropped, and the rest scans | The line is refused and the letter is named. Seen red without the refusal | `tests/test_metre.py::test_a_letter_it_cannot_read_is_named_rather_than_dropped` |
| Several readings fit and the first one is called unique | The three lines of the sample must give two unique and one ambiguous. Seen red with this very mistake | `tests/test_cli.py::test_standard_input_is_utf8_whatever_the_console_uses` |
| The rules change and the table in the README does not | The table is computed again and compared. Seen red with one number changed | `.github/workflows/ci.yml::python verify_all.py` |
| One licence is mistaken for another. Offered synizesis alone, the program certified 69 false ones among 220 on the Iliad | Every known licence is weighed at the same price, and two that would each do make the line ambiguous. Seen red with synizesis alone | `tests/test_licence.py::test_two_licences_that_would_each_do_leave_the_line_ambiguous`, `tests/test_licence.py::test_zakynthos_is_no_longer_certified_with_a_synizesis` |
| A rule is wrong or missing and nobody notices | Every certificate on 16,517 lines of Homer and Hesiod is set against a scholar's scansion, and the counts must be those in the README. Seen red with a diphthong taken out of the list and with a licence taken away | `.github/workflows/ci.yml::python verify_all.py` |
| A pair of vowels is missing in the list of diphthongs, or one too many is in it | One test for each of the eight pairs, and one for the pair that is left out. Seen red with either change | `tests/test_phonology.py::test_each_of_the_eight_is_one_heavy_syllable`, `tests/test_phonology.py::test_omega_upsilon_is_left_out_on_purpose` |
| An editor's bracket or a soft hyphen splits a diphthong, and the line gets a syllable too many | Such marks are passed over inside a word. Seen red without it | `tests/test_phonology.py::test_an_editors_mark_inside_a_word_does_not_split_it` |
| A long line with many places to run vowels together keeps the program busy for hours | Only divisions into 12 to 17 syllables are built. Seen red: no answer in 40 seconds | `tests/test_synizesis.py::test_a_long_line_with_sites_under_the_limit_is_answered_at_once` |
| The text itself is spelled without its diaereses, and a wrong certificate follows | Nothing: the line is a legal hexameter as it stands. The README says so | OPEN: warn when a long text has no diaeresis at all |
| The sample is not what Homer wrote | Its three lines are those of the text behind `corpus/iliad.tsv` and of the Odyssey beside it, compared by eye | OPEN: the study in `STUDY.md` still has to be run on several poems |
