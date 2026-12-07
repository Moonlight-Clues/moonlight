# CHEM1: the re-pin, and the proof that only the chemical-codes block changed

*Ticket CHEM1, 6 Dec 2026. One commit holds the re-pin; it changes no code.*

## What is pinned

`tests/ds1/words_before.json`: the visible words of four medicine pages (DS1's test 12): a long-named
abemaciclib page, abemaciclib (112 px drawing), sildenafil (140 px drawing) and an antibody (eculizumab).

## What changed

3 lines of that file: the three pages that have a molecule drawing (`long`, `small112`, `small140`). The
antibody page (`protein`) is unchanged. Each of the three gained exactly one run of words, the block:

    Chemical codes SMILES <the SMILES> InChIKey <the InChIKey> From ChEMBL data (CC BY-SA 3.0)

(the SMILES and key being the medicine's own, from the two data files). The words are all UNSIGNED.

## The proof

The old pins are kept byte for byte (`cmp` against `git show 36ab811:tests/ds1/words_before.json` says
identical) in `tests/ds1/words_before_pre_chem1.json`. `tests/test_chem_block_is_the_only_change_chem1.py`
checks, with saved files only:

1. the same four pages are pinned before and after;
2. the antibody page is word for word what it was;
3. on each of the other three, the new words contain the block exactly once, taking that run out gives the
   old words back exactly, and the length grew by exactly the block's length plus one space;
4. the old pins file is main's own bytes.

```
test_the_same_four_pages_are_pinned_before_and_after PASSED
test_the_antibody_page_is_word_for_word_what_it_was PASSED
test_each_page_with_a_drawing_gained_exactly_the_block_and_nothing_else PASSED
test_the_old_pins_are_main_s_own_bytes PASSED
4 passed
```

Separately, `tests/test_chem_block_chem1.py::test_the_block_changes_nothing_else_on_the_page` renders a page
with and without the block and shows that taking the block's HTML out gives the other page exactly.

## Not re-pinned

The 72 disease-page hashes in `tests/med3/disease_pages_before.json`: disease pages do not carry the medicine
page's style or block, and their test still passes unchanged.
