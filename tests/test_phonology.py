"""Phonology: what the spelling says, syllable by syllable.

These test the half of the project that reads Greek. Every case is a rule that
can be stated without reference to any particular poem, so none of them depends
on quoting a text correctly.
"""

import pytest

from greekscan.orthography import is_diphthong, letters
from greekscan.quantity import EITHER, HEAVY, LIGHT, weight, weights
from greekscan.syllable import syllabify


class TestLetters:
    def test_acute_grave_and_breathings_are_discarded(self):
        seq = letters("ἄνθρωπὸς")
        assert [l.char for l in seq] == list("ανθρωποσ")
        assert not any(l.marks for l in seq)

    def test_final_sigma_folds_to_sigma(self):
        assert [l.char for l in letters("ος")] == ["ο", "σ"]

    def test_punctuation_and_spaces_are_not_sounds(self):
        assert [l.char for l in letters("ω, ε.")] == ["ω", "ε"]

    def test_word_boundaries_are_recorded(self):
        seq = letters("τω τε")
        assert seq[1].char == "ω" and seq[1].word_final
        assert seq[2].char == "τ" and seq[2].word_initial

    def test_written_elision_removes_the_vowel_entirely(self):
        # An apostrophe means the vowel is not there to be counted.
        assert [l.char for l in letters("ἄλγε' ἔθηκε")][:4] == ["α", "λ", "γ", "ε"]

    @pytest.mark.parametrize("variant, plain", list(zip("ϲϐϑϕϖϰϱ", "σβθφπκρ")))
    def test_the_other_code_points_for_a_letter_are_that_letter(self, variant, plain):
        # Lunate sigma and the curled forms are what some editions print.
        assert [l.char for l in letters(f"ο{variant}ο")] == ["ο", plain, "ο"]

    def test_iota_subscript_survives_as_a_length_mark(self):
        (vowel,) = [l for l in letters("ᾳ") if l.is_vowel]
        assert vowel.explicitly_long


class TestDiphthongs:
    def test_a_space_prevents_a_diphthong(self):
        first, second = letters("ε ι")
        assert not is_diphthong(first, second)
        assert len(syllabify("ε ι")) == 2
        assert weights("ε ι") == [LIGHT, EITHER]

    def test_a_real_diphthong_is_one_nucleus(self):
        seq = letters("οι")
        assert is_diphthong(seq[0], seq[1])

    @pytest.mark.parametrize("pair", ("αι", "αυ", "ει", "ευ", "ηυ", "οι", "ου", "υι"))
    def test_each_of_the_eight_is_one_heavy_syllable(self, pair):
        assert weights("τ" + pair + "τω") == [HEAVY, HEAVY]

    def test_omega_upsilon_is_left_out_on_purpose(self):
        assert len(syllabify("τωυτω")) == 3

    @pytest.mark.parametrize("word", ("κα[ὶ]", "κα(ὶ)", "κα⟨ὶ⟩", "κα\u00adὶ", "κα\u200bὶ", "κα†ὶ"))
    def test_an_editors_mark_inside_a_word_does_not_split_it(self, word):
        assert weights(word + " τω") == weights("καὶ τω") == [HEAVY, HEAVY]

    def test_a_dash_between_two_words_does(self):
        assert len(syllabify("τα—ιτω")) == 3

    def test_a_diaeresis_breaks_the_pair(self):
        seq = letters("οϊ")
        assert not is_diphthong(seq[0], seq[1])

    @pytest.mark.parametrize("word", ("ὀιστός", "ἀίω", "πάις", "ἐύς", "ἀυτή"))
    def test_an_accent_or_breathing_on_the_first_vowel_keeps_the_pair_apart(self, word):
        # Greek writes both on the second vowel of a diphthong (οἰστός, παῖς,
        # αὐτή), so on the first they say the same as a diaeresis: ὀϊστός.
        first = next(i for i, l in enumerate(letters(word)) if l.is_vowel)
        assert not is_diphthong(*letters(word)[first:first + 2])

    @pytest.mark.parametrize("word", ("οἰστός", "παῖς", "αὐτή", "εὖ", "Αἴας", "υἱός"))
    def test_on_the_second_vowel_they_leave_the_diphthong_alone(self, word):
        first = next(i for i, l in enumerate(letters(word)) if l.is_vowel)
        assert is_diphthong(*letters(word)[first:first + 2])

    def test_a_pair_that_is_not_a_diphthong_stays_apart(self):
        seq = letters("ωε")
        assert not is_diphthong(seq[0], seq[1])


class TestSyllabification:
    def test_open_syllables_split_on_the_single_consonant(self):
        syllables = syllabify("τωτετε")
        assert len(syllables) == 3
        assert not any(s.closed for s in syllables)

    def test_two_consonants_close_the_syllable_before_them(self):
        syllables = syllabify("εστι")
        assert len(syllables) == 2
        assert syllables[0].closed and [l.char for l in syllables[0].coda] == ["σ"]

    def test_a_double_consonant_closes_on_its_own(self):
        syllables = syllabify("εζω")
        assert syllables[0].closed, "zeta is worth two consonants"

    def test_stop_plus_liquid_is_left_undecided(self):
        syllables = syllabify("επρω")
        assert syllables[0].optionally_closed

    @pytest.mark.parametrize("words", ("ἐκ λόγου", "ἐκ ῥοῆς"))
    def test_a_stop_and_a_liquid_in_different_words_always_close(self, words):
        # The choice exists only inside one word: ἐκ λόγου is ἐκ.λό.γου.
        first = syllabify(words)[0]
        assert first.closed and not first.optionally_closed
        assert weight(first) == HEAVY

    def test_a_stop_and_a_liquid_that_open_a_word_are_still_undecided(self):
        assert syllabify("τε κρατος")[0].optionally_closed

    def test_a_long_vowel_before_a_vowel_is_open_to_correption(self):
        syllables = syllabify("τω ετε")
        assert syllables[0].correptable

    def test_trailing_consonants_close_the_last_syllable(self):
        assert syllabify("τωτον")[-1].closed

    def test_a_line_with_no_vowels_yields_nothing_rather_than_raising(self):
        assert syllabify("στ") == []


class TestWeight:
    def test_short_vowel_standing_open_is_light(self):
        assert weight(syllabify("τε")[0]) == LIGHT

    def test_long_vowel_is_heavy(self):
        assert weight(syllabify("τω")[0]) == HEAVY

    @pytest.mark.parametrize("vowel", ("α̂", "ᾶ", "ᾶ", "ῖ", "ῦ"))
    def test_a_circumflex_marks_a_long_vowel(self, vowel):
        assert letters(vowel)[0].explicitly_long
        assert weights(vowel) == [HEAVY]

    def test_a_closed_syllable_is_heavy_whatever_its_vowel(self):
        assert weight(syllabify("εστι")[0]) == HEAVY

    def test_a_dichronon_standing_open_is_undecided(self):
        assert weight(syllabify("τα")[0]) == EITHER

    def test_a_diphthong_is_heavy(self):
        assert weight(syllabify("ται")[0]) == HEAVY

    def test_stop_plus_liquid_after_a_short_vowel_is_undecided(self):
        assert weight(syllabify("επρω")[0]) == EITHER

    def test_stop_plus_liquid_after_a_long_vowel_is_still_heavy(self):
        # The vowel is long, so the cluster cannot change the weight.
        assert weight(syllabify("ωπρω")[0]) == HEAVY

    def test_correption_makes_a_long_final_vowel_undecided(self):
        assert weights("τω ετε")[0] == EITHER
