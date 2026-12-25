"""The engine: join fetch and filter into one step.

Give it a disease and a list of targets. It fetches the paths for the
targets, up to AT_ONCE of them at the same time, and hands them all to the
sorting tray in filter.py. The paths are put back in the order the targets
were given, so the answer is the same as fetching one after another.
find_clues does not rank. find_ranked_clues then puts the shown groups in
Kashish's order using rank.py, and only counts the groups that are left out.

sort_into_tabs makes the three tabs of the page (ticket 5.3): Approved,
In trials and New clues. It joins the medicines the tray found to be
already approved with Open Targets' own list for the disease.

fetch_neighbours(disease) asks for the medicine lists of the disease's
direct parents and direct children (ticket 2.12), side by side.
sort_into_tabs gives a medicine found only there a label saying where the
database lists it.

Ticket 2.13, honest proof on Approved cards. An Approved card whose only
approval receipt is the link to Japan's general list gets the line
JAPAN_LINE (ApprovedMedicine.proof_note). looks_wrong(disease_id) reads the
corrections list in moonlight/corrections.json: the medicines confirmed
to look wrong for that disease. Their cards get a red warning.

Ticket 2.14, a box for narrower diseases. The main Approved list holds
only medicines approved on the disease's own entry. One approved only on a
child entry goes in Tabs.narrower, the folded box "Approved for a narrower
disease". ApprovedMedicine.source_record picks the link a card shows as
"Source record": a regulator's approval receipt first (ticket 2.53), then any
approval receipt.

Ticket 2.17, a quiet line on approvals with no regulator record. An
Approved card whose medicine has no approval report from a regulator
(fetch.REGULATOR_SOURCES) gets the line NO_REGULATOR_LINE, in the same
place as the Japan line (ApprovedMedicine.proof_note). The line itself
never moves a card: since ticket 2.42 the page moves a main-list card
that carries it, or the Japan line, into its own folded box (see below).
A medicine with no reports at all gets the line too. If it
has reports and none says where it comes from (answers saved before this
ticket), the card gets no line: not said is not the same as no.

Ticket 3.7, the opposite-way line. one_way_proteins(approved, wrong) reads
the main Approved list and says which proteins its medicines all turn the
same way. opposite_way(clue, one_way) then says on which of a clue's
proteins the card carries OPPOSITE_LINE. Nothing is moved or hidden.

Ticket 2.28, the opposite-way box. opposite_box(new_clues, one_way) names
the new clues that carry OPPOSITE_LINE on at least one protein, in the
list's own order. The page shows them in one folded box at the bottom of
the New clues tab, labelled OPPOSITE_BOX_LABEL. Nothing is removed.

Ticket 2.27, the box for approvals that look wrong. Kashish's decision of
23 Nov: a medicine with a red warning sits in its own folded box on the
Approved tab, not on the main list. wrong_approvals_box(approved,
disease_id) names the cards of the main Approved list that carry a red
warning for the disease, in the list's own order. Ticket 3.16 (Q7, 25 Nov):
it is also handed the narrower box and the wider-group box, and names
their red cards too, A to Z with the main list's: a red warning is never
hidden in a closed box. The page shows them in
one folded box at the bottom of the Approved tab, labelled
WRONG_APPROVALS_BOX_LABEL, and leaves them out of the tab's number.
sort_into_tabs is not changed: the cards are still on its approved list.

Ticket 2.42, the box for approvals with no regulator record. Kashish's
decisions of 24 Nov: a card on the main Approved list that carries
NO_REGULATOR_LINE or JAPAN_LINE sits in its own folded box on the Approved
tab, directly above the red box, and is not counted in the tab's number.
no_regulator_box(approved, disease_id) names those cards, in the list's own
order, leaving out any card the red box already holds: the red box wins.
The box is labelled NO_REGULATOR_BOX_LABEL. sort_into_tabs is not changed,
and neither is any card: it keeps its grey line and only moves.
confirm_by_label(approved, disease_id) first marks the main-list cards on
moonlight/confirmed.json, a list written by hand: an approval the official
label confirms (confirmed_by_label). Such a card has no grey line, shows
the label as its source, and stays on the main list.

Ticket 3.17 (Q8). source_overrides() reads moonlight/source_overrides.json,
a list written by hand: for a medicine and a disease (or "*" for every
page), the link to the medicine's own current label. override_sources()
gives the Approved cards it names (main list and both folded boxes) that
link as their Source record, before any other choice. Nothing else changes.

Ticket 2.68 (part B), Japan cards link the PMDA English summary.
pmda_summaries() reads moonlight/pmda_summaries.json: for a medicine and a
disease, the link to PMDA's English review report or approval summary that
names the disease, and the approval date it gives. link_pmda_summaries()
gives the main-list cards it names that carry JAPAN_LINE that link as their
Source record, and pmda_line(year) in place of JAPAN_LINE. Such a card then
leaves the Japan folded box (no_regulator_box) for the main list. A card
with no entry keeps JAPAN_LINE.

Ticket 2.18, a second red warning, and clues left out by hand. A
corrections entry's note is one of two sentences (CORRECTION_NOTES);
ticket 2.55 added a third, THIRD_NOTE, and ticket CORR7 a fourth, COMBINATION_NOTE, and ticket SAFE4 a fifth, MEDICINE_NOTE.
warning_words(disease_id) says which red words each listed card shows: its
own entry's. pushes_wrong_way(disease_id) reads moonlight/left_out.json, a
list written by hand: for that disease those medicines are not shown in
New clues (leave_out), and wrong_way_line says how many. No code ever
writes to that file: only a hand check may remove a card.

Ticket 2.21, a box for more medicines in trials. sort_into_tabs is also
handed the disease's own list as records (fetch.fetch_listed_medicines).
A medicine on it that is in a trial for the disease and approved for
something else, by the same rule as In trials (filter.group_of), and is
nowhere else on the page, goes in Tabs.more_in_trials: the folded box
under the In trials list. keep_out(more, ids) takes out the medicines a
hand-written list names for this disease. Today's In trials list is not
touched.

Ticket 2.24, a box for new medicines in trials. A medicine on the disease's
own list that is in a trial for the disease and that no form we can see
says is approved for anything goes in Tabs.new_in_trials: a second folded
box, under the one from ticket 2.21. If the list cannot tell whether it is
approved for something (fetch.OnList.all_seen is False), it stays out of
both boxes. keep_out works for this box too.

Ticket 2.26, a hand-written list of missing approvals. approvals_by_hand()
reads moonlight/approvals.json: medicines whose official label names a
disease, but which the database does not record as approved for it.
added_by_hand(disease_id) gives the entries for one disease, without the
ones on the corrections list for it. sort_into_tabs puts each of them on
the main Approved list, and nowhere else on the page. Its card carries
ADDED_LINE and links to the label. Nothing new is asked of Open Targets.

Ticket 2.30. An entry whose medicine is on left_out.json for that disease is
not added either. approvals_left_out() lists such clashes.

Ticket 2.31, a quiet line for withdrawal reports. withdrawal_notes(tabs,
on_list, neighbours) says which cards of the Approved tab carry
WITHDRAWAL_LINE: the ones whose list holds a report with the stage
WITHDRAWAL. It is worked out after sort_into_tabs, which is not changed.
No card is hidden, moved or reordered. The older "Withdrawn" warning flag
is a different thing and still hides a medicine.

Ticket 2.33, "only some people". An entry of approvals.json may also say
"limited": true: its official label covers only some people with the
disease. Its card then carries a second grey line, LIMITED_LINE
(ApprovedMedicine.limit_note), under the hand-added line, which is
unchanged. Moonlight never writes which people.

Ticket 2.39, the same line on a card the database records. limits_by_hand()
reads moonlight/limits.json, a hand-written list: medicine, disease, date and
the label read by hand. limit_notes(tabs, disease_id, listed, on_list) says
which cards of the main Approved list carry LIMITED_LINE: the ones whose id,
or the id of one of their forms, is written there for this disease. Like
withdrawal_notes, it is worked out after sort_into_tabs, which is not
changed. A card added from approvals.json is marked there instead: the same
pair in both files is refused.

Ticket 2.40, the older flag with a regulator's approval. Kashish's answers
of 24 Nov: a medicine the older "Withdrawn" flag hides comes back on the
main Approved list when the searched disease's own list has it approved
there and holds an APPROVAL report for it from a regulator
(fetch.REGULATOR_SOURCES). A WITHDRAWAL report on that list does not keep it
out. Its card carries WITHDRAWAL_LINE (withdrawal_notes). Everything else
the flag hides stays hidden, in every tab and every box. _comes_back says
which; the lists it reads are the ones already fetched.

Ticket 2.51, withdrawals written by hand (Shreshth, option A of 25 Nov).
withdrawals_by_hand() reads moonlight/withdrawals.json, a hand-written list
in the form of limits.json: medicine, disease, date and the source, an https
link to the maker's or a regulator's own statement. hand_withdrawal_notes()
says which cards of the main Approved list carry HAND_WITHDRAWAL_LINE: the
ones whose id, or the id of one of their forms, is written there for this
disease. It is a sticky note like the others: no card is hidden, moved,
re-counted or re-ordered. A card that already carries WITHDRAWAL_LINE (from
Open Targets) keeps only that one: the api merges the two, the database's
line first.

Ticket 3.19, Q15: withdrawn in one region (decision of 25 Nov, Shreshth with
Kashish's counsel; signed sheet 26 Nov). An entry of withdrawals.json may
carry one more key, "region", exactly "US" or "EU". Its card then carries
that region's sentence of REGION_LINES instead of HAND_WITHDRAWAL_LINE. Only
the grey line changes: the card stays in its list or box, nothing moves and
nothing turns red. An entry with no region keeps HAND_WITHDRAWAL_LINE.

Ticket 3.18 (Q9, Kashish's decision of 25 Nov), no wider-group box for
groups that are too broad. broad_group_ids() reads moonlight/broad_groups.json,
a list written by hand: one entry per group, with its disease_id, name, date
and reason. A medicine that would go in the folded box "Approved for a wider
group" only through groups on that list is not shown. One that also gets
there through a group not on the list stays, its label as it was. Like a
sieve on that one box only: every other box and tab is worked out as before,
so the card taken out does not come back as a new clue. A box left empty is
not shown, as before.

Ticket 2.63 (W1, words signed by Kashish 26 Nov). wider_labels_by_hand()
reads moonlight/wider_labels.json, a list written by hand: one entry per
card, with the medicine, the disease, the group the official label names
("group", in the label's own words), the date and the label. wider_label_notes
says which cards of the main Approved list carry WIDER_LABEL_LINE with that
group. A sticky note like limit_notes: no card moves. A pair that
corrections.json also holds is refused, so a red card never carries it.

Ticket 2.65 (sheet W4, W5; Kashish's answers of 26 Nov). Where a medicine
was withdrawn is a fact about the medicine, not the page. An entry of
withdrawals.json with a region (W4) now names that medicine's card on every
page, on the main Approved list and in both folded boxes (narrower, wider
group): "the same medicine should say the same thing wherever it shows". An
entry with no region is as it was: its own disease's main list only. The
database's own line still wins on a card that has one. discontinued_by_hand()
reads moonlight/discontinued.json, a hand-written list of medicines whose
maker stopped selling them while the approval was never withdrawn (W5):
medicine, date and source, no disease. discontinued_notes() gives every
Approved-tab card of such a medicine, on every page, DISCONTINUED_LINE, in
place of any other withdrawal line and even where there was none. Clue and
In trials cards are never named. A medicine on both lists stops the app.

Ticket NARROW1. Some cards sit on the main Approved list although their
official label names just a narrower form of the disease (open-angle
glaucoma on the glaucoma page). narrower_by_hand() reads
moonlight/narrower_hand.json, a list written by hand after a person read
each label on DailyMed: the medicine, the disease, the subtype in the
label's own words, the label's link, the date it was read and a quote of
15 words or fewer. With the switch NARROWER_HAND_LIST_ENABLED on,
move_to_narrower() takes each listed card off the main Approved list and
puts it in the folded box "Approved for a narrower disease", A to Z, the
same card with narrower_hand_label(subtype) as its label. It no longer
counts as approved for this disease. With the switch off (the default)
nothing is read and nothing moves: every page is as it was.

preload(disease_ids) fills the saved results for a list of diseases ahead
of time. From a terminal:

    python -m moonlight.engine MONDO_0015924 EFO_0000685
"""

import contextvars
import datetime
import heapq
import json
import logging
import os
import pathlib
import re
import sys
import threading
import urllib.parse
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field, replace
from typing import Callable, Dict, Iterable, List, Optional, Set, Tuple, TypeVar

from moonlight import correction_ids, fetch, hand_list_moves, medicine_names
from moonlight.fetch import fetch_approved, fetch_disease, fetch_family, fetch_paths
from moonlight.fetch import fetch_targets, fetch_withdrawn
from moonlight.fetch import Listed, OnList
from moonlight.filter import (
    ALREADY_APPROVED,
    BEING_STUDIED,
    GROUPS,
    NEW_CLUE,
    NOT_APPROVED,
    SHOWN_GROUPS,
    UNCLEAR_LINK,
    group_of,
    sort_paths,
)
from moonlight.rank import Clue, rank_clues
from moonlight.records import (
    STAGE_ORDER, Disease, Medicine, MedicineForm, Path, Target, stronger_stage,
)
from moonlight import trials

_log = logging.getLogger("moonlight.engine")

AT_ONCE = fetch.AT_ONCE  # 15: the most proteins, or extra disease entries, fetched at the same time (set in fetch.py, which sizes its connection pool to match)
PRELOAD_TARGETS = 25  # the same number of proteins cli.py looks at

# Ticket 2.13, Kashish's decisions of 16 Nov.
# Every report from Japan's medicines agency carries this one link, to its
# general list of approved medicines, not to a record about the medicine
# and the disease. Read from the live API on 2026-11-16 and saved in
# fixtures/approval_proof/: all 52 of its reports there have this link and
# no report from anywhere else has it. Compared letter for letter.
JAPAN_LIST = (
    "https://www.pmda.go.jp/english/review-services/reviews/"
    "approved-information/drugs/0001.html"
)
# Kashish's words, exactly. Changing them needs her approval.
JAPAN_LINE = (
    "Approved in Japan, according to the database. Moonlight could not "
    "find the exact record for this disease."
)
# Ticket 2.68. Shreshth's words of 26 Nov (Kashish signs 27 Nov), exactly.
# {year} is the year of the summary's approval date. Changing them needs
# Kashish's approval. Never "verified on full label".
PMDA_LINE = "Approved in Japan (English summary, {year}). The full label is in Japanese."
# Ticket 2.17, Kashish's decision of 18 Nov. Her words, exactly. Changing
# them needs her approval.
NO_REGULATOR_LINE = (
    "The database lists this as approved, but gives no regulator record for it."
)
# Ticket 3.7, Kashish's words, exactly. Changing them needs her approval.
OPPOSITE_LINE = "Opposite way to the approved medicines for this disease."
# Ticket 2.28. The label of the folded box at the bottom of the New clues
# tab. Proposed in the ticket of 23 Nov. Changing it needs Kashish's approval.
OPPOSITE_BOX_LABEL = "These push the opposite way to the approved medicines for this disease."
# Ticket 2.27. The label of the folded box at the bottom of the Approved
# tab. Proposed in the ticket of 24 Nov. Changing it needs Kashish's approval.
WRONG_APPROVALS_BOX_LABEL = (
    "The database lists these as approved for this disease. They look like mistakes."
)
# Ticket 2.42. The label of the folded box directly above the red box.
# Worded by MAIN 3, chosen by Kashish (option A) on 24 Nov. Changing it
# needs Kashish's approval.
NO_REGULATOR_BOX_LABEL = (
    "The database lists these as approved, but gives no regulator record for them."
)
WRONG_WARNING = "A doctor has told us this looks like a mistake in the database."
CORRECTION_NOTE = "A doctor confirmed this looks wrong."  # the first note
# Ticket 2.18, Kashish's words of 19 Nov, exactly. The second note an entry
# may carry. A card with this note shows these same words in red.
SECOND_NOTE = (
    "This looks like a mistake in the database. The official label is for "
    "a different disease."
)
# Ticket 2.55, Kashish's words of 25 Nov (signed Q10, answer A), exactly. The
# third note an entry may carry. A card with this note shows these same words
# in red. Changing them needs her approval.
THIRD_NOTE = "A blood thinner cannot be a treatment for a bleeding disease."
# Ticket CORR7 (MAIN 13, 12 Dec 2026). The fourth note, for a combination or kit label
# whose indication belongs to another medicine in it. Worded in CORR7 and approved by
# Shreshth on 12 Dec 2026. A card with this note shows these same words in red.
COMBINATION_NOTE = (
    "This looks like a mistake in the database. The official label is for a "
    "combination or kit, and another medicine in it treats this disease."
)
# An entry's note is exactly one of these. Note -> the red words on the card.
# Ticket SAFE4 (MAIN 17, 22 Dec 2026), Shreshth's sentence, exactly. Changing it needs approval.
MEDICINE_NOTE = (
    "This looks like a mistake in the database. The official label is for "
    "a different medicine."
)
RED_WORDS = {CORRECTION_NOTE: WRONG_WARNING, SECOND_NOTE: SECOND_NOTE, THIRD_NOTE: THIRD_NOTE,
             COMBINATION_NOTE: COMBINATION_NOTE, MEDICINE_NOTE: MEDICINE_NOTE}
CORRECTION_NOTES = tuple(RED_WORDS)
# Ticket 2.21, Kashish's words of 22 Nov, exactly. The label of the folded
# box under the In trials list. Changing them needs her approval.
MORE_IN_TRIALS_LABEL = (
    "More medicines in trials for this disease. They do not act on one of "
    "the 25 proteins."
)
# Kashish's words of 23 Nov, exactly. The last words on every card of that
# box. Only this sentence: a box card has no protein, so it says nothing
# about one. Changing them needs her approval.
MORE_IN_TRIALS_ENDING = "Never start, stop or change any medicine without a doctor."
# Ticket 2.24, Kashish's words of 23 Nov, exactly. The label of the second
# folded box under the In trials list. Changing them needs her approval.
# Its cards end with MORE_IN_TRIALS_ENDING, the same sentence.
NEW_IN_TRIALS_LABEL = (
    "New medicines being tested for this disease. The database records no "
    "approval for them for any disease."
)
# Ticket 2.26, Kashish's words of 23 Nov, exactly. The grey line on a card
# added from the hand-written list. Changing them needs her approval.
ADDED_LINE = (
    "This approval is missing from the database. We added it from the "
    "official label."
)
# Ticket 2.31, Kashish's words of 23 Nov, exactly. The grey line on an
# Approved-tab card whose list holds a WITHDRAWAL report. Changing them
# needs her approval.
# Ticket LBL1 (9 Dec 2026): new words, UNSIGNED until Kashish signs them. They replace
# her words of 23 Nov ("The database records a withdrawal for this medicine in some
# country or region."); medicine_page.WITHDRAWAL_LINE is the same sentence.
WITHDRAWAL_LINE = (
    "The database records a withdrawal of this medicine in at least one country or "
    "region. That does not mean it is withdrawn everywhere."
)
# Ticket 2.33, Kashish's words of 23 Nov, exactly. One more grey line on a
# card added from the hand-written list, when its entry says "limited": the
# official label covers only some people with the disease. Moonlight never
# writes which people. Changing these words needs her approval.
LIMITED_LINE = "The label covers only some people with this disease."
# Ticket 2.63 (W1). A grey line under a main-list card's other lines, when
# the card's official label names a wider group that includes the disease.
# {group} is the label's own words, from wider_labels.json. Words signed by
# Kashish on 26 Nov; changing them needs her approval.
WIDER_LABEL_LINE = "The label names {group}, which includes this disease."
# Ticket SAFE8. The two lines and the box heading, signed by Shreshth on 25 Dec 2026, exactly.
# RETIRED_LINE: a grey line on a main-list card whose use a label once named and no label names
# now. SUPPORTING_LINE: on a card whose label is for a medicine given beside the treatment;
# such a card sits in its own folded box, headed SUPPORTING_BOX_LABEL, not on the main list.
# Changing them needs a signature.
RETIRED_LINE = "No longer on the label."
SUPPORTING_LINE = "Supports the treatment. It is not the treatment."
SUPPORTING_BOX_LABEL = "Not a treatment for this disease."
# Ticket 2.51. One more grey line, in the place and style of WITHDRAWAL_LINE,
# on a card the hand-written withdrawals list names. Proposed by MAIN 3;
# Kashish signs or changes these words. Changing them needs her approval.
HAND_WITHDRAWAL_LINE = (
    "The maker or a regulator has withdrawn this medicine from the market."
)
# Ticket 3.19, Q15. The grey line, instead of HAND_WITHDRAWAL_LINE, for an
# entry of the hand-written withdrawals list that names one region. The
# signed words of 26 Nov, exactly. Changing them needs Kashish's approval.
REGION_LINES = {
    "US": "Its approval was withdrawn in the US. It may still be sold elsewhere.",
    "EU": "Its approval was withdrawn in the EU. It may still be sold elsewhere.",
}

# Ticket 2.65 (W5). The grey line, in place of any other withdrawal line, on
# an Approved-tab card of a medicine on the hand-written discontinued list.
# Kashish's signed words of 26 Nov, exactly. Changing them needs her approval.
DISCONTINUED_LINE = "The maker stopped selling it. Its approval was never withdrawn."

# Ticket 3.1, Kashish's decisions of 25 Nov (spoken). Under each gene on a
# clue card, one line says why the gene is linked to the disease. A kind of
# evidence counts when its score for that gene and disease is at least
# EVIDENCE_CUTOFF (out of 1). The kinds are named in this table's order, at
# most EVIDENCE_MOST of them. A gene linked only by papers still gets the
# line. No kind at the cut-off: no line. Open Targets' kind for the medicine
# itself ("known_drug", called "clinical" in data 26.09) is not here: it
# would argue in a circle. Every other kind not here is ignored too.
# The engine sends only the ids. The page types these words once; this is
# its copy, and tests/test_gene_evidence.py checks the two match. Changing
# the words needs her approval.
EVIDENCE_CUTOFF = 0.5
EVIDENCE_MOST = 3
# Decision 1 of 25 Nov. "somatic_mutation" counts only when the disease is a
# cancer: its therapeutic areas include this one, "cancer or benign tumor".
# When the areas were not sent, it is not known to be a cancer: no tumours.
CANCER_AREA = "MONDO_0045024"
CANCER_ONLY = "somatic_mutation"
# Decision 2 of 25 Nov. Curated inherited-gene evidence counts as the kind
# it stands for. Only the kind's own id is ever sent, so its name is said once.
EVIDENCE_SAME_AS = {"genetic_literature": "genetic_association"}
EVIDENCE_START = "Linked to this disease by: "
EVIDENCE_NAMES = {
    "genetic_association": "inherited gene changes",
    "somatic_mutation": "gene changes found in tumours",
    "animal_model": "studies in animals",
    "affected_pathway": "a body process the gene is part of",
    "rna_expression": "how active the gene is in the disease",
    "literature": "found together in research papers",
}
CORRECTIONS_FILE = pathlib.Path(__file__).resolve().parent / "corrections.json"
CORRECTION_KEYS = {"medicine_id", "disease_id", "date", "note"}
# Optional. The official regulator label read for this entry, or "" when no
# label-read record gave one. The page does not read it. Any other extra
# key is still refused.
CORRECTION_LABEL = "label"
# Ticket 2.18. The clues left out by hand. Nothing in Moonlight writes here.
LEFT_OUT_FILE = pathlib.Path(__file__).resolve().parent / "left_out.json"
LEFT_OUT_KEYS = {"medicine_id", "disease_id", "date"}
# Ticket G9, Kashish's decision 9 (3 Dec 2026). The one extra key a left-out
# entry may carry: where the entry came from, a link or a DECISIONS.md
# reference. tests/test_left_out_source_g9.py makes it required on new entries.
LEFT_OUT_EXTRA_KEY = "source"
# Ticket 2.26. The approvals added by hand. Nothing in Moonlight writes here.
APPROVALS_FILE = pathlib.Path(__file__).resolve().parent / "approvals.json"
APPROVAL_KEYS = {"medicine_id", "name", "disease_id", "date", "label"}
# Ticket 2.33. The one extra key an entry may carry, and only as true.
APPROVAL_EXTRA_KEY = "limited"
# Ticket 2.39. The cards the database records as approved whose official
# label covers only some people with the disease. Nothing in Moonlight
# writes here.
LIMITS_FILE = pathlib.Path(__file__).resolve().parent / "limits.json"
LIMIT_KEYS = {"medicine_id", "disease_id", "date", "label"}
# Ticket SAFE8. The cards whose label does not make the medicine a treatment for the disease
# today, written by hand after a person read the label. kind is a key of LABEL_LINES. label is
# the link to the label that was read: the page links it and never copies its words.
# Append-only. Nothing in Moonlight writes here.
LABEL_LINES_FILE = pathlib.Path(__file__).resolve().parent / "label_lines.json"
LABEL_LINE_KEYS = {"medicine_id", "disease_id", "date", "kind", "label"}
RETIRED, SUPPORTING = "retired", "supporting"
LABEL_LINES = {RETIRED: RETIRED_LINE, SUPPORTING: SUPPORTING_LINE}  # kind -> the card's grey line
# Ticket 2.51. The medicines their maker or a regulator has withdrawn, written
# by hand. Nothing in Moonlight writes here.
WITHDRAWALS_FILE = pathlib.Path(__file__).resolve().parent / "withdrawals.json"
WITHDRAWAL_KEYS = {"medicine_id", "disease_id", "date", "source"}
# Ticket 3.19. The one extra key an entry may carry, and only as a key of
# REGION_LINES.
WITHDRAWAL_EXTRA_KEY = "region"
# Ticket 2.65. The medicines their maker stopped selling, whose approval was
# never withdrawn, written by hand after a person read the source. No disease:
# it is about the medicine. Nothing in Moonlight writes here.
DISCONTINUED_FILE = pathlib.Path(__file__).resolve().parent / "discontinued.json"
DISCONTINUED_KEYS = {"medicine_id", "date", "source"}
# Ticket LBL1. A hand note on a card: one sentence, written in the entry, for a
# medicine on one disease's list ("disease_id" is a disease id) or on every page
# ("disease_id" is "*"). The words are UNSIGNED until Kashish signs them. Nothing
# in Moonlight writes here.
CARD_NOTES_FILE = pathlib.Path(__file__).resolve().parent / "card_notes.json"
CARD_NOTE_KEYS = {"medicine_id", "disease_id", "date", "source", "note"}
CARD_NOTE_EVERYWHERE = "*"
# Ticket NARROW1. Cards whose official label names a narrower form of the
# disease, and not the disease as a whole, written by hand after a person read
# the label on DailyMed. Append-only. Read while the switch below is on, never otherwise.
# Nothing in Moonlight writes here.
NARROWER_HAND_FILE = pathlib.Path(__file__).resolve().parent / "narrower_hand.json"
NARROWER_HAND_KEYS = {"medicine_id", "disease_id", "subtype", "source", "date", "quote"}
# Ticket CORR6 (MAIN 13, 12 Dec 2026): an entry may also say who signed its box words and when. Both or neither.
NARROWER_SIGNED_KEYS = {"signed_by", "signed_on"}
NARROWER_HAND_SETTING = "NARROWER_HAND_LIST_ENABLED"
NARROWER_HAND_SOURCE = "https://dailymed.nlm.nih.gov/"  # every source is a DailyMed label
NARROWER_QUOTE_MOST_WORDS = 15
# Ticket 2.42. Approvals the database has, confirmed by hand from the
# official label. Nothing in Moonlight writes here.
CONFIRMED_FILE = pathlib.Path(__file__).resolve().parent / "confirmed.json"
CONFIRMED_KEYS = {"medicine_id", "disease_id", "date", "label"}
# Ticket 3.10, Q1 (decided by MAIN 4, 25 Nov). The scan medicines: their
# Approved cards keep their place and carry a tag. Written by hand; nothing in
# Moonlight writes here. An entry's disease is EVERY_PAGE ("*") when the tag
# is on that medicine's card on every page.
DIAGNOSTIC_FILE = pathlib.Path(__file__).resolve().parent / "diagnostic.json"
DIAGNOSTIC_KEYS = {"medicine_id", "disease_id", "date", "label"}
EVERY_PAGE = "*"
# The signed word, in capitals. Changing it needs Kashish's approval.
DIAGNOSTIC_TAG = "DIAGNOSTIC"
# Ticket 3.17 (Q8). The medicine's own current label, chosen by hand, that
# an Approved card's Source record opens before any other choice. disease_id
# may be EVERY_PAGE. note is the label's indication sentence, word for word;
# evidence_file is the worksheet it was read in. Nothing in Moonlight
# writes here.
SOURCE_OVERRIDES_FILE = pathlib.Path(__file__).resolve().parent / "source_overrides.json"
SOURCE_OVERRIDE_KEYS = {"medicine_id", "disease_id", "url", "date", "note", "evidence_file"}
# Ticket CORR5. A link a card must stop showing on one disease's page, because a
# person read it and it is another medicine's label. Only that link comes off the
# card: it stays where it was, approved as before, and keeps its other links.
# reason is words for the record; the page does not show them. Nothing in
# Moonlight writes here.
SOURCE_UNLINKS_FILE = pathlib.Path(__file__).resolve().parent / "source_unlinks.json"
SOURCE_UNLINK_KEYS = {"medicine_id", "disease_id", "url", "date", "reason"}
# Ticket 2.68. PMDA's English summaries, found by hand (part A): for a
# medicine and a disease, the summary's approval date (YYYY-MM-DD) and the
# https link on pmda.go.jp. Nothing in Moonlight writes here.
PMDA_SUMMARIES_FILE = pathlib.Path(__file__).resolve().parent / "pmda_summaries.json"
PMDA_SUMMARY_KEYS = {"medicine_id", "disease_id", "date", "summary_date", "link"}
# The one extra key an entry may carry: where its summary_date was read.
PMDA_EXTRA_KEY = "date_source"
# Ticket 2.69. Another optional key: "original" (the medicine's first approval)
# or "new use" (a later added use). Without it an entry counts as "new use".
PMDA_TYPE_KEY = "approval_type"
PMDA_TYPES = ("original", "new use")
# Ticket 2.69. The region word of a "First approved" line set by a PMDA year.
JAPAN_REGION = "Japan"
# Ticket 3.18. The wider groups too broad for the wider-group box. Nothing in
# Moonlight writes here.
BROAD_GROUPS_FILE = pathlib.Path(__file__).resolve().parent / "broad_groups.json"
BROAD_GROUP_KEYS = {"disease_id", "name", "date", "reason"}
# Ticket D2-F (Kashish's decision 5 A, 3 Dec 2026). A disease on this hand list
# shows no Open Targets description; its "Also called" names and everything
# else stay. Nothing is rewritten and no new source is used.
HIDDEN_DESCRIPTIONS_FILE = pathlib.Path(__file__).resolve().parent / "hidden_descriptions.json"
HIDDEN_DESCRIPTION_KEYS = {"id", "disease_id", "reason", "date"}

# Ticket 2.63. The cards whose label names a wider group. Nothing in Moonlight
# writes here.
WIDER_LABELS_FILE = pathlib.Path(__file__).resolve().parent / "wider_labels.json"
WIDER_LABEL_KEYS = {"medicine_id", "disease_id", "group", "date", "label"}


@dataclass(frozen=True)
class HandLabelLine:
    """One entry of the hand-written list of label lines (ticket SAFE8)."""

    medicine_id: str  # the card's id, or the id of one of its forms
    disease_id: str  # the one disease the entry works for
    kind: str  # RETIRED or SUPPORTING
    label: str  # the official label that was read by hand

    @property
    def line(self) -> str:
        return LABEL_LINES[self.kind]


@dataclass(frozen=True)
class HandWiderLabel:
    """One entry of the hand-written list of wider labels (ticket 2.63)."""

    medicine_id: str  # the card's id, or the id of one of its forms
    disease_id: str  # the one disease the entry works for
    group: str  # the words the label uses for the wider group
    label: str  # the official label that was read by hand


@dataclass(frozen=True)
class HandApproval:
    """One entry of the hand-written list of missing approvals (ticket 2.26)."""

    medicine_id: str  # the id shared by the medicine and its tablet forms
    name: str  # the name the card shows. It comes from the file, not from Open Targets.
    disease_id: str  # the one disease the entry works for
    label: str  # the regulator's own page: the card's source link
    # Ticket 2.33. True if the entry says the label covers only some people
    # with the disease. The card then carries LIMITED_LINE too.
    limited: bool = False


@dataclass(frozen=True)
class HandWithdrawal:
    """One entry of the hand-written list of withdrawals (ticket 2.51)."""

    medicine_id: str  # the card's id, or the id of one of its forms
    disease_id: str  # the one disease the entry works for
    source: str  # the maker's or a regulator's own statement
    # Ticket 3.19. "US" or "EU" if the entry names one region, else None.
    region: Optional[str] = None


@dataclass(frozen=True)
class HandCardNote:
    """One entry of the hand-written card notes (ticket LBL1)."""

    medicine_id: str  # the card's id, or the id of one of its forms
    disease_id: str  # the disease whose list the note is about, or CARD_NOTE_EVERYWHERE
    note: str  # the sentence the card shows
    source: str  # the label (an https link) the sentence was read from


@dataclass(frozen=True)
class HandNarrower:
    """One entry of the hand-written narrower list (ticket NARROW1)."""

    medicine_id: str  # the main Approved card's id
    disease_id: str  # the page the card leaves the main list of
    subtype: str  # the narrower form, in the label's own words
    source: str  # the DailyMed label a person read


@dataclass(frozen=True)
class HandDiscontinued:
    """One entry of the hand-written discontinued list (ticket 2.65)."""

    medicine_id: str  # the card's id, or the id of one of its forms
    source: str  # the page a person read: the maker stopped selling it


@dataclass(frozen=True)
class HandLimit:
    """One entry of the hand-written list of limited labels (ticket 2.39)."""

    medicine_id: str  # the card's id, or the id of one of its forms
    disease_id: str  # the one disease the entry works for
    label: str  # the official label that was read by hand


@dataclass(frozen=True)
class RankedClues:
    """What may be shown, in ranked order, and how many were left out."""

    new_clues: List[Clue]  # one per medicine, ranked
    being_studied: List[Clue]  # one per medicine, ranked
    left_out: Dict[str, int]  # group -> number of medicines. Counts only.
    # Ticket 2.12. How many medicines are not new clues because they are
    # approved on a parent or child entry. Only counted if neighbours are given.
    moved_to_approved: int = 0


@dataclass(frozen=True)
class ApprovedMedicine:
    """One medicine already approved for the disease. It is not a clue.

    It has no rank and is never explained. clue is only used as a holder
    for its paths through the proteins that were looked at.
    """

    id: str  # the id shared by the medicine and its tablet forms
    name: str
    forms: Tuple[str, ...]  # the names of its forms, the parent first
    clue: Optional[Clue]  # None if it acts on none of the proteins looked at
    listed_sources: Tuple[str, ...]  # report links from the disease's own list
    # Ticket 2.12. None if it is approved on the disease's own entry. If it
    # was found only on a child or parent entry, the sentence saying which.
    label: Optional[str] = None
    # Ticket 2.13. The approval receipts from the lists naming it: the links
    # of reports whose own stage is approval. Trial links are not here, and
    # neither are its paths' links: those are about the medicine and the
    # protein, for any disease.
    approval_sources: Tuple[str, ...] = ()
    # Ticket 2.17. Do the lists naming it hold an approval report from a
    # regulator, for any of its forms? True: yes. False: none of those
    # lists holds such a report. None: not said. It is on no list, or on
    # one of them its reports carry no source value.
    regulator_record: Optional[bool] = None
    # Ticket 2.53. The approval receipts whose report's source is a
    # regulator (fetch.REGULATOR_SOURCES), in the order of approval_sources.
    regulator_sources: Tuple[str, ...] = ()
    # Ticket 2.26. None for a medicine the database records as approved.
    # For one added from the hand-written list: the link to its label.
    added_from_label: Optional[str] = None
    # Ticket 2.33. True only for a card added from the hand-written list
    # whose entry says its label covers only some people with the disease.
    limited: bool = False
    # Ticket 2.42. None unless the card is on the hand-written list of
    # confirmed approvals (confirmed.json) for this disease: then the link
    # to the official label that names the disease as an indication.
    confirmed_from_label: Optional[str] = None
    # Ticket 3.17. None unless source_overrides.json names the card for this
    # page: then the link to the medicine's own current label.
    source_override: Optional[str] = None
    # Ticket 2.68. None unless pmda_summaries.json names the card for this
    # page and it carries JAPAN_LINE: then the link to PMDA's English
    # summary, and the year of the approval date that summary gives.
    pmda_link: Optional[str] = None
    pmda_year: Optional[str] = None

    @property
    def limit_note(self) -> Optional[str]:
        """LIMITED_LINE for a hand-added card whose entry is limited, else
        None (ticket 2.33). A second grey line, under proof_note, which
        stays as it is. No card the database records ever has it."""
        if self.added_from_label and self.limited:
            return LIMITED_LINE
        return None

    @property
    def proof_note(self) -> Optional[str]:
        """The one quiet grey line the card carries, or None.

        A card added from the hand-written list of missing approvals
        (ticket 2.26) carries ADDED_LINE, and nothing else: the database
        has no approval receipt for it to check.

        For every other card, like a receipt check with two questions,
        asked in this order:
          1. Is Japan's general list its only approval receipt? Then
             JAPAN_LINE (ticket 2.13), and nothing else. If the card has
             PMDA's English summary (ticket 2.68), pmda_line(year) instead.
          2. Is it known to have no approval report from a regulator
             (regulator_record is False)? Then NO_REGULATOR_LINE
             (ticket 2.17). That includes no approval report at all.
        None if it has a regulator's approval report, or if nobody said
        where its reports come from. A card on the hand-written list of
        confirmed approvals (ticket 2.42) has no line. The line never hides a card. On the
        main Approved list, a card with JAPAN_LINE or NO_REGULATOR_LINE is
        moved into its own folded box (no_regulator_box, ticket 2.42).
        """
        if self.added_from_label:
            return ADDED_LINE
        if self.confirmed_from_label:
            return None  # ticket 2.42: the label confirms it, so no grey line
        if self.approval_sources and all(link == JAPAN_LIST for link in self.approval_sources):
            if self.pmda_link and self.pmda_year:
                return pmda_line(self.pmda_year)  # ticket 2.68: in place of JAPAN_LINE
            return JAPAN_LINE
        if self.regulator_record is False:
            return NO_REGULATOR_LINE
        return None

    @property
    def source_record(self) -> Optional[str]:
        """The one link the card shows as "Source record" (ticket 2.14).

        Like looking for a receipt in drawers, in this order, opening the
        next drawer only if the one before is empty:
          0. the medicine's own current label from source_overrides.json
             (source_override, ticket 3.17), before any other choice;
          1. a hand-written label (added_from_label, then
             confirmed_from_label): that link and nothing else;
          1b. PMDA's English summary (pmda_link, ticket 2.68), for a card
             whose grey line is pmda_line;
          2. a regulator's approval receipt (ticket 2.53): the first of
             regulator_sources that is not Japan's general list. Which
             office wrote it is read from the report's "source" field,
             never guessed from the link;
          3. any exact approval receipt: the first of approval_sources
             that is not Japan's general list;
          4. Japan's general list, if that is its only kind of receipt,
             then the link shown before ticket 2.14: the first of sources.
        Only an https link is ever chosen. None if it has no such link.
        """
        if self.source_override:
            return self.source_override  # ticket 3.17: its own current label
        if self.added_from_label:
            return self.added_from_label
        if self.confirmed_from_label:
            return self.confirmed_from_label  # ticket 2.42: the label, and nothing else
        if self.pmda_link and self.proof_note == pmda_line(self.pmda_year):
            return self.pmda_link  # ticket 2.68: PMDA's English summary
        for link in self.regulator_sources:
            if link.startswith("https://") and link != JAPAN_LIST:
                return link
        receipts = [link for link in self.approval_sources if link.startswith("https://")]
        for link in receipts:
            if link != JAPAN_LIST:
                return link
        for link in receipts[:1] + list(self.sources):
            if link.startswith("https://"):
                return link
        return None

    @property
    def sources(self) -> Tuple[str, ...]:
        """Its report links: the ones on its paths first, then the list's."""
        found: List[str] = []
        for path in self.clue.paths if self.clue else ():
            found.extend(source for source in path.sources if source not in found)
        found.extend(source for source in self.listed_sources if source not in found)
        return tuple(found)

    @property
    def reports(self) -> int:
        """Counted the way a clue's reports are, if it has paths. If it has
        none, the number of report links on the disease's own list."""
        return self.clue.reports if self.clue else len(self.listed_sources)


@dataclass(frozen=True)
class TrialMedicine:
    """One card of a folded box under the In trials list.

    Ticket 2.21, "More medicines in trials": in a trial for the disease,
    approved for something else, and it acts on none of the proteins
    looked at. Ticket 2.24, "New medicines being tested": in a trial for
    the disease and approved for nothing. Either way the card has no path,
    no score and no rank, and it is never explained.
    """

    id: str  # the id shared by the medicine and its tablet forms
    name: str
    forms: Tuple[str, ...]  # the names of its forms on the list, the parent first
    stage: str  # how far it got for this disease: the strongest of its forms
    # Its report links from the disease's own list: the reports for the
    # stage on the card first, then the others.
    sources: Tuple[str, ...] = ()

    @property
    def source_record(self) -> Optional[str]:
        """The one link the card shows: the first https link. None if none."""
        for link in self.sources:
            if link.startswith("https://"):
                return link
        return None


@dataclass(frozen=True)
class Tabs:
    """The three tabs of the page, and how many medicines were left out."""

    # Approved on the disease's own entry, and nothing else. A to Z. No rank.
    approved: List[ApprovedMedicine]
    being_studied: List[Clue]  # one per medicine, ranked
    new_clues: List[Clue]  # one per medicine, ranked
    left_out: Dict[str, int]  # not_approved and unclear_link. Counts only.
    # Ticket 2.12. Approved only on a parent entry: the folded box
    # "Approved for a wider group". A to Z. No rank. Not counted on the tab.
    wider_group: List[ApprovedMedicine] = field(default_factory=list)
    # Ticket 2.14. Approved only on a child entry, or on a child and a
    # parent: the folded box "Approved for a narrower disease". A to Z. No rank.
    narrower: List[ApprovedMedicine] = field(default_factory=list)
    # Ticket 2.21. In a trial for the disease, approved for something else,
    # on none of the proteins looked at: the folded box under the In trials
    # list. Furthest trial stage first, then A to Z. No rank.
    more_in_trials: List[TrialMedicine] = field(default_factory=list)
    # Ticket 2.24. In a trial for the disease, and no form we can see is
    # approved for anything: the second folded box, under that one.
    # Furthest trial stage first, then A to Z. No rank.
    new_in_trials: List[TrialMedicine] = field(default_factory=list)
    # Ticket 2.40. The ids of the main list's cards that the older
    # "Withdrawn" flag would hide, and that came back (_comes_back).
    returned: List[str] = field(default_factory=list)


PARENT = "parent"  # one sheet up: a wider group the database puts the disease in
CHILD = "child"  # one sheet down: a disease the database lists under this one


@dataclass(frozen=True)
class Neighbour:
    """One direct parent or direct child of the disease, with its own list."""

    role: str  # PARENT or CHILD
    disease: Disease
    approved: Tuple[Listed, ...]  # approved on that entry, withdrawn ones left out
    withdrawn: Tuple[Listed, ...]  # on that entry's list and withdrawn in any country


def _joined(names: List[str]) -> str:
    """["a"] -> "a", ["a", "b"] -> "a and b", three -> "a, b and c"."""
    if len(names) == 1:
        return names[0]
    return ", ".join(names[:-1]) + " and " + names[-1]


# Ticket 2.16, Kashish's words, 18 Nov. Both box labels start with this, so
# nobody takes a boxed card as approved for their own disease.
NOT_THIS_EXACT_DISEASE = "Not listed as approved for this exact disease."


def child_label(names: List[str]) -> str:
    """Kashish's words, 16 and 18 Nov. They say only what the database does."""
    return (
        f"{NOT_THIS_EXACT_DISEASE} Approved for {_joined(names)}, "
        "which the database lists under this disease."
    )


def parent_label(names: List[str]) -> str:
    """Ticket LBL1 (9 Dec 2026): new words, UNSIGNED until Kashish signs them. They replace
    her words of 16 and 18 Nov ("Approved for X, a wider group the database puts this
    disease in."), which read as if the medicine were not approved for this disease when
    the label may simply name a narrower type. With two or more names the grammar is for
    many (the one-name sentence is the ticket's own; the many-names grammar is Claude's)."""
    if len(names) == 1:
        group = f"{names[0]}, a wider group that includes this disease"
    else:
        group = f"{_joined(names)}, wider groups that include this disease"
    return (
        f"{NOT_THIS_EXACT_DISEASE} The database lists it as approved for {group}. "
        "The label may name a narrower type."
    )


def narrower_hand_label(subtype: str) -> str:
    """Ticket NARROW1. The label of a card moved into the narrower box by
    narrower_hand.json. The subtype is the label's own words."""
    # UNSIGNED: new words, until Kashish signs them.
    return (f"The database lists it as approved for this disease, "
            f"but its label names a narrower form: {subtype}.")


def evidence_ids(target: Target) -> Tuple[str, ...]:
    """Ticket 3.1. The kinds of evidence a gene's line names, as ids.

    The kinds in EVIDENCE_NAMES whose score reaches EVIDENCE_CUTOFF, in
    that table's order, at most EVIDENCE_MOST. () when none does. A kind
    in EVIDENCE_SAME_AS counts as the kind it names. CANCER_ONLY counts
    only when the disease's areas include CANCER_AREA.
    """
    reached = set()
    for kind, score in target.evidence_scores:
        if score is not None and score >= EVIDENCE_CUTOFF:
            reached.add(EVIDENCE_SAME_AS.get(kind, kind))
    if CANCER_AREA not in target.disease_areas:
        reached.discard(CANCER_ONLY)
    counted = [kind for kind in EVIDENCE_NAMES if kind in reached]
    return tuple(counted[:EVIDENCE_MOST])


def evidence_line(ids: Iterable[str]) -> Optional[str]:
    """The line the page writes for these ids, word for word. None for no ids.

    The page builds the line itself from its own copy of the words; this
    one is kept so the tests can say what the page must show.
    """
    names = [EVIDENCE_NAMES[kind] for kind in ids]
    if not names:
        return None
    return EVIDENCE_START + ", ".join(names) + "."


def find_clues(disease: Disease, targets: Iterable[Target]) -> Dict[str, List[Path]]:
    """Paths for every target, sorted into Kashish's groups.

    Every group is in the answer, even when empty. Only the groups in
    filter.SHOWN_GROUPS may be shown.
    """
    paths: List[Path] = []
    for found in _fetch_all(disease, list(targets)):
        paths.extend(found)
    return sort_paths(paths)


def join_list_records(tray: Dict[str, List[Path]], on_list: Iterable[OnList]) -> Dict[str, List[Path]]:
    """MAIN 8 (FOLD1). A medicine's own list for a disease is the union of
    all its folded forms' rows: the highest stage on any form counts, and
    every form's trial and approval records go with it.

    A protein path knows only the forms that act on the protein. A form that
    is on the disease's own list but has no path (enoxaparin's trial row,
    when only enoxaparin sodium acts on the protein) is added to the path's
    medicine as the list holds it, and the paths are sorted again. So a
    medicine in trials for the disease on any form is in trials, never a New
    clue. A path whose medicine is not on the list is left as it was.
    """
    by_family = {_family_id(entry.medicine): entry for entry in on_list}
    paths: List[Path] = []
    changed = False
    for group in GROUPS:
        for path in tray.get(group, []):
            entry = by_family.get(_family_id(path.medicine))
            if entry is not None:
                have = {form.id for form in path.medicine.forms}
                extra = tuple(form for form in entry.medicine.forms if form.id not in have)
                if extra:
                    path = replace(path, medicine=Medicine(
                        name=path.medicine.name, forms=path.medicine.forms + extra))
                    changed = True
            paths.append(path)
    if not changed:
        return tray
    # Sorted again with the same rule. Within each group the paths keep the
    # order they had; the order shown is the ranking's, not the tray's.
    return sort_paths(paths)


Answer = TypeVar("Answer")


def _in_lanes(count: int, work: Callable[[int], Answer]) -> List[Answer]:
    """work(0) ... work(count - 1), AT_ONCE at a time, answers by lane number.

    Like swimmers in five lanes. Each swimmer dives in only after the one
    before has dived in, so they always start in the order given. They swim
    at the same time, and the results are written down by lane number, not
    by who touched the wall first.
    """
    if not count:
        return []
    # go[n] is set when number n may start. The first may start at once.
    go = [threading.Event() for _ in range(count + 1)]
    go[0].set()

    def one(number: int) -> Answer:
        go[number].wait()
        fetch.started(go[number + 1].set)  # the next starts when this one has begun
        try:
            return work(number)
        finally:
            fetch.started(None)
            go[number + 1].set()  # also if it never asked, or went wrong

    with ThreadPoolExecutor(max_workers=AT_ONCE) as pool:
        # Ticket P3. Each lane carries the page's choice (fetch.page: the copy
        # or live) into its thread, so every lane asks the same place.
        waiting = [pool.submit(contextvars.copy_context().run, one, number)
                   for number in range(count)]
        try:
            return [answer.result() for answer in waiting]
        except BaseException:
            for answer in waiting:
                answer.cancel()  # do not start the ones still in the queue
            # A cancelled lane never sets the next one's start: set them all, or a
            # running lane waits for ever and the pool never closes (ticket LANES1).
            for start in go:
                start.set()
            raise


def _fetch_all(disease: Disease, targets: List[Target]) -> List[List[Path]]:
    """fetch_paths for every target, side by side, answers in target order."""
    return _in_lanes(len(targets), lambda number: fetch_paths(disease, targets[number]))


def fetch_neighbours(disease: Disease) -> List[Neighbour]:
    """The medicine list of every direct parent and direct child (ticket 2.12).

    One step up and one step down only. Parents first, then children, each
    in Open Targets' order. The lists are asked for side by side, by lane
    number, with the same question as the disease's own list. So they are
    asked twice and saved for a day like every other answer.
    """
    family = fetch_family(disease)
    entries = [(PARENT, entry) for entry in family.parents]
    entries += [(CHILD, entry) for entry in family.children]

    def one(number: int) -> Neighbour:
        role, entry = entries[number]
        # The second question is the same one, answered from the saved results.
        return Neighbour(role, entry, tuple(fetch_approved(entry)), tuple(fetch_withdrawn(entry)))

    return _in_lanes(len(entries), one)


def find_ranked_clues(
    disease: Disease, targets: Iterable[Target], neighbours: Iterable[Neighbour] = ()
) -> RankedClues:
    """The shown groups as ranked Clues, and the left-out groups as counts.

    A medicine that acts on two proteins is one Clue, and one in a count.
    No medicine from a left-out group is named in the answer.

    With neighbours (ticket 2.12) the same rule as the page is followed:
      - a medicine approved on a parent or child entry is never a new clue.
        It is only counted, in moved_to_approved;
      - a medicine in trials for this exact disease stays as it is;
      - a medicine a parent's or child's list marks as withdrawn is shown
        nowhere, and is counted in not_approved.
    """
    tray = find_clues(disease, targets)
    neighbours = list(neighbours)
    withdrawn_ids = {entry.id for neighbour in neighbours for entry in neighbour.withdrawn}
    labelled_ids = {
        entry.id for neighbour in neighbours for entry in neighbour.approved
    } - withdrawn_ids

    kept: Dict[str, List[Path]] = {group: [] for group in GROUPS}
    moved = set()  # names. A medicine that acts on two proteins is still one.
    for group, paths in tray.items():
        for path in paths:
            family_id = _family_id(path.medicine)
            if group in SHOWN_GROUPS and family_id in withdrawn_ids:
                kept[NOT_APPROVED].append(path)  # counted, never named
            elif group == NEW_CLUE and family_id in labelled_ids:
                moved.add(path.medicine.name)
            else:
                kept[group].append(path)
    left_out = {
        # A medicine that acts on two proteins is still one medicine.
        group: len({path.medicine.name for path in kept[group]})
        for group in GROUPS
        if group not in SHOWN_GROUPS
    }
    return RankedClues(
        new_clues=rank_clues(kept[NEW_CLUE]),
        being_studied=rank_clues(kept[BEING_STUDIED]),
        left_out=left_out,
        moved_to_approved=len(moved),
    )


def _read_broad_groups() -> list:
    """The one place the broad groups file is read. Tests replace this."""
    return json.loads(BROAD_GROUPS_FILE.read_text(encoding="utf-8"))


def broad_group_ids() -> Set[str]:
    """The ids of the groups on moonlight/broad_groups.json (ticket 3.18).

    Each entry holds exactly four things: the group's disease id, its name,
    the date (like "2026-11-25") and the reason. An entry not written this
    way, or a group written twice, raises ValueError: the list is never half
    read. This list is written by hand. No code adds to it.
    """
    entries = _read_broad_groups()
    if not isinstance(entries, list):
        raise ValueError("broad_groups.json must hold a list.")
    ids: Set[str] = set()
    for entry in entries:
        if not isinstance(entry, dict) or set(entry) != BROAD_GROUP_KEYS:
            raise ValueError(f"A broad group must hold exactly {sorted(BROAD_GROUP_KEYS)}: {entry!r}")
        if not all(isinstance(entry[key], str) and entry[key] for key in BROAD_GROUP_KEYS):
            raise ValueError(f"A broad group needs an id, a name, a date and a reason: {entry!r}")
        datetime.date.fromisoformat(entry["date"])  # ValueError if it is not a real date
        if entry["disease_id"] in ids:
            raise ValueError(f"A broad group is written twice: {entry!r}")
        ids.add(entry["disease_id"])
    return ids


def _read_hidden_descriptions() -> list:
    """The one place the hidden descriptions file is read. Tests replace this."""
    return json.loads(HIDDEN_DESCRIPTIONS_FILE.read_text(encoding="utf-8"))


def hidden_description_ids() -> Set[str]:
    """The ids of the diseases on moonlight/hidden_descriptions.json (ticket D2-F).

    Each entry holds exactly four things: its own id (like "HD-001"), the
    disease id, the reason and the date (like "2026-12-03"). An entry not
    written this way (no reason, a blank reason, a date that is not a real
    one), a disease or an id written twice, raises ValueError: the list is
    never half read. Written by hand. No code adds to it, and no entry is
    ever deleted (tests/test_hand_lists_append_only.py).
    """
    entries = _read_hidden_descriptions()
    if not isinstance(entries, list):
        raise ValueError("hidden_descriptions.json must hold a list.")
    diseases: Set[str] = set()
    own_ids: Set[str] = set()
    for entry in entries:
        if not isinstance(entry, dict) or set(entry) != HIDDEN_DESCRIPTION_KEYS:
            raise ValueError(f"A hidden description must hold exactly {sorted(HIDDEN_DESCRIPTION_KEYS)}: {entry!r}")
        if not all(isinstance(entry[key], str) and entry[key].strip() for key in HIDDEN_DESCRIPTION_KEYS):
            raise ValueError(f"A hidden description needs an id, a disease, a reason and a date: {entry!r}")
        datetime.date.fromisoformat(entry["date"])  # ValueError if it is not a real date
        if entry["disease_id"] in diseases or entry["id"] in own_ids:
            raise ValueError(f"A hidden description is written twice: {entry!r}")
        diseases.add(entry["disease_id"])
        own_ids.add(entry["id"])
    return diseases


def without_hidden_description(disease_id: str, about: dict) -> dict:
    """The "about" block of a disease page, with the description and its
    source taken out when the disease is on the hand list. "Also called"
    and every other key stay as they are (ticket D2-F)."""
    if disease_id not in hidden_description_ids():
        return about
    return {**about, "description": "", "source": None}


def _comes_back(entry: Listed) -> bool:
    """Ticket 2.40. Does a family the disease's OWN list marks as withdrawn
    (fetch.fetch_withdrawn) still go on the main Approved list?

    Like a returned parcel with an official stamp on it: it is let back in
    only when the list says it is approved for this disease and holds an
    approval report from a regulator for it. Approval reports only from TTD
    or ATC, no approval report, or a list that does not say who wrote its
    reports: it stays out. A WITHDRAWAL report on the list does not matter
    here (Kashish's answer B, 24 Nov). A family marked withdrawn only on a
    parent's or child's list never comes through here.
    """
    return entry.approved and entry.regulator_record is True


def _family_id(medicine: Medicine) -> str:
    """The id shared by a medicine and its tablet forms (as in rank.py)."""
    first = medicine.forms[0]
    return first.parent_id or first.id


def _a_to_z(medicine: "ApprovedMedicine"):
    """The Approved tab's order: A to Z, ignoring capitals. The last two
    only make the order the same every time."""
    name = medicine_names.shown(medicine.id, medicine.name)  # NAME1: sorted by the name shown
    return (name.casefold(), name, medicine.id)


def sort_into_tabs(
    tray: Dict[str, List[Path]],
    listed: Iterable[Listed],
    withdrawn_listed: Iterable[Listed] = (),
    neighbours: Iterable[Neighbour] = (),
    on_list: Iterable[OnList] = (),
    by_hand: Iterable[HandApproval] = (),
    confirmed_moved: Iterable[str] = (),
    disease_id: Optional[str] = None,
) -> Tabs:
    """The tray from find_clues and the disease's own list -> the three tabs.

    confirmed_moved (ticket OT2, MAIN 9, 7 Dec): the medicines a confirmed.json entry keyed by a
    retired id carries to this successor page (confirmed_through_moves). One the data shows as
    approved for something (on a neighbour's list, on a path, or on the disease's own list) goes on
    the MAIN Approved list as a main card, out of every other box (wider, narrower, In trials, New
    clues, the two folded trial boxes): the approval was confirmed by hand for the retired id, and
    26.12 files it elsewhere. Only these medicines move; nothing else is added by it.

    Approved has two sources, joined with no medicine twice:
      1. the tray's already_approved group, found through the proteins;
      2. listed: Open Targets' own list of medicines approved for the disease.
    A medicine found only in the list has no paths.

    A medicine and its forms are one item, and the item takes the strongest
    stage of its forms. So if the list says a medicine is approved for the
    disease, every path of that medicine belongs to Approved, whichever
    group the tray put it in. It is then not a clue, and not counted as
    left out.

    Withdrawn comes first (ticket 2.11). If any path says the medicine or
    one of its forms was withdrawn, the medicine is withdrawn in every
    source: it is in no tab, whatever the list says, and it is counted in
    not_approved. A list with no withdrawn note never wins over a path
    that says "withdrawn". A missing note alone is still not guessed.

    withdrawn_listed is the other direction: the families the disease's own
    list marks as withdrawn (fetch.fetch_withdrawn). They are withdrawn in
    every source too, even when a path has no note. One that is approved
    for the disease is counted in not_approved even if it has no path.

    neighbours (ticket 2.12, Kashish's decisions of 16 Nov) are the direct
    parents and direct children with their own lists (fetch_neighbours).
      - Approved on the disease's own entry: as before, no label.
      - Approved only on a child entry, or on a child and a parent: in
        narrower, its own folded box (ticket 2.14), with the child label.
        The child wins. The database sometimes files one disease under
        another, so these are kept out of the main list.
      - Approved only on a parent entry: in wider_group, the folded box,
        with the parent label.
      - Two children, or two parents: both are named in the one label.
      - A medicine with a label is never a new clue. Its paths go with it.
      - What the data says about this exact disease comes first: a medicine
        in trials for the disease stays in being_studied exactly as before,
        and is also shown in Approved or the box with its label. One with
        an unclear link to the disease stays counted in unclear_link too.
      - Withdrawn on a parent's or child's list is withdrawn in every
        source, and counted in not_approved if it was approved there.

    on_list (ticket 2.21, Kashish's decisions of 22 Nov) is the disease's
    own list as records (fetch.fetch_listed_medicines). It only fills
    more_in_trials, the folded box under the In trials list. Like a second
    guest list checked at the door, after everyone else is seated:
      - the same rule as In trials decides (filter.group_of): approved for
        at least one disease, not withdrawn, and a trial stage for this one;
      - withdrawn in any source is left out, as everywhere;
      - a medicine that acts on one of the proteins looked at is never in
        the box, whatever group the tray put it in: the box's label says
        "They do not act on one of the 25 proteins";
      - a medicine on the Approved tab or in one of its boxes is already
        on the page, so it is not in this box.
    Nothing else in the answer changes: the box is worked out last.

    on_list also fills new_in_trials (ticket 2.24, Kashish's decisions of
    23 Nov), the second folded box. The same guest list, read once more
    for the guests the first reading turned away:
      - the list gives it a trial stage for this disease, the same stage
        words as In trials;
      - no form of it that we can see is approved for anything: not on
        the list, and not on a path through one of the proteins;
      - the list must be able to tell (OnList.all_seen). If it names a
        parent or a tablet form it has no row for, the medicine stays out
        of both boxes;
      - withdrawn in any source is left out, as everywhere;
      - a medicine on any tab or in any other box is not in this one.
    A medicine in this box that acts on one of the proteins looked at is
    still counted in left_out as before: the counts keep their meaning.

    by_hand (ticket 2.26, Kashish's decisions of 23 Nov) holds the entries
    of the hand-written list of missing approvals for THIS disease
    (added_by_hand). Like a name written by hand at the bottom of a class
    list: the child sits with the class, and the list says who wrote it in.
      - The medicine is on the main Approved list, A to Z with the others,
        named as the file names it. Its card carries ADDED_LINE and links
        to the label in the file.
      - It is nowhere else on the page: not in In trials, not in New clues,
        not in any folded box, and not counted as left out.
      - Nothing new is asked. If the page already fetched a path for it
        through one of the proteins, the card shows that path. Its forms
        and its report count come from what was already fetched too.
      - Withdrawn comes first, as everywhere: a medicine withdrawn in any
        source is not added, and the page is as if the entry was not there.
      - If the database already records it as approved for this exact
        disease, nothing is missing: its card stays as the database has it.

    Ticket 2.40 (Kashish's answers of 24 Nov) makes one exception to
    "withdrawn comes first". A family on withdrawn_listed that _comes_back
    is not withdrawn on this page, wherever else the flag was seen: on a
    path, or on a parent's or child's list. It is on the main Approved list
    like any other medicine approved there, with its paths, and is not
    counted in not_approved. Its id is in Tabs.returned, so its card
    carries WITHDRAWAL_LINE (withdrawal_notes).

    Ticket 3.18 (Q9, Kashish's decision of 25 Nov). A medicine that would be
    in wider_group only through parents on broad_groups.json (broad_group_ids)
    is left out of wider_group, and is shown nowhere else either. One that
    is approved on a parent not on that list too stays, with the label it
    had, naming every parent. Nothing else in the answer changes.

    Ticket TRIALGAP2, behind TRIALS_FAMILY_FIX_ENABLED (off unless that
    variable is 1, true, on or yes). With it off, every choice below is the
    one above. With it on, two more seats are filled:
      - a medicine approved for nothing, whose missing relatives are all
        in our copy and none of them is approved, goes in new_in_trials;
      - a medicine approved only through a group that is too broad stays
        in the trial box (more_in_trials), still not in the wider-group box.
    MAIN 12: a seat filled only by those two rules needs a ClinicalTrials.gov
    link for this disease. A TTD page or an ATC index page is not one, and
    that card stays out. A card already shown is left as it was: the same
    phase, and the same link first. Only a card these two seats add reads
    its phase from a ClinicalTrials.gov report when the list has one, and
    lists that register link before a TTD page. A new card is not added
    when every ClinicalTrials.gov link it has for this disease is already
    on another card of the same disease: the same trial filed under two ids.
    Withdrawn medicines, the corrections list and left_out.json are not
    touched: those checks still run, here and after.

    Ticket TRIALGAP3, same switch. disease_id is the page's own disease. With
    the switch on, a card the two TRIALGAP2 seats add is shown only when
    (disease_id, its id) is on moonlight/trialgap_allow.json, the cards a hand
    read of each trial marked right. Like a guest list at a door: a new guest
    comes in only if the name is on it. Cards already shown with the switch
    off are not on the door's list and are never asked. With no disease_id
    (the seat rules tested on their own) the list is not read. The switch off
    never reads the list, so every page is the one main draws.
    """
    withdrawn_listed = list(withdrawn_listed)
    # Ticket 2.40. The flagged families that come back, from the disease's own list.
    returned = {entry.id: entry for entry in withdrawn_listed if _comes_back(entry)}
    neighbours = list(neighbours)
    on_list = list(on_list)
    withdrawn_nearby = [entry for neighbour in neighbours for entry in neighbour.withdrawn]
    withdrawn_ids = {
        _family_id(path.medicine)
        for paths in tray.values()
        for path in paths
        if path.medicine.withdrawn is True
    } | {entry.id for entry in withdrawn_listed} | {entry.id for entry in withdrawn_nearby}
    withdrawn_ids -= set(returned)  # ticket 2.40
    listed_by_id = {entry.id: entry for entry in listed if entry.id not in withdrawn_ids}
    for family_id, entry in returned.items():  # ticket 2.40: approved on this exact entry
        listed_by_id.setdefault(family_id, entry)

    # Approved for this exact disease, from either source. These get no label.
    own_ids = set(listed_by_id) | {
        _family_id(path.medicine) for path in tray.get(ALREADY_APPROVED, [])
    }
    # Ticket 2.26. Added by hand: not withdrawn in any source, and not
    # already recorded as approved for this exact disease.
    hand = {
        entry.medicine_id: entry
        for entry in by_hand
        if entry.medicine_id not in withdrawn_ids and entry.medicine_id not in own_ids
    }
    own_ids |= set(hand)  # so it is in no folded box, like any other medicine of this list
    carried_ids = set(confirmed_moved) - withdrawn_ids - own_ids  # ticket OT2 (MAIN 9, 7 Dec)
    carried: Dict[str, List[Listed]] = {}  # carried id -> its neighbours' list entries
    # family id -> where else it is approved: [child names, parent names, entries]
    nearby: Dict[str, Tuple[List[str], List[str], List[Listed]]] = {}
    # Ticket 3.18. Family id -> the ids of the parents it is approved on.
    parent_ids: Dict[str, Set[str]] = {}
    for neighbour in neighbours:
        for entry in neighbour.approved:
            if entry.id in withdrawn_ids or entry.id in own_ids:
                continue
            if entry.id in carried_ids:  # ticket OT2: to the main list, with these entries
                carried.setdefault(entry.id, []).append(entry)
                continue
            found = nearby.setdefault(entry.id, ([], [], []))
            names = found[0] if neighbour.role == CHILD else found[1]
            if neighbour.disease.name not in names:
                names.append(neighbour.disease.name)
            found[2].append(entry)
            if neighbour.role == PARENT:
                parent_ids.setdefault(entry.id, set()).add(neighbour.disease.id)

    # Ticket OT2 (MAIN 9, 7 Dec). The carried medicines the data shows as approved for something.
    lifted = set(carried) | {
        _family_id(path.medicine) for group, paths in tray.items() if group != NOT_APPROVED
        for path in paths if _family_id(path.medicine) in carried_ids
    } | {
        _family_id(entry.medicine) for entry in on_list
        if _family_id(entry.medicine) in carried_ids and entry.medicine.best_stage == fetch.APPROVAL
    }
    own_ids |= lifted  # so it is in neither folded trial box, like any other medicine of this list
    approved_paths: List[Path] = []
    nearby_paths: Dict[str, List[Path]] = {}
    others: Dict[str, List[Path]] = {group: [] for group in GROUPS if group != ALREADY_APPROVED}
    for group, paths in tray.items():
        for path in paths:
            family_id = _family_id(path.medicine)
            if family_id in withdrawn_ids:
                others[NOT_APPROVED].append(path)  # counted, never named
            elif (group == ALREADY_APPROVED or family_id in listed_by_id or family_id in hand
                  or family_id in lifted):
                approved_paths.append(path)
            elif family_id in nearby:
                nearby_paths.setdefault(family_id, []).append(path)
                if group in (BEING_STUDIED, UNCLEAR_LINK):
                    # What the data says about this exact disease comes
                    # first: it stays in In trials, or stays counted as an
                    # unclear link, exactly as before.
                    others[group].append(path)
            else:
                others[group].append(path)

    approved: List[ApprovedMedicine] = []
    seen = set()
    for clue in rank_clues(approved_paths):  # only to join each medicine's paths
        family_id = _family_id(clue.medicine)
        seen.add(family_id)
        entry = listed_by_id.get(family_id)
        if family_id in hand:
            approved.append(_added_medicine(hand[family_id], clue, on_list))
        else:
            approved.append(_approved_medicine(family_id, clue, [entry] if entry else carried.get(family_id, [])))
    for entry in listed_by_id.values():
        if entry.id not in seen:
            approved.append(_approved_medicine(entry.id, None, [entry]))
    for family_id, entry in hand.items():
        if family_id not in seen:
            approved.append(_added_medicine(entry, None, on_list))
    for family_id in sorted(lifted - seen):  # ticket OT2: lifted, with no path to it here
        if family_id in carried:
            approved.append(_approved_medicine(family_id, None, carried[family_id]))
        else:  # on the disease's own list only (a folded trial box)
            approved.append(_lifted_from_list(family_id, on_list))

    narrower: List[ApprovedMedicine] = []
    wider_group: List[ApprovedMedicine] = []
    broad = broad_group_ids() if parent_ids else set()  # ticket 3.18
    # Ticket TRIALGAP2. Families approved only through a too-broad group.
    # Empty unless the switch is on, so the trial box below is unchanged.
    broad_only: Set[str] = set()
    for family_id, (children, parents, entries) in nearby.items():
        if not children and parent_ids.get(family_id, set()) <= broad:
            if fetch.family_fix_on():
                broad_only.add(family_id)  # stays in the trial box, still not in this one
            continue  # ticket 3.18: only through groups too broad. Shown nowhere.
        paths = nearby_paths.get(family_id)
        clue = rank_clues(paths)[0] if paths else None  # only to join its paths
        if children:  # the child wins over the parent
            narrower.append(_approved_medicine(family_id, clue, entries, child_label(children)))
        else:
            wider_group.append(
                _approved_medicine(family_id, clue, entries, parent_label(parents)))

    approved.sort(key=_a_to_z)
    narrower.sort(key=_a_to_z)
    wider_group.sort(key=_a_to_z)

    acts_on_a_protein = {
        _family_id(path.medicine) for paths in tray.values() for path in paths
    }
    # Ticket 3.28. A box card that a listed salt joined through the hand list
    # (salt_parents.json). Merging never removes a medicine from In trials:
    # in trials for this disease, it stays in this box too.
    merged_by_hand = {
        family_id
        for family_id, (_, _, entries) in nearby.items()
        if any(_joined_by_hand(family_id, entry.forms) for entry in entries)
    }
    more_rows = [
        (
            _trial_medicine(
                entry,
                # A card already in this box (not nearby, or merged by hand) keeps
                # its phase. Only the too-broad seat is new.
                fresh=(_family_id(entry.medicine) in broad_only
                       and _family_id(entry.medicine) in nearby
                       and _family_id(entry.medicine) not in merged_by_hand),
            ),
            (_family_id(entry.medicine) in broad_only
             and _family_id(entry.medicine) in nearby
             and _family_id(entry.medicine) not in merged_by_hand),
            entry,
        )
        for entry in on_list
        if group_of(entry.medicine) == BEING_STUDIED  # the same rule as In trials
        and _family_id(entry.medicine) not in withdrawn_ids
        and _family_id(entry.medicine) not in acts_on_a_protein
        and _family_id(entry.medicine) not in own_ids
        and (_family_id(entry.medicine) not in nearby
             or _family_id(entry.medicine) in merged_by_hand  # ticket 3.28
             or (_family_id(entry.medicine) in broad_only  # ticket TRIALGAP2
                 and _has_register_link(entry)))  # MAIN 12: a new card needs the register
    ]
    # Furthest trial stage first, then A to Z, ignoring capitals. The last
    # two only make the order the same every time.
    more_rows.sort(key=lambda row: _trial_sort(row[0]))  # NAME1: the same key, by the name shown

    # Ticket 2.24. Approved for something, as far as a path can see.
    approved_on_a_path = {
        _family_id(path.medicine)
        for paths in tray.values()
        for path in paths
        if path.medicine.best_stage == fetch.APPROVAL
    }
    new_rows = [
        (_trial_medicine(entry, fresh=not entry.all_seen), not entry.all_seen, entry)
        for entry in on_list
        if _family_seen(entry)  # the list can tell, or (TRIALGAP2) every missing relative is unapproved
        and entry.medicine.best_stage != fetch.APPROVAL  # approved for nothing
        and _is_a_trial(entry.medicine.disease_stage)
        and entry.medicine.withdrawn is not True
        and _family_id(entry.medicine) not in withdrawn_ids
        and _family_id(entry.medicine) not in approved_on_a_path
        and _family_id(entry.medicine) not in own_ids
        and _family_id(entry.medicine) not in nearby
        and (entry.all_seen or _has_register_link(entry))  # MAIN 12: a new card needs the register
    ]
    new_rows.sort(key=lambda row: _trial_sort(row[0]))  # NAME1: the same key, by the name shown
    # Links already on a card main shows, or on a new card kept above.
    # A later new card whose every register link is in this set is the same
    # trial filed under a second id, and is not added.
    shown_ids = {medicine.id for medicine in approved + narrower + wider_group}
    shown_ids |= {
        _family_id(path.medicine)
        for path in others[BEING_STUDIED] + others[NEW_CLUE]
    }
    held_links: Set[str] = set()
    for entry in on_list:
        if _family_id(entry.medicine) in shown_ids:
            held_links.update(_register_links(entry))
    for _card, fresh, entry in more_rows + new_rows:
        if not fresh:
            held_links.update(_register_links(entry))
    more_in_trials = _without_shared_trials(more_rows, held_links)
    new_in_trials = _without_shared_trials(new_rows, held_links)
    if fetch.family_fix_on() and disease_id is not None:  # ticket TRIALGAP3
        more_in_trials = _on_the_allow_list(more_in_trials, more_rows, disease_id)
        new_in_trials = _on_the_allow_list(new_in_trials, new_rows, disease_id)

    return Tabs(
        approved=approved,
        being_studied=rank_clues(others[BEING_STUDIED]),
        new_clues=rank_clues(others[NEW_CLUE]),
        left_out={
            # A medicine that acts on two proteins is still one medicine.
            # So is one that has a path and is also on a withdrawn list.
            NOT_APPROVED: len(
                {path.medicine.name for path in others[NOT_APPROVED]}
                | {entry.name for entry in withdrawn_listed + withdrawn_nearby
                   if entry.approved and entry.id not in returned}  # ticket 2.40
            ),
            UNCLEAR_LINK: len({path.medicine.name for path in others[UNCLEAR_LINK]}),
        },
        wider_group=wider_group,
        narrower=narrower,
        more_in_trials=more_in_trials,
        new_in_trials=new_in_trials,
        returned=[medicine.id for medicine in approved if medicine.id in returned],
    )


def withdrawal_notes(
    tabs: Tabs, on_list: Iterable[OnList], neighbours: Iterable[Neighbour] = ()
) -> Dict[str, str]:
    """Card id -> WITHDRAWAL_LINE, for the Approved-tab cards that carry it
    (ticket 2.31, Kashish's decision of 23 Nov).

    Like a sticky note put on a card after the cards are laid out. Nothing
    is hidden, moved or reordered: tabs is only read.

    tabs is what sort_into_tabs made. on_list is the searched disease's own
    list as records (fetch.fetch_listed_medicines), and neighbours are its
    direct parents and children with their lists: the same ones
    sort_into_tabs was handed.
      - A card on the main Approved list carries the line when the searched
        disease's own list has a WITHDRAWAL report for that medicine, for
        any of its forms. A card added by hand is on that list too.
      - A card in the narrower box or the wider-group box carries it when
        the searched disease's own list has one, or a list the card came
        from has one: a parent's or child's list that says the medicine is
        approved there.
      - Ticket 2.40. A card on the main Approved list that the older
        "Withdrawn" flag would hide and that came back (Tabs.returned)
        carries the line too, report or not.
    Only these cards are ever named. In trials and New clues are not read.
    A list whose reports do not say their stage gives no line: nothing is
    guessed (fetch.OnList.withdrawal_report).
    """
    own = {_family_id(entry.medicine) for entry in on_list if entry.withdrawal_report}
    nearby = {
        entry.id
        for neighbour in neighbours
        for entry in neighbour.approved
        if entry.withdrawal_report
    }
    returned = set(tabs.returned)
    notes = {medicine.id: WITHDRAWAL_LINE for medicine in tabs.approved
             if medicine.id in own or medicine.id in returned}
    for medicine in tabs.narrower + tabs.wider_group:
        if medicine.id in own or medicine.id in nearby:
            notes[medicine.id] = WITHDRAWAL_LINE
    return notes


def _family_seen(entry: OnList) -> bool:
    """Can we tell the family is approved for nothing? (tickets 2.24 and TRIALGAP2).

    The switch off: only when every relative the list named has its own row
    (all_seen), as before. The switch on: also when every relative with no
    row is in our copy and none of those is approved. A relative the copy
    does not hold, or one that is approved, keeps the medicine out. Nothing
    is guessed.
    """
    if entry.all_seen:
        return True
    if not fetch.family_fix_on() or not entry.missing_ids:
        return False
    known = dict(entry.missing_stages)
    for drug_id in entry.missing_ids:
        stage = known.get(drug_id)
        if stage is None or stage == fetch.APPROVAL:
            return False
    return True


def _has_register_link(entry: OnList) -> bool:
    """True when this disease's list holds a ClinicalTrials.gov link.

    Ticket TRIALGAP2, MAIN 12. A card the two new seats add needs one.
    The host of the link is read: clinicaltrials.gov, with or without a
    www. A TTD page or an ATC index page is not one. A report tagged
    ClinicalTrials.gov (study_links) is one too. Nothing is guessed from
    any other host.
    """
    links = list(entry.study_links)
    links.extend(link for link, _stage in entry.reports)
    return any(_register_host(link) for link in links)


def _register_host(link: Optional[str]) -> bool:
    host = (urllib.parse.urlsplit(link or "").hostname or "").lower()
    return host == "clinicaltrials.gov" or host.endswith(".clinicaltrials.gov")


def _register_links(entry: OnList) -> Tuple[str, ...]:
    """The ClinicalTrials.gov links on this disease's list, once each."""
    found: List[str] = []
    for link in list(entry.study_links) + [url for url, _stage in entry.reports]:
        if link and _register_host(link) and link not in found:
            found.append(link)
    return tuple(found)


def _without_shared_trials(rows, held: Set[str]) -> List[TrialMedicine]:
    """Drop a new card whose every register link is already on another card.

    Ticket TRIALGAP2, MAIN 12. rows are (card, fresh, entry), already sorted.
    fresh is a seat this ticket adds. A card already shown is kept, and its
    links are already in held. A new card that stays adds its links, so a
    later copy of the same trial is left out too. The switch off never sets
    fresh, so the lists stay as they were.
    """
    kept: List[TrialMedicine] = []
    for card, fresh, entry in rows:
        links = _register_links(entry)
        if fresh and fetch.family_fix_on() and links and set(links) <= held:
            continue
        if fresh and fetch.family_fix_on():
            held.update(links)
        kept.append(card)
    return kept


# Ticket TRIALGAP3. The TRIALGAP2 cards a hand read marked right, one row each.
TRIALGAP_ALLOW_FILE = pathlib.Path(__file__).with_name("trialgap_allow.json")
TRIALGAP_ALLOW_KEYS = {"disease_id", "medicine_id", "nct_ids", "phase", "reason"}
_trialgap_allow: Optional[Set[Tuple[str, str]]] = None


def _read_trialgap_allow() -> dict:
    """The one place the TRIALGAP3 allow list is read. Tests replace this."""
    return json.loads(TRIALGAP_ALLOW_FILE.read_text(encoding="utf-8"))


def trialgap_allowed() -> Set[Tuple[str, str]]:
    """(disease id, medicine id) for every card on trialgap_allow.json (ticket TRIALGAP3).

    Each row holds exactly disease_id, medicine_id, nct_ids, phase and reason.
    A row written any other way raises ValueError: the list is never half read.
    """
    global _trialgap_allow
    if _trialgap_allow is None:
        data = _read_trialgap_allow()
        rows = data.get("cards") if isinstance(data, dict) else None
        if not isinstance(rows, list):
            raise ValueError("trialgap_allow.json must hold a list under \"cards\".")
        pairs = set()
        for row in rows:
            if not (isinstance(row, dict) and set(row) == TRIALGAP_ALLOW_KEYS
                    and all(isinstance(row[key], str) and row[key]
                            for key in ("disease_id", "medicine_id", "phase", "reason"))
                    and isinstance(row["nct_ids"], list) and row["nct_ids"]
                    and all(isinstance(nct, str) and nct.startswith("NCT") for nct in row["nct_ids"])):
                raise ValueError(f"A trialgap_allow.json row is not written as agreed: {row!r}")
            pairs.add((row["disease_id"], row["medicine_id"]))
        _trialgap_allow = pairs
    return _trialgap_allow


def forget_trialgap_allow() -> None:
    """Drop the cached allow list. Tests that point the file elsewhere call this."""
    global _trialgap_allow
    _trialgap_allow = None


# Ticket REMAP1. A hand remap moves one trial on a disease page from the
# wrong Open Targets medicine id to the right one. Each row names disease_id,
# nct_id, from_medicine_id and to_medicine_id. apply_trial_remaps() rewrites
# on_list before sort_into_tabs: the named reports leave the from family and
# join the to family (making a to row when Open Targets has none).
TRIAL_REMAPS_FILE = pathlib.Path(__file__).with_name("trial_remaps.json")
TRIAL_REMAP_KEYS = {"id", "disease_id", "nct_id", "from_medicine_id", "to_medicine_id",
                    "date", "source", "reason"}
_trial_remaps: Optional[List[dict]] = None


def _read_trial_remaps() -> List[dict]:
    """The one place trial_remaps.json is read. Tests replace this."""
    return json.loads(TRIAL_REMAPS_FILE.read_text(encoding="utf-8"))


def trial_remaps() -> List[dict]:
    """Every row of moonlight/trial_remaps.json."""
    global _trial_remaps
    if _trial_remaps is None:
        rows = _read_trial_remaps()
        if not isinstance(rows, list):
            raise ValueError("trial_remaps.json must hold a list.")
        seen = set()
        for row in rows:
            if not (isinstance(row, dict) and set(row) == TRIAL_REMAP_KEYS
                    and all(isinstance(row[key], str) and row[key]
                            for key in ("disease_id", "nct_id", "from_medicine_id", "to_medicine_id",
                                        "date", "source", "reason"))
                    and row["nct_id"].startswith("NCT")):
                raise ValueError(f"A trial_remaps.json row is not written as agreed: {row!r}")
            correction_ids.check_id(row["id"])
            pair = (row["disease_id"], row["nct_id"])
            if pair in seen:
                raise ValueError(f"trial_remaps.json names the same trial twice: {pair!r}")
            seen.add(pair)
        _trial_remaps = rows
    return _trial_remaps


def forget_trial_remaps() -> None:
    """Drop the cached remap list. Tests that point the file elsewhere call this."""
    global _trial_remaps
    _trial_remaps = None


def _link_matches_nct(link: str, nct_id: str) -> bool:
    if not link or not nct_id:
        return False
    return nct_id.upper() in link.upper()


def _dedupe_pairs(pairs: Iterable[Tuple[str, Optional[str]]]) -> Tuple[Tuple[str, Optional[str]], ...]:
    seen = set()
    found = []
    for pair in pairs:
        if pair not in seen:
            seen.add(pair)
            found.append(pair)
    return tuple(found)


def _without_trial_link_stage(entry: OnList) -> OnList:
    """Drop trial-only disease stages when every register link for them is gone."""
    forms = tuple(
        replace(form, disease_stage=None) if _is_a_trial(form.disease_stage) else form
        for form in entry.medicine.forms
    )
    return replace(entry, medicine=replace(entry.medicine, forms=forms))


def _dedupe_strings(items: Iterable[str]) -> Tuple[str, ...]:
    seen = set()
    found = []
    for item in items:
        if item not in seen:
            seen.add(item)
            found.append(item)
    return tuple(found)


def _split_reports_for_remaps(
    entry: OnList, rows: List[dict],
) -> Tuple[OnList, List[Tuple[dict, Tuple[Tuple[str, Optional[str]], ...]]]]:
    """Take remap rows for one from entry. Return the entry without those trials, and what moved."""
    wanted = {row["nct_id"].upper() for row in rows}
    kept_reports: List[Tuple[str, Optional[str]]] = []
    moved: Dict[str, List[Tuple[str, Optional[str]]]] = {nct: [] for nct in wanted}
    for report in entry.reports:
        nct = next((n for n in wanted if _link_matches_nct(report[0], n)), None)
        if nct is None:
            kept_reports.append(report)
        else:
            moved[nct].append(report)
    kept_links = tuple(link for link in entry.study_links
                       if not any(_link_matches_nct(link, nct) for nct in wanted))
    trimmed = replace(entry, reports=tuple(kept_reports), study_links=kept_links)
    if not kept_links:
        trimmed = _without_trial_link_stage(trimmed)
    lifted = []
    for row in rows:
        reports = tuple(moved[row["nct_id"].upper()])
        if reports:
            lifted.append((row, reports))
    return trimmed, lifted


def _merge_to_entry(existing: Optional[OnList], row: dict,
                    reports: Tuple[Tuple[str, Optional[str]], ...]) -> OnList:
    """One to_medicine row after a remap, joined into any existing on_list entry."""
    to_id = row["to_medicine_id"]
    disease_stage = next((stage for _link, stage in reports if stage), None) or "PHASE_2"
    links = _dedupe_strings(link for link, _stage in reports if link)
    if existing is not None:
        return replace(
            existing,
            reports=_dedupe_pairs(existing.reports + reports),
            study_links=_dedupe_strings((*existing.study_links, *links)),
        )
    facts = fetch.fetch_drug_facts((to_id,))
    fact = facts.get(to_id)
    name = (fact.parent_name or fact.name) if fact is not None else to_id
    best = fact.best_stage if fact is not None and fact.best_stage in STAGE_ORDER else "APPROVAL"
    form = MedicineForm(id=to_id, name=name, best_stage=best, disease_stage=disease_stage)
    return OnList(medicine=Medicine(name=name, forms=(form,)),
                  reports=reports, study_links=links, all_seen=False)


def apply_trial_remaps(on_list: Iterable[OnList], disease_id: str) -> List[OnList]:
    """Rewrite on_list for hand remaps on this disease (ticket REMAP1)."""
    rows = [row for row in trial_remaps() if row["disease_id"] == disease_id]
    if not rows:
        return list(on_list)
    by_from: Dict[str, List[dict]] = {}
    for row in rows:
        by_from.setdefault(row["from_medicine_id"], []).append(row)
    answer = list(on_list)
    for from_id, from_rows in by_from.items():
        index = next((i for i, entry in enumerate(answer)
                      if _family_id(entry.medicine) == from_id), None)
        if index is None:
            continue
        trimmed, lifted = _split_reports_for_remaps(answer[index], from_rows)
        answer[index] = trimmed
        for row, reports in lifted:
            to_id = row["to_medicine_id"]
            to_index = next((i for i, entry in enumerate(answer)
                             if _family_id(entry.medicine) == to_id), None)
            existing = answer[to_index] if to_index is not None else None
            merged = _merge_to_entry(existing, row, reports)
            if to_index is None:
                answer.append(merged)
            else:
                answer[to_index] = merged
    return answer


# Ticket OBS34 (MAIN 13, 13 Dec 2026). A hand drop takes one trial off one disease page when Open
# Targets files the trial under the wrong disease, as when two diseases share a name. Each row names
# id (a permanent correction number, the C-sequence of correction_ids), disease_id, nct_id, date,
# source (the trial's ClinicalTrials.gov page), reason, and signed_by and signed_on: empty until
# Shreshth signs the row, then "Shreshth" and the day, both at once. An unsigned row changes nothing.
# A signed row makes apply_trial_drops() take that trial's reports and links out of the disease's
# on_list; a medicine left with no report and no link leaves on_list, as if Open Targets had never
# linked it. Every other disease the trial is filed under keeps it. A row keyed by a retired disease
# id applies to its successor too (ticket OT2).
TRIAL_DROPS_FILE = pathlib.Path(__file__).with_name("trial_drops.json")
TRIAL_DROP_KEYS = {"id", "disease_id", "nct_id", "medicine_id", "date", "source", "reason", "signed_by", "signed_on"}
# medicine_id: the medicine the trial tests, for the row on /corrections (ticket OBS34, MAIN 13).
TRIAL_DROP_SIGNER = "Shreshth"
_trial_drops: Optional[List[dict]] = None


def _read_trial_drops() -> List[dict]:
    """The one place trial_drops.json is read. Tests replace this."""
    return json.loads(TRIAL_DROPS_FILE.read_text(encoding="utf-8"))


def trial_drops() -> List[dict]:
    """Every row of moonlight/trial_drops.json, signed or not. A row not written as agreed raises
    ValueError, and the list is never half read."""
    global _trial_drops
    if _trial_drops is None:
        rows = _read_trial_drops()
        if not isinstance(rows, list):
            raise ValueError("trial_drops.json must hold a list.")
        seen = set()
        for row in rows:
            if not (isinstance(row, dict) and set(row) == TRIAL_DROP_KEYS
                    and all(isinstance(row[key], str) for key in TRIAL_DROP_KEYS)
                    and all(row[key] and row[key] == row[key].strip()
                            for key in ("disease_id", "nct_id", "medicine_id", "date", "source", "reason"))
                    and re.fullmatch(r"NCT\d{8}", row["nct_id"])
                    and re.fullmatch(r"CHEMBL\d+", row["medicine_id"])
                    and row["source"].startswith("https://clinicaltrials.gov/study/")):
                raise ValueError(f"A trial_drops.json row is not written as agreed: {row!r}")
            correction_ids.check_id(row["id"])
            datetime.date.fromisoformat(row["date"])
            if bool(row["signed_by"]) != bool(row["signed_on"]):
                raise ValueError(f"A trial_drops.json row is signed with both a name and a day: {row!r}")
            if row["signed_by"]:
                if row["signed_by"] != TRIAL_DROP_SIGNER:
                    raise ValueError(f"Only {TRIAL_DROP_SIGNER} signs trial_drops.json: {row!r}")
                datetime.date.fromisoformat(row["signed_on"])
            pair = (row["disease_id"], row["nct_id"])
            if pair in seen:
                raise ValueError(f"trial_drops.json names the same trial twice: {pair!r}")
            seen.add(pair)
        _trial_drops = rows
    return _trial_drops


def forget_trial_drops() -> None:
    """Drop the cached drop list. Tests that point the file elsewhere call this."""
    global _trial_drops
    _trial_drops = None


def dropped_trials(disease_id: str) -> frozenset:
    """The NCT numbers a SIGNED trial_drops.json row takes off this disease page (ticket OBS34)."""
    return frozenset(row["nct_id"].upper() for row in trial_drops()
                     if row["signed_by"] and disease_id in hand_list_moves.applies_to(row["disease_id"]))


def apply_trial_drops(on_list: Iterable[OnList], disease_id: str) -> List[OnList]:
    """Take the signed dropped trials out of on_list for this disease (ticket OBS34). With none,
    on_list comes back as it was, entry for entry."""
    gone = dropped_trials(disease_id)
    if not gone:
        return list(on_list)
    answer = []
    for entry in on_list:
        def hit(link: str) -> bool:
            return any(_link_matches_nct(link, nct) for nct in gone)
        if not any(hit(link) for link, _stage in entry.reports) and not any(hit(link) for link in entry.study_links):
            answer.append(entry)
            continue
        reports = tuple(report for report in entry.reports if not hit(report[0]))
        links = tuple(link for link in entry.study_links if not hit(link))
        if not reports and not links:
            continue  # nothing else links this medicine to the disease
        trimmed = replace(entry, reports=reports, study_links=links)
        if not links:
            trimmed = _without_trial_link_stage(trimmed)
        answer.append(trimmed)
    return answer


def _on_the_allow_list(cards: List[TrialMedicine], rows, disease_id: str) -> List[TrialMedicine]:
    """Ticket TRIALGAP3. Keep a card the TRIALGAP2 seats add only when it is on
    the allow list for this disease. rows are (card, fresh, entry); a card that
    is not fresh was already shown with the switch off and is always kept."""
    fresh_ids = {card.id for card, fresh, _entry in rows if fresh}
    allowed = trialgap_allowed()
    return [card for card in cards
            if card.id not in fresh_ids or (disease_id, card.id) in allowed]


def _register_stage(entry: OnList) -> Optional[str]:
    """The strongest trial stage on a ClinicalTrials.gov report, or None.

    Ticket TRIALGAP2. The list's own stage can be a TTD page's higher phase.
    A card uses the register when one of its reports is a register link with
    a trial stage. No such report: None, and the card keeps the list's stage.
    """
    studies = set(entry.study_links)
    best = None
    for link, stage in entry.reports:
        if link and link in studies and _is_a_trial(stage):
            best = stronger_stage(best, stage)
    return best


def _is_a_trial(stage: Optional[str]) -> bool:
    """Is this stage word a trial in people? The same words filter.group_of
    takes as "being studied": a phase, early or not. Nothing else."""
    return stage is not None and (stage.startswith("PHASE_") or stage.startswith("EARLY_PHASE_"))


def _joined_by_hand(family_id: str, forms) -> bool:
    """Ticket 3.28, FOLD1. True when one of these (id, name) forms joined the
    family through the hand list (salt_parents.json), at any step of the walk
    to the top (fetch._hand_top), not only one step."""
    return any(form_id != family_id and fetch._hand_top(form_id) == family_id
               for form_id, _ in forms)


def _trial_medicine(entry: OnList, *, fresh: bool = False) -> TrialMedicine:
    """One card of either box, from the family's records on the disease's list.

    fresh is a card the two TRIALGAP2 seats add. Only that card, and only
    while the switch is on, takes its phase from a ClinicalTrials.gov report
    and lists that register link before a TTD page. A card already shown
    keeps the phase and the link order it has with the switch off.

    A card for a deuterated form on deuterated_forms.json lists a
    ClinicalTrials.gov link for its phase first, whatever the switch (ticket
    DEUT2). Its phase stays as before, and a register link for another
    phase keeps its place.
    """
    medicine = entry.medicine
    stage = medicine.disease_stage  # the strongest of its forms
    if fresh and fetch.family_fix_on():
        register = _register_stage(entry)  # ticket TRIALGAP2: the register, not TTD
        if register is not None:
            stage = register
    # The receipt for the stage on the card first, then the other links.
    links = [link for link, said in entry.reports if said == stage]
    links += [link for link, _ in entry.reports if link not in links]
    family = _family_id(medicine)
    if fresh and fetch.family_fix_on():
        # MAIN 12: the register link is the one the new card shows, ahead of TTD.
        links = ([link for link in links if _register_host(link)]
                 + [link for link in links if not _register_host(link)])
    elif fetch.own_ingredient(family):
        # Ticket DEUT2: a deuterated form on deuterated_forms.json shows a register
        # link for the card's phase ahead of TTD (tebideutorexant, PCS-499).
        first = list(dict.fromkeys(link for link, said in entry.reports
                                   if said == stage and _register_host(link)))
        links = first + [link for link in links if link not in first]
    return TrialMedicine(
        id=family,
        name=medicine.name,
        forms=tuple(form.name for form in medicine.forms),
        stage=stage,
        sources=tuple(links),
    )


# Ticket T7. The grey line on a medicine whose trials for this disease were
# found on ClinicalTrials.gov and not in Open Targets. The count line and
# the sources line sit on the In trials tab.
CTGOV_TRIAL_LINE = ("Its trials for this disease were found on "
                    "ClinicalTrials.gov, not in Open Targets.")
TRIALS_SOURCES_LINE = "Trials come from Open Targets and ClinicalTrials.gov."
# Ticket T8. The box of names ClinicalTrials.gov listed that matched no medicine.
CTGOV_ONLY_LINE = "Found only on ClinicalTrials.gov."
CTGOV_ONLY_NOTE = ("These are listed on ClinicalTrials.gov. "
                   "Moonlight has no other records for them.")
CTGOV_ONLY_SENT = 300


def trials_count_line(medicines: int, drug_trials: int) -> str:
    """The agreed sentence (MAIN 5, 27 Nov).

    Several medicines: "These [M] medicines are in [N] drug trials on
    ClinicalTrials.gov." One medicine: "This medicine is in [N] drug trials
    on ClinicalTrials.gov." One drug trial is written "1 drug trial".
    """
    trials = "1 drug trial" if drug_trials == 1 else f"{drug_trials} drug trials"
    if medicines == 1:
        return f"This medicine is in {trials} on ClinicalTrials.gov."
    return f"These {medicines} medicines are in {trials} on ClinicalTrials.gov."


@dataclass
class Placed:
    """Where the matched medicines went, after today's tab rules."""

    being_studied: List[Clue]
    new_clues: List[Clue]
    more_in_trials: List[TrialMedicine]
    new_in_trials: List[TrialMedicine]
    grey: Set[str]  # family ids whose card carries CTGOV_TRIAL_LINE
    extra_ncts: Dict[str, Set[str]]  # in-trials family id -> NCT ids from the search
    held: List[str]  # family ids on a hand list: not added


def _trial_card(family_id: str, entry: Optional[OnList], fact, paths) -> TrialMedicine:
    """One box card. A phase Open Targets did not record is left unstated."""
    if entry is not None:
        medicine = entry.medicine
        stage = medicine.disease_stage if _is_a_trial(medicine.disease_stage) else "UNKNOWN"
        links = [link for link, _stage in entry.reports if link]
        return TrialMedicine(
            id=family_id, name=medicine.name,
            forms=tuple(form.name for form in medicine.forms),
            stage=stage, sources=tuple(links))
    if paths:
        medicine = paths[0].medicine
        stage = medicine.disease_stage if _is_a_trial(medicine.disease_stage) else "UNKNOWN"
        return TrialMedicine(
            id=family_id, name=medicine.name,
            forms=tuple(form.name for form in medicine.forms),
            stage=stage, sources=())
    name = fact.parent_name or fact.name
    forms = [name]
    if fact.name and fact.name not in forms:
        forms.append(fact.name)
    return TrialMedicine(id=family_id, name=name, forms=tuple(forms), stage="UNKNOWN", sources=())


def _trial_sort(medicine: TrialMedicine):
    name = medicine_names.shown(medicine.id, medicine.name)  # NAME1: sorted by the name shown
    return (STAGE_ORDER.index(medicine.stage), name.casefold(), name, medicine.id)


def place_matched(tabs: Tabs, on_list, tray, matched, facts, blocked) -> Placed:
    """Matched medicines Open Targets has no trial for, through today's rules.

    tabs, on_list and tray are what the page already worked out. matched is
    the disease-search file's rows (anything with medicine_id and nct_ids).
    facts maps a medicine id the page has not already met to a DrugFact.
    blocked is the corrections list and left_out.json for THIS disease.

    A medicine Open Targets already has a ClinicalTrials.gov trial for is
    left as it is. One approved for this disease, or only for a wider or
    narrower disease, is not given a new In trials card. A hand-listed
    medicine is not added. Nothing here fetches.
    """
    on_list = list(on_list)
    facts = dict(facts or {})
    blocked = set(blocked or ())
    id_to_family: Dict[str, str] = {}

    def bind(form_id: Optional[str], family: str) -> None:
        if form_id:
            id_to_family.setdefault(form_id, family)

    for entry in on_list:
        family = _family_id(entry.medicine)
        bind(family, family)
        for form in entry.medicine.forms:
            bind(form.id, family)
    for paths in tray.values():
        for path in paths:
            family = _family_id(path.medicine)
            bind(family, family)
            for form in path.medicine.forms:
                bind(form.id, family)
    for fact in facts.values():
        family = fact.parent_id or fact.id
        bind(fact.id, family)
        bind(family, family)

    by_family: Dict[str, Set[str]] = {}
    raw_ids: Dict[str, Set[str]] = {}
    for row in matched:
        family = id_to_family.get(row.medicine_id, row.medicine_id)
        fact = facts.get(row.medicine_id)
        if fact is not None and fact.parent_id:
            family = fact.parent_id
        ncts = {str(nct).strip().upper() for nct in (row.nct_ids or ()) if nct and str(nct).strip()}
        by_family.setdefault(family, set()).update(ncts)
        raw_ids.setdefault(family, set()).add(row.medicine_id)

    if not by_family:
        return Placed(
            being_studied=list(tabs.being_studied), new_clues=list(tabs.new_clues),
            more_in_trials=list(tabs.more_in_trials), new_in_trials=list(tabs.new_in_trials),
            grey=set(), extra_ncts={}, held=[])

    already_trial = set(studies_for_this_disease(on_list))
    approved_ids = {medicine.id for medicine in tabs.approved + tabs.narrower + tabs.wider_group}
    being = {_family_id(clue.medicine): clue for clue in tabs.being_studied}
    clues_new = {_family_id(clue.medicine): clue for clue in tabs.new_clues}
    more = {medicine.id: medicine for medicine in tabs.more_in_trials}
    newer = {medicine.id: medicine for medicine in tabs.new_in_trials}
    on_by_family = {_family_id(entry.medicine): entry for entry in on_list}
    paths_of: Dict[str, List[Path]] = {}
    for paths in tray.values():
        for path in paths:
            paths_of.setdefault(_family_id(path.medicine), []).append(path)

    grey: Set[str] = set()
    extra: Dict[str, Set[str]] = {}
    held: List[str] = []

    def on_the_tab(family: str) -> None:
        grey.add(family)
        extra[family] = set(by_family[family])

    for family in sorted(by_family):
        ids = raw_ids[family] | {family}
        if family in already_trial:
            continue
        if ids & blocked:
            held.append(family)
            continue
        if family in being or family in more or family in newer:
            on_the_tab(family)
            continue
        if family in approved_ids:
            grey.add(family)  # the approved card. Not a new In trials card.
            continue
        entry = on_by_family.get(family)
        paths = paths_of.get(family, [])
        fact = facts.get(family)
        if fact is None:
            for drug_id in sorted(ids):
                if drug_id in facts:
                    fact = facts[drug_id]
                    break
        if entry is not None:
            withdrawn = entry.medicine.withdrawn
            best = entry.medicine.best_stage
        elif paths:
            withdrawn = paths[0].medicine.withdrawn
            best = paths[0].medicine.best_stage
        elif fact is not None:
            withdrawn = fact.withdrawn
            best = fact.best_stage
        else:
            continue  # no record to apply the rules to
        if withdrawn is True or best not in STAGE_ORDER:
            continue
        acts = family in paths_of
        card = _trial_card(family, entry, fact, paths_of.get(family, []))
        if best == fetch.APPROVAL:
            clues_new.pop(family, None)
            if acts:
                being[family] = rank_clues(paths_of[family])[0]
            else:
                more[family] = card
            on_the_tab(family)
        elif entry is not None and entry.all_seen:
            newer[family] = card
            on_the_tab(family)
        elif fact is not None and entry is None:
            newer[family] = card
            on_the_tab(family)

    return Placed(
        being_studied=rank_clues(path for clue in being.values() for path in clue.paths),
        new_clues=[clue for clue in tabs.new_clues if _family_id(clue.medicine) in clues_new],
        more_in_trials=sorted(more.values(), key=_trial_sort),
        new_in_trials=sorted(newer.values(), key=_trial_sort),
        grey=grey,
        extra_ncts=extra,
        held=held,
    )


def studies_for_this_disease(on_list: Iterable[OnList]) -> Dict[str, Set[str]]:
    """Family id -> the links of its trial reports for THIS disease (ticket 3.11).

    Like a folder per medicine in the disease's own drawer: Open Targets
    files the disease's own medicine list under the disease's id, so every
    report on it is a record for the page's disease. A report counts only
    if its own stage is a trial in people (_is_a_trial) AND its "source"
    is the trials register (fetch.STUDY_SOURCE, entry.study_links): a TTD
    drug page with a trial stage is not a study. A report whose stage or
    source is not said is left out: nothing is guessed. A family with no
    such report is not in the answer.

    The page uses these only to choose which of a main In trials card's
    own links it opens first (api._one_source). Nothing else changes.
    """
    found: Dict[str, Set[str]] = {}
    for entry in on_list:
        studies = set(entry.study_links)
        links = {link for link, stage in entry.reports
                 if link and link in studies and _is_a_trial(stage)}
        if links:
            found.setdefault(_family_id(entry.medicine), set()).update(links)
    return found


def keep_out(more: Iterable[TrialMedicine], listed: Iterable[str]) -> List[TrialMedicine]:
    """The box without the listed medicines. The rest keep their order.

    Tickets 2.21 and 2.24: no existing rule may be undone by a box under
    the In trials list. more is either box's cards. listed holds
    the family ids a hand-written list names for this disease
    (pushes_wrong_way and looks_wrong). Nothing is counted or said about
    the ones taken out.
    """
    listed = set(listed)
    return [medicine for medicine in more if medicine.id not in listed]


def _approved_medicine(
    family_id: str, clue: Optional[Clue], entries: List[Listed], label: Optional[str] = None
) -> ApprovedMedicine:
    """One item of the Approved tab, from its paths and the lists naming it.

    Named as its paths name it, or as the first list does if it has none.
    Its forms: the ones on its paths first, then the lists', each once.
    """
    forms: Dict[str, str] = {}  # form id -> name, each form once
    for path in clue.paths if clue else ():
        for form in path.medicine.forms:
            forms.setdefault(form.id, form.name)
    sources: List[str] = []
    approval_sources: List[str] = []
    regulator_sources: List[str] = []
    for entry in entries:
        for form_id, name in entry.forms:
            forms.setdefault(form_id, name)
        sources.extend(source for source in entry.sources if source not in sources)
        approval_sources.extend(
            source for source in entry.approval_sources if source not in approval_sources)
        regulator_sources.extend(
            source for source in entry.regulator_sources if source not in regulator_sources)
    # Ticket 2.17. One list with a regulator's approval report is enough.
    # "No regulator record" needs every list naming it to have said so. If
    # one of them did not say, or it is on no list at all, it is not known.
    said = [entry.regulator_record for entry in entries]
    if True in said:
        regulator_record: Optional[bool] = True
    elif said and all(answer is False for answer in said):
        regulator_record = False
    else:
        regulator_record = None
    return ApprovedMedicine(
        id=family_id,
        name=clue.medicine.name if clue else entries[0].name,
        forms=_parent_first(family_id, forms),
        clue=clue,
        listed_sources=tuple(sources),
        label=label,
        approval_sources=tuple(approval_sources),
        regulator_record=regulator_record,
        regulator_sources=tuple(regulator_sources),
    )


def _lifted_from_list(family_id: str, on_list: Iterable[OnList]) -> ApprovedMedicine:
    """Ticket OT2 (MAIN 9, 7 Dec). The main Approved card of a confirmed medicine carried from a
    retired id that the page knows only from the disease's own list: its forms and report links
    there. Not an added card: confirm_by_label gives it its label like any main card."""
    forms: Dict[str, str] = {}
    links: List[str] = []
    name = family_id
    for listed in on_list:
        if _family_id(listed.medicine) != family_id:
            continue
        name = listed.medicine.name
        for form in listed.medicine.forms:
            forms.setdefault(form.id, form.name)
        links.extend(link for link, _ in listed.reports if link not in links)
    return ApprovedMedicine(id=family_id, name=name, forms=_parent_first(family_id, forms or {family_id: name}),
                            clue=None, listed_sources=tuple(links))


def _added_medicine(
    entry: HandApproval, clue: Optional[Clue], on_list: Iterable[OnList]
) -> ApprovedMedicine:
    """One Approved card for a medicine added by hand (ticket 2.26).

    The name is the file's. Everything else is what the page already
    fetched: its paths, if it acts on one of the proteins looked at, and
    its forms and report links on the disease's own list, if it is there.
    A medicine that is in neither has one form, the name in the file.
    """
    forms: Dict[str, str] = {}  # form id -> name, each form once
    for path in clue.paths if clue else ():
        for form in path.medicine.forms:
            forms.setdefault(form.id, form.name)
    links: List[str] = []
    for listed in on_list:
        if _family_id(listed.medicine) != entry.medicine_id:
            continue
        for form in listed.medicine.forms:
            forms.setdefault(form.id, form.name)
        links.extend(link for link, _ in listed.reports if link not in links)
    if not forms:
        forms[entry.medicine_id] = entry.name
    return ApprovedMedicine(
        id=entry.medicine_id,
        name=entry.name,
        forms=_parent_first(entry.medicine_id, forms),
        clue=clue,
        listed_sources=tuple(links),
        added_from_label=entry.label,
        limited=entry.limited,
    )


def _read_approvals() -> list:
    """The one place the approvals file is read. Tests replace this."""
    return json.loads(APPROVALS_FILE.read_text(encoding="utf-8"))


def approvals_by_hand() -> List[HandApproval]:
    """The hand-written list of missing approvals, in the file's order
    (ticket 2.26).

    Each entry holds exactly five things: the medicine's id, the name the
    card shows, the disease's id, the date and the label, an https link to
    the regulator's own page. It may hold one thing more (ticket 2.33):
    "limited": true, for a label that covers only some people with the
    disease. Any other value there, false too, is refused, and so is any
    other extra key. An entry that is not written this way raises
    ValueError, as for corrections: the list is never half read. The same
    medicine and disease written twice with a different name or label is
    refused too.

    This list is written by hand. No code adds to it, and Moonlight never
    creates an approval by itself.
    """
    entries = _read_approvals()
    if not isinstance(entries, list):
        raise ValueError("approvals.json must hold a list.")
    found: Dict[Tuple[str, str], HandApproval] = {}
    for entry in entries:
        keys, limited = APPROVAL_KEYS, False
        if isinstance(entry, dict) and APPROVAL_EXTRA_KEY in entry:
            if entry[APPROVAL_EXTRA_KEY] is not True:
                raise ValueError(
                    f'An approval added by hand may say "limited": true and nothing '
                    f"else there: {entry!r}")
            keys, limited = APPROVAL_KEYS | {APPROVAL_EXTRA_KEY}, True
        pair = _checked_pair(entry, keys, "An approval added by hand")
        name, label = entry["name"], entry["label"]
        if not isinstance(name, str) or not name.strip():
            raise ValueError(f"An approval added by hand needs a name: {entry!r}")
        if not isinstance(label, str) or not label.startswith("https://"):
            raise ValueError(
                f"An approval added by hand needs an https link to its label: {entry!r}")
        approval = HandApproval(pair[0], name, pair[1], label, limited)
        if found.setdefault(pair, approval) != approval:
            raise ValueError(f"An approval is written twice in two different ways: {entry!r}")
    return list(found.values())


def added_by_hand(disease_id: str) -> List[HandApproval]:
    """The approvals added by hand for this disease, for sort_into_tabs.

    An entry works only for the disease written on it. Existing rules
    still win (Kashish, 23 Nov): a medicine on the corrections list for
    this disease, or on the left-out list for it (ticket 2.30), is not
    handed over, so its entry does nothing. A
    withdrawn medicine is turned away by sort_into_tabs, which is where
    the withdrawn notes are known.
    """
    wrong = looks_wrong(disease_id)
    # Ticket 2.30. A medicine left out by hand for this disease is not added.
    left_out = pushes_wrong_way(disease_id)
    return [
        entry for entry in approvals_by_hand()
        if entry.disease_id == disease_id and entry.medicine_id not in wrong
        and entry.medicine_id not in left_out
    ]


def approvals_left_out() -> List[HandApproval]:
    """The clashes (ticket 2.30): entries of the hand-written approvals whose
    medicine is on the left-out list for the same disease. They are not
    added. [] when the two lists agree. A person reads this to fix a file."""
    left_out = left_out_by_hand()
    return [entry for entry in approvals_by_hand()
            if (entry.medicine_id, entry.disease_id) in left_out]


def _read_limits() -> list:
    """The one place the limits file is read. Tests replace this."""
    return json.loads(LIMITS_FILE.read_text(encoding="utf-8"))


def limits_by_hand() -> List[HandLimit]:
    """The hand-written list of limited labels, in the file's order
    (ticket 2.39).

    Each entry holds exactly four things: the medicine's id, the disease's
    id, the date and the label, an https link to the official label that
    was read by hand. Checked the way approvals.json is: an entry not
    written this way raises ValueError, and the list is never half read.
    Two entries for the same medicine and disease are refused, even when
    alike. So is a pair that approvals.json also holds: that card is marked
    there, with "limited": true. One place per card.

    This list is written by hand. No code adds to it.
    """
    entries = _read_limits()
    if not isinstance(entries, list):
        raise ValueError("limits.json must hold a list.")
    found: Dict[Tuple[str, str], HandLimit] = {}
    for entry in entries:
        pair = _checked_pair(entry, LIMIT_KEYS, "A limited label")
        label = entry["label"]
        if not isinstance(label, str) or not label.startswith("https://"):
            raise ValueError(f"A limited label needs an https link to its label: {entry!r}")
        if pair in found:
            raise ValueError(f"A limited label is written twice: {entry!r}")
        found[pair] = HandLimit(pair[0], pair[1], label)
    by_hand = {(entry.medicine_id, entry.disease_id) for entry in approvals_by_hand()}
    for pair in found:
        if pair in by_hand:
            raise ValueError(
                f"{pair} is in both limits.json and approvals.json. A card added by hand "
                f'is marked in approvals.json with "limited": true, not in limits.json.')
    return list(found.values())


def limit_notes(
    tabs: Tabs, disease_id: str, listed: Iterable[Listed] = (), on_list: Iterable[OnList] = ()
) -> Dict[str, str]:
    """Card id -> LIMITED_LINE, for the cards of the main Approved list that
    limits.json marks for this disease (ticket 2.39, Kashish's answer of
    24 Nov).

    Like the withdrawal line, a sticky note put on a card after the cards
    are laid out: tabs is only read. A card matches when its id, or the id
    of one of its forms, is written there with this disease. Its forms are
    the ones the page already fetched: its paths, the disease's own list
    (listed) and the same list as records (on_list). Nothing new is asked.

    Only the main Approved list is read. The narrower and wider boxes, In
    trials and New clues never carry this line.
    """
    wanted = {entry.medicine_id for entry in limits_by_hand() if entry.disease_id == disease_id}
    return {medicine_id: LIMITED_LINE
            for medicine_id in _main_cards_named(wanted, tabs, listed, on_list)}


def _read_label_lines() -> list:
    """The one place the label lines file is read. Tests replace this."""
    return json.loads(LABEL_LINES_FILE.read_text(encoding="utf-8"))


def label_lines_by_hand() -> List[HandLabelLine]:
    """The hand-written list of label lines, in the file's order (ticket SAFE8).

    Each entry holds exactly five things: the medicine's id, the disease's id, the date, the
    kind (a key of LABEL_LINES) and the label, an https link to the official label a person
    read. Checked the way limits.json is: an entry not written this way raises ValueError, and
    the list is never half read. The same pair twice is refused, and so is a pair that
    corrections.json also holds: that card already says it is a mistake.
    """
    entries = _read_label_lines()
    if not isinstance(entries, list):
        raise ValueError("label_lines.json must hold a list.")
    found: Dict[Tuple[str, str], HandLabelLine] = {}
    for entry in entries:
        pair = _checked_pair(entry, LABEL_LINE_KEYS, "A label line")
        kind, label = entry["kind"], entry["label"]
        if not isinstance(kind, str) or kind not in LABEL_LINES:
            raise ValueError(f"A label line's kind is one of {sorted(LABEL_LINES)}: {entry!r}")
        if not isinstance(label, str) or not label.startswith("https://"):
            raise ValueError(f"A label line needs an https link to its label: {entry!r}")
        if pair in found:
            raise ValueError(f"A label line is written twice: {entry!r}")
        found[pair] = HandLabelLine(pair[0], pair[1], kind, label)
    both = sorted(set(found) & corrections()) if found else []
    if both:
        raise ValueError(f"{both[0]} is in both label_lines.json and corrections.json.")
    return list(found.values())


def label_lines(
    tabs: Tabs, disease_id: str, listed: Iterable[Listed] = (), on_list: Iterable[OnList] = ()
) -> Dict[str, HandLabelLine]:
    """Card id -> its label line, for the cards of the main Approved list that label_lines.json
    names for this disease (ticket SAFE8). tabs is only read; a card matches as in limit_notes.
    If two entries name one card (two of its forms), the first in the file's order gives the line."""
    listed, on_list = list(listed), list(on_list)
    found: Dict[str, HandLabelLine] = {}
    for entry in label_lines_by_hand():
        if entry.disease_id == disease_id:
            for medicine_id in _main_cards_named({entry.medicine_id}, tabs, listed, on_list):
                found.setdefault(medicine_id, entry)
    return found


def supporting_box(approved: Iterable[ApprovedMedicine], disease_id: str,
                   lines: Dict[str, HandLabelLine]) -> List[ApprovedMedicine]:
    """The main Approved list's cards that go in the box "Not a treatment for this disease."
    (ticket SAFE8): those whose label line is SUPPORTING, in the list's own order. Nothing is
    taken off the list and no card is changed. The red box wins, as over every other box."""
    approved = list(approved)
    red = {medicine.id for medicine in wrong_approvals_box(approved, disease_id)}
    return [medicine for medicine in approved
            if medicine.id in lines and lines[medicine.id].kind == SUPPORTING and medicine.id not in red]


def _main_cards_named(
    wanted: Set[str], tabs: Tabs, listed: Iterable[Listed], on_list: Iterable[OnList]
) -> List[str]:
    """The ids of the main Approved list's cards whose id, or the id of one
    of their forms, is in wanted, in the list's order. The forms are the ones
    the page already fetched: the card's paths, the disease's own list
    (listed) and the same list as records (on_list). Nothing new is asked."""
    if not wanted:
        return []
    form_ids: Dict[str, Set[str]] = {}
    for entry in listed:
        form_ids.setdefault(entry.id, set()).update(form_id for form_id, _ in entry.forms)
    for entry in on_list:
        form_ids.setdefault(_family_id(entry.medicine), set()).update(
            form.id for form in entry.medicine.forms)
    found = []
    for medicine in tabs.approved:
        ids = {medicine.id} | form_ids.get(medicine.id, set())
        for path in medicine.clue.paths if medicine.clue else ():
            ids.update(form.id for form in path.medicine.forms)
        if ids & wanted:
            found.append(medicine.id)
    return found


def _read_wider_labels() -> list:
    """The one place the wider-labels file is read. Tests replace this."""
    return json.loads(WIDER_LABELS_FILE.read_text(encoding="utf-8"))


def wider_labels_by_hand() -> List[HandWiderLabel]:
    """The hand-written list of wider labels, in the file's order (ticket 2.63).

    Each entry holds exactly five things: the medicine's id, the disease's
    id, the group (the words the label uses, never empty), the date and the
    label, an https link to the official label read by hand. Checked the way
    limits.json is: an entry not written this way raises ValueError, and the
    list is never half read. Two entries for the same medicine and disease
    are refused, even when alike. So is a pair that corrections.json also
    holds: a card with a red warning never carries this line. The app reads
    this list before it serves a page, so such a list stops it.

    This list is written by hand. No code adds to it.
    """
    entries = _read_wider_labels()
    if not isinstance(entries, list):
        raise ValueError("wider_labels.json must hold a list.")
    found: Dict[Tuple[str, str], HandWiderLabel] = {}
    for entry in entries:
        pair = _checked_pair(entry, WIDER_LABEL_KEYS, "A wider label")
        group, label = entry["group"], entry["label"]
        if not isinstance(group, str) or not group.strip():
            raise ValueError(f"A wider label needs the group its label names: {entry!r}")
        if not isinstance(label, str) or not label.startswith("https://"):
            raise ValueError(f"A wider label needs an https link to its label: {entry!r}")
        if pair in found:
            raise ValueError(f"A wider label is written twice: {entry!r}")
        found[pair] = HandWiderLabel(pair[0], pair[1], group, label)
    red = corrections()
    for pair in found:
        if pair in red:
            raise ValueError(
                f"{pair} is in both wider_labels.json and corrections.json. A card with a "
                f"red warning does not carry the wider-label line.")
    return list(found.values())


def wider_label_notes(
    tabs: Tabs, disease_id: str, listed: Iterable[Listed] = (), on_list: Iterable[OnList] = ()
) -> Dict[str, str]:
    """Card id -> WIDER_LABEL_LINE with its group, for the cards of the main
    Approved list that wider_labels.json names for this disease (ticket 2.63).

    A sticky note put on a card after the cards are laid out: tabs is only
    read. Matched like limit_notes. Only the main Approved list is read. If
    two entries name the same card (its own id and a form's id), the first
    in the file's order gives the line.
    """
    listed, on_list = list(listed), list(on_list)
    notes: Dict[str, str] = {}
    for entry in wider_labels_by_hand():
        if entry.disease_id != disease_id:
            continue
        line = WIDER_LABEL_LINE.format(group=entry.group)
        for medicine_id in _main_cards_named({entry.medicine_id}, tabs, listed, on_list):
            notes.setdefault(medicine_id, line)
    return notes


def _read_withdrawals() -> list:
    """The one place the withdrawals file is read. Tests replace this."""
    return json.loads(WITHDRAWALS_FILE.read_text(encoding="utf-8"))


def withdrawals_by_hand() -> List[HandWithdrawal]:
    """The hand-written list of withdrawals, in the file's order (ticket 2.51).

    Each entry holds exactly four things: the medicine's id, the disease's
    id, the date and the source, an https link to the maker's or a
    regulator's own statement. Ticket 3.19: it may hold a fifth, "region",
    and then only as exactly "US" or "EU" (a key of REGION_LINES). Checked the way limits.json is: an entry not
    written this way raises ValueError, and the list is never half read.
    Two entries for the same medicine and disease are refused, even when
    alike. This list is written by hand. No code adds to it.
    """
    entries = _read_withdrawals()
    if not isinstance(entries, list):
        raise ValueError("withdrawals.json must hold a list.")
    found: Dict[Tuple[str, str], HandWithdrawal] = {}
    for entry in entries:
        keys, region = WITHDRAWAL_KEYS, None
        if isinstance(entry, dict) and WITHDRAWAL_EXTRA_KEY in entry:
            region = entry[WITHDRAWAL_EXTRA_KEY]
            if not isinstance(region, str) or region not in REGION_LINES:
                raise ValueError(
                    f"A withdrawal's region must be exactly one of {sorted(REGION_LINES)}: "
                    f"{entry!r}")
            keys = WITHDRAWAL_KEYS | {WITHDRAWAL_EXTRA_KEY}
        pair = _checked_pair(entry, keys, "A withdrawal")
        source = entry["source"]
        if not isinstance(source, str) or not source.startswith("https://"):
            raise ValueError(f"A withdrawal needs an https link to its source: {entry!r}")
        if pair in found:
            raise ValueError(f"A withdrawal is written twice: {entry!r}")
        found[pair] = HandWithdrawal(pair[0], pair[1], source, region)
    return list(found.values())


def hand_withdrawal_notes(
    tabs: Tabs, disease_id: str, listed: Iterable[Listed] = (), on_list: Iterable[OnList] = (),
    neighbours: Iterable[Neighbour] = (),
) -> Dict[str, str]:
    """Card id -> HAND_WITHDRAWAL_LINE, for the cards of the main Approved
    list that withdrawals.json names for this disease (ticket 2.51). For an
    entry with a region, its sentence of REGION_LINES instead (ticket 3.19).

    Ticket 2.65 (W4): an entry with a region names its medicine on every
    page, whatever its disease_id, and on every card of the Approved tab:
    the main list, the narrower box and the wider-group box. An entry
    without a region is as before: its own disease's main list only.

    A sticky note put on a card after the cards are laid out: tabs is only
    read. Matched like limit_notes. An entry for a medicine that is not on
    the page names nothing. A card that also carries WITHDRAWAL_LINE keeps
    only that one: the api lets withdrawal_notes win. If two entries name the
    same card (its own id and a form's id), the first in the file's order
    gives the line.
    """
    listed, on_list, neighbours = list(listed), list(on_list), list(neighbours)
    every_card = tabs.approved + tabs.narrower + tabs.wider_group
    notes: Dict[str, str] = {}
    for entry in withdrawals_by_hand():
        if entry.region:
            named = _cards_named({entry.medicine_id}, every_card, listed, on_list, neighbours)
            line = REGION_LINES[entry.region]
        elif entry.disease_id == disease_id:
            named = _main_cards_named({entry.medicine_id}, tabs, listed, on_list)
            line = HAND_WITHDRAWAL_LINE
        else:
            continue
        for medicine_id in named:
            notes.setdefault(medicine_id, line)
    return notes


def _cards_named(
    wanted: Set[str], cards: Iterable[ApprovedMedicine], listed: Iterable[Listed],
    on_list: Iterable[OnList], neighbours: Iterable[Neighbour],
) -> List[str]:
    """Ticket 2.65. Like _main_cards_named, for any cards of the Approved tab:
    the ids of the cards whose id, or the id of one of their forms, is in
    wanted, in the order given. The forms are the ones the page already
    fetched: the card's paths, the disease's own list and its parents' and
    children's lists. Nothing new is asked."""
    if not wanted:
        return []
    form_ids: Dict[str, Set[str]] = {}
    for entry in list(listed) + [e for n in neighbours for e in n.approved + n.withdrawn]:
        form_ids.setdefault(entry.id, set()).update(form_id for form_id, _ in entry.forms)
    for entry in on_list:
        form_ids.setdefault(_family_id(entry.medicine), set()).update(
            form.id for form in entry.medicine.forms)
    found = []
    for medicine in cards:
        ids = {medicine.id} | form_ids.get(medicine.id, set())
        for path in medicine.clue.paths if medicine.clue else ():
            ids.update(form.id for form in path.medicine.forms)
        if ids & wanted and medicine.id not in found:
            found.append(medicine.id)
    return found


def _read_discontinued() -> list:
    """The one place the discontinued file is read. Tests replace this."""
    return json.loads(DISCONTINUED_FILE.read_text(encoding="utf-8"))


def _check_no_clash(entries: List[HandDiscontinued]) -> None:
    """Ticket 2.65, rule 3. A medicine on discontinued.json may not be on
    withdrawals.json too, for any disease, with or without a region: the
    two lines say opposite things. ValueError if it is."""
    withdrawn = {entry.medicine_id for entry in withdrawals_by_hand()}
    clash = sorted({entry.medicine_id for entry in entries} & withdrawn)
    if clash:
        raise ValueError(
            "A medicine is on both discontinued.json and withdrawals.json: "
            + ", ".join(clash))


def discontinued_by_hand() -> List[HandDiscontinued]:
    """The hand-written discontinued list, in the file's order (ticket 2.65).

    Each entry holds exactly three things: the medicine's id, the date (like
    "2026-11-26") and the source, an https link to the page a person read.
    No disease: it is about the medicine. An entry not written this way
    raises ValueError, and the list is never half read. The same medicine
    twice is refused, and so is a medicine that withdrawals.json also holds.
    The app reads this list before it serves a page, so such a list stops it.
    This list is written by hand. No code adds to it.
    """
    entries = _read_discontinued()
    if not isinstance(entries, list):
        raise ValueError("discontinued.json must hold a list.")
    found: Dict[str, HandDiscontinued] = {}
    for entry in entries:
        if not isinstance(entry, dict) or set(entry) != DISCONTINUED_KEYS:
            raise ValueError(
                f"A discontinued medicine must hold exactly {sorted(DISCONTINUED_KEYS)}: {entry!r}")
        medicine_id, date, source = entry["medicine_id"], entry["date"], entry["source"]
        if not all(isinstance(value, str) and value for value in (medicine_id, date)):
            raise ValueError(f"A discontinued medicine needs a medicine id and a date: {entry!r}")
        datetime.date.fromisoformat(date)  # ValueError if it is not a real date
        if not isinstance(source, str) or not source.startswith("https://"):
            raise ValueError(f"A discontinued medicine needs an https link to its source: {entry!r}")
        if medicine_id in found:
            raise ValueError(f"A discontinued medicine is written twice: {entry!r}")
        found[medicine_id] = HandDiscontinued(medicine_id, source)
    result = list(found.values())
    _check_no_clash(result)
    return result


def discontinued_notes(
    tabs: Tabs, listed: Iterable[Listed] = (), on_list: Iterable[OnList] = (),
    neighbours: Iterable[Neighbour] = (),
) -> Dict[str, str]:
    """Card id -> DISCONTINUED_LINE, for every card of the Approved tab (main
    list, narrower box, wider-group box) whose id, or a form's id, is on
    discontinued.json (ticket 2.65, W5). On every page. The api puts these
    last, so the line takes the place of any other withdrawal line. A sticky
    note: tabs is only read. In trials and New clues are never read."""
    wanted = {entry.medicine_id for entry in discontinued_by_hand()}
    cards = tabs.approved + tabs.narrower + tabs.wider_group
    return {medicine_id: DISCONTINUED_LINE
            for medicine_id in _cards_named(wanted, cards, listed, on_list, neighbours)}


def _read_card_notes() -> list:
    """The one place the card notes file is read. Tests replace this."""
    return json.loads(CARD_NOTES_FILE.read_text(encoding="utf-8"))


def card_notes_by_hand() -> List[HandCardNote]:
    """The hand-written card notes, in the file's order (ticket LBL1).

    Each entry holds exactly five things: the medicine's id, the disease's id
    (or "*" for every page), the date, the source (an https link to the label
    a person read) and the note, one non-empty sentence. An entry not written
    this way raises ValueError, and the list is never half read. The same
    medicine and disease twice is refused. The app reads this list before it
    serves a page, so such a list stops it. Written by hand; no code adds to it.
    """
    entries = _read_card_notes()
    if not isinstance(entries, list):
        raise ValueError("card_notes.json must hold a list.")
    found: Dict[Tuple[str, str], HandCardNote] = {}
    for entry in entries:
        if not isinstance(entry, dict) or set(entry) != CARD_NOTE_KEYS:
            raise ValueError(f"A card note must hold exactly {sorted(CARD_NOTE_KEYS)}: {entry!r}")
        medicine_id, disease_id = entry["medicine_id"], entry["disease_id"]
        date, source, note = entry["date"], entry["source"], entry["note"]
        if not all(isinstance(value, str) and value for value in (medicine_id, disease_id, date)):
            raise ValueError(f"A card note needs a medicine id, a disease id and a date: {entry!r}")
        datetime.date.fromisoformat(date)  # ValueError if it is not a real date
        if not isinstance(source, str) or not source.startswith("https://"):
            raise ValueError(f"A card note needs an https link to its label: {entry!r}")
        if not isinstance(note, str) or not note.strip() or note != note.strip():
            raise ValueError(f"A card note needs its sentence, with no space at either end: {entry!r}")
        if (medicine_id, disease_id) in found:
            raise ValueError(f"A card note is written twice: {entry!r}")
        found[(medicine_id, disease_id)] = HandCardNote(medicine_id, disease_id, note, source)
    return list(found.values())


def card_notes(
    tabs: Tabs, disease_id: str, listed: Iterable[Listed] = (), on_list: Iterable[OnList] = (),
    neighbours: Iterable[Neighbour] = (),
) -> Dict[str, str]:
    """Card id -> the hand note, for the cards of the Approved tab (ticket LBL1).

    A sticky note put on a card after the cards are laid out: tabs is only
    read. An entry for "*" names the medicine's card on every page, in the
    main list and in both folded boxes. An entry for a disease names the
    card where its approval comes from that disease's list: on that
    disease's own page, the main list; on a page of one of its children or
    parents, the folded box the card sits in because of that neighbour.
    So a note about "bipolar disorder" reaches the bipolar disorder page and
    the pages of the diseases listed under it. If two entries name one card,
    the first in the file's order gives the note. No card moves or is counted.

    A note is about one label, the entry's source. It goes only on a card
    whose Source record is that label: a card that opens another label is
    not about it, and says nothing. Hand it the cards as the page shows
    them (after source_overrides), so the link compared is the one shown.
    """
    listed, on_list, neighbours = list(listed), list(on_list), list(neighbours)
    shown = {card.id: card for card in tabs.approved + tabs.narrower + tabs.wider_group}
    notes: Dict[str, str] = {}
    for entry in card_notes_by_hand():
        if entry.disease_id == CARD_NOTE_EVERYWHERE:
            cards = tabs.approved + tabs.narrower + tabs.wider_group
            ids = _cards_named({entry.medicine_id}, cards, listed, on_list, neighbours)
        elif entry.disease_id == disease_id:
            ids = _main_cards_named({entry.medicine_id}, tabs, listed, on_list)
        else:
            ids = []
            for neighbour in neighbours:
                if neighbour.disease.id != entry.disease_id:
                    continue
                through = {
                    one.id for one in neighbour.approved
                    if entry.medicine_id == one.id or entry.medicine_id in {f for f, _ in one.forms}}
                ids += [card.id for card in tabs.narrower + tabs.wider_group if card.id in through]
        for medicine_id in ids:
            if shown[medicine_id].source_record == entry.source:
                notes.setdefault(medicine_id, entry.note)
    return notes


def narrower_hand_on() -> bool:
    """True while NARROWER_HAND_LIST_ENABLED is on, False otherwise (ticket NARROW1). Off by default."""
    return os.environ.get(NARROWER_HAND_SETTING, "").strip().lower() in ("1", "true", "on", "yes")


def _read_narrower_hand() -> list:
    """The one place the narrower list is read. Tests replace this."""
    return json.loads(NARROWER_HAND_FILE.read_text(encoding="utf-8"))


def narrower_by_hand() -> List[HandNarrower]:
    """The hand-written narrower list, in the file's order (ticket NARROW1).

    Each entry holds exactly six things: the medicine's id, the disease's id,
    the subtype (the label's own words), the source (the DailyMed label a
    person read), the date it was read and a quote of the label of at most
    NARROWER_QUOTE_MOST_WORDS words. Ticket CORR6: it may also hold signed_by
    and signed_on (who signed the box words, and the day), both or neither. An entry not written this way raises
    ValueError, and the list is never half read. The same medicine and
    disease twice is refused. Written by hand; no code adds to it.
    """
    entries = _read_narrower_hand()
    if not isinstance(entries, list):
        raise ValueError("narrower_hand.json must hold a list.")
    found: Dict[Tuple[str, str], HandNarrower] = {}
    for entry in entries:
        keys = set(entry) if isinstance(entry, dict) else set()
        if keys not in (NARROWER_HAND_KEYS, NARROWER_HAND_KEYS | NARROWER_SIGNED_KEYS):
            raise ValueError(f"A narrower entry must hold exactly {sorted(NARROWER_HAND_KEYS)}, "
                             f"and may add both of {sorted(NARROWER_SIGNED_KEYS)}: {entry!r}")
        if not all(isinstance(entry[key], str) and entry[key] and entry[key] == entry[key].strip()
                   for key in keys):
            raise ValueError(f"A narrower entry needs every field, with no space at either end: {entry!r}")
        datetime.date.fromisoformat(entry["date"])  # ValueError if it is not a real date
        if "signed_on" in entry:
            datetime.date.fromisoformat(entry["signed_on"])
        if not entry["source"].startswith(NARROWER_HAND_SOURCE):
            raise ValueError(f"A narrower entry needs the DailyMed label as its source: {entry!r}")
        if len(entry["quote"].split()) > NARROWER_QUOTE_MOST_WORDS:
            raise ValueError(f"A narrower entry quotes at most {NARROWER_QUOTE_MOST_WORDS} words: {entry!r}")
        pair = (entry["medicine_id"], entry["disease_id"])
        if pair in found:
            raise ValueError(f"A narrower entry is written twice: {entry!r}")
        found[pair] = HandNarrower(entry["medicine_id"], entry["disease_id"], entry["subtype"], entry["source"])
    return list(found.values())


def move_to_narrower(tabs: Tabs, disease_id: str) -> Tabs:
    """Ticket NARROW1. With NARROWER_HAND_LIST_ENABLED on, each main Approved
    card that narrower_hand.json lists for this disease leaves the main list
    and goes in the folded box "Approved for a narrower disease", the same
    card with narrower_hand_label(subtype) as its label. The box stays A to Z.
    The card no longer counts as approved for this disease. Off (the default),
    the file is not read and tabs comes back as it was, the same object."""
    if not narrower_hand_on():
        return tabs
    wanted = {entry.medicine_id: entry for entry in narrower_by_hand() if entry.disease_id == disease_id}
    moving = [card for card in tabs.approved if card.id in wanted]
    if not moving:
        return tabs
    moved_ids = {card.id for card in moving}
    narrower = tabs.narrower + [replace(card, label=narrower_hand_label(wanted[card.id].subtype))
                                for card in moving]
    narrower.sort(key=_a_to_z)
    return replace(tabs,
                   approved=[card for card in tabs.approved if card.id not in moved_ids],
                   narrower=narrower,
                   returned=[card_id for card_id in tabs.returned if card_id not in moved_ids])


def _read_corrections() -> list:
    """The one place the corrections file is read. Tests replace this."""
    return json.loads(CORRECTIONS_FILE.read_text(encoding="utf-8"))


def _checked_pair(entry: object, keys: Set[str], kind: str) -> Tuple[str, str]:
    """One hand-written entry -> (medicine id, disease id), or ValueError.

    The entry must hold exactly the things in keys, with a medicine id, a
    disease id and a real date (like "2026-11-16"). Nothing that is not
    in keys: no doctor's name, no reason. A permanent correction number
    ("id", like C-001) may be there as well. It is checked and then set
    aside, so the rest of the entry is read as before.
    """
    if isinstance(entry, dict):
        entry = correction_ids.without_id(entry)
    if not isinstance(entry, dict) or set(entry) != keys:
        raise ValueError(f"{kind} must hold exactly {sorted(keys)}: {entry!r}")
    medicine_id, disease_id, date = entry["medicine_id"], entry["disease_id"], entry["date"]
    if not all(isinstance(value, str) and value for value in (medicine_id, disease_id, date)):
        raise ValueError(f"{kind} needs a medicine id, a disease id and a date: {entry!r}")
    datetime.date.fromisoformat(date)  # ValueError if it is not a real date
    return medicine_id, disease_id


def _correction_keys(entry: object) -> Set[str]:
    """The keys one correction must hold. "label" may be there as well."""
    if isinstance(entry, dict) and CORRECTION_LABEL in entry:
        label = entry[CORRECTION_LABEL]
        if not isinstance(label, str) or (label and not label.startswith("https://")):
            raise ValueError(
                f"A correction's label must be an https link or empty: {entry!r}")
        return CORRECTION_KEYS | {CORRECTION_LABEL}
    return CORRECTION_KEYS


def _corrections_with_notes() -> Dict[Tuple[str, str], str]:
    """The corrections list as (medicine id, disease id) -> the entry's note.

    Each entry holds the medicine's id, the disease's id, the date (like
    "2026-11-16") and a note that is exactly one of CORRECTION_NOTES. It may
    also hold "label" (an https link, or empty). No doctor is ever named, so
    an entry holding anything else is refused. An entry that is not written
    this way raises ValueError: a warning is never dropped quietly. One card
    cannot carry both notes.
    """
    entries = _read_corrections()
    if not isinstance(entries, list):
        raise ValueError("corrections.json must hold a list.")
    notes: Dict[Tuple[str, str], str] = {}
    moved: Dict[Tuple[str, str], str] = {}
    for entry in entries:
        pair = _checked_pair(entry, _correction_keys(entry), "A correction")
        note = entry["note"]
        if not isinstance(note, str) or note not in CORRECTION_NOTES:
            raise ValueError(
                f"A correction's note must be exactly one of {CORRECTION_NOTES!r}: {entry!r}")
        if notes.setdefault(pair, note) != note:
            raise ValueError(f"A correction is listed with two different notes: {entry!r}")
        successor = hand_list_moves.successor_for_hand_lists(pair[1])  # ticket OT2 (MAIN 9)
        if successor is not None:
            moved.setdefault((pair[0], successor), note)
    for pair, note in moved.items():  # the successor's own entry wins
        notes.setdefault(pair, note)
    return notes


def corrections() -> Set[Tuple[str, str]]:
    """The corrections list as (medicine id, disease id) pairs, whichever
    of the notes an entry carries. Checked as _corrections_with_notes
    says."""
    return set(_corrections_with_notes())


def _folded_id(medicine_id: str) -> str:
    """Ticket FOLD1. The id of the card a hand-list entry's medicine is on: a
    salt the hand list folds is on its medicine's card (fetch._hand_top);
    every other id is its own card's."""
    return fetch._hand_top(medicine_id) or medicine_id


def _with_folded(ids: Iterable[str]) -> Set[str]:
    """The ids, and the folded card's id for each (ticket FOLD1)."""
    ids = set(ids)
    return ids | {_folded_id(medicine_id) for medicine_id in ids}


def _own_first(entries: Dict[Tuple[str, str], str]) -> Dict[Tuple[str, str], str]:
    """Ticket FOLD1. A (medicine id, disease) table, with each salt's entry also
    under its folded medicine's id, unless the medicine has its own entry for
    that disease: its own entry wins (as the parent's own label in ticket 3.24).
    Two salts of one medicine: the first in the table's order."""
    found = dict(entries)
    for (medicine_id, disease_id), value in entries.items():
        found.setdefault((_folded_id(medicine_id), disease_id), value)
    return found


def looks_wrong(disease_id: str) -> Set[str]:
    """The ids of the medicines on the corrections list for this disease.

    Their Approved cards show a red warning. The same medicine under
    another disease is not in the answer. Ticket FOLD1: a listed salt's
    folded medicine is in the answer too.
    """
    return _with_folded(medicine_id for medicine_id, listed_for in corrections() if listed_for == disease_id)


# Ticket CORRTRIAL1. A hand correction that removes a false approval is not
# a reason to hide a real trial. Each id was classed from the correction's
# own reason, the official label, and the trial title. An id not listed here
# is unclear: it keeps hiding. C-119 (hydrochlorothiazide / preeclampsia) is
# left unclear on purpose: the trial title does not name preeclampsia.
KIND_APPROVAL = "approval"
KIND_TRIAL = "trial"
KIND_UNCLEAR = "unclear"

APPROVAL_TYPE_IDS = frozenset({
    "C-001",  # atomoxetine / Alzheimer: Strattera is ADHD; NCT00191009 is Alzheimer
    "C-002",  # guanfacine / Alzheimer: Intuniv is ADHD; NCT03116126 is Alzheimer
    "C-096",  # sodium chloride / heart failure: label is hydration, not an HF approval
    "C-098",  # mirtazapine / insomnia: label is depression
    "C-139",  # conivaptan / heart failure: label says not approved for HF
})
TRIAL_TYPE_IDS = frozenset({
    "C-088",  # resmetirom / cirrhosis: NCT03900429 is NASH with fibrosis, not cirrhosis
    "C-090",  # semaglutide / cirrhosis: NCT06005012 is NAFLD fibrosis, not cirrhosis
})


def correction_trial_kind(medicine_id: str, disease_id: str) -> str:
    """'approval', 'trial', or 'unclear' for one corrections.json pair.

    Lookup is by the permanent id (C-001). A pair with no id, or an id not
    in APPROVAL_TYPE_IDS or TRIAL_TYPE_IDS, is unclear. Nothing is guessed.
    """
    cid = correction_ids.identities().get(f"corrections|{medicine_id}|{disease_id}")
    if cid in APPROVAL_TYPE_IDS:
        return KIND_APPROVAL
    if cid in TRIAL_TYPE_IDS:
        return KIND_TRIAL
    return KIND_UNCLEAR


def still_hide_from_trial_boxes(disease_id: str, studies: Dict[str, Set[str]]) -> Set[str]:
    """Medicine ids still kept out of the In-trials boxes (ticket CORRTRIAL1).

    An approval-type correction is shown when studies (engine.studies_for_this_disease)
    names a ClinicalTrials.gov link for this disease. A trial-type or unclear
    correction stays hidden, even when a trial link is present. Ticket FOLD1:
    a listed salt's folded medicine is in the answer too.
    """
    hide = set()
    for medicine_id, listed_for in corrections():
        if listed_for != disease_id:
            continue
        if correction_trial_kind(medicine_id, listed_for) == KIND_APPROVAL:
            links = set(studies.get(medicine_id) or ()) | set(studies.get(_folded_id(medicine_id)) or ())
            if links:
                continue
        hide.add(medicine_id)
    return _with_folded(hide)


def warning_words(disease_id: str) -> Dict[str, str]:
    """Medicine id -> the red words its Approved card shows for this disease.

    Ticket 2.18. A card shows what its own entry carries: WRONG_WARNING
    for the first note, as before, and SECOND_NOTE itself for the second.
    Ticket 2.55: THIRD_NOTE itself for the third. Ticket CORR7: COMBINATION_NOTE itself.
    The ids are the same ones looks_wrong gives (ticket FOLD1: a folded
    medicine shows its salt's words, unless it has an entry of its own).
    """
    return {
        medicine_id: RED_WORDS[note]
        for (medicine_id, listed_for), note in _own_first(_corrections_with_notes()).items()
        if listed_for == disease_id
    }


def wrong_approvals_box(approved: Iterable[ApprovedMedicine],
                        disease_id: str,
                        narrower: Iterable[ApprovedMedicine] = (),
                        wider_group: Iterable[ApprovedMedicine] = ()) -> List[ApprovedMedicine]:
    """The Approved-tab cards that go in the red box (tickets 2.27 and 3.16).

    Kashish's decision of 23 Nov: a medicine with a red warning sits in its
    own folded box on the Approved tab, not on the main list. approved is
    the MAIN Approved list (sort_into_tabs' approved). A card is in the box
    when it carries a red warning for this disease (warning_words), any
    of them.

    Ticket 3.16, Kashish's decision of 25 Nov (Q7): a red warning must not
    be hidden in a closed box. narrower and wider_group are the narrower
    box and the wider-group box; their red cards go in the red box too,
    whichever box they were in. (The no-regulator box is worked out from
    the main list and already gives way to this one: ticket 2.42.)

    The cards come back A to Z, all lists together; each list keeps its
    own order inside that. Nothing is taken off any list by this: the
    answer only says which cards sit in the red box. No card is changed,
    so each keeps its grey lines.
    """
    words = warning_words(disease_id)
    lists = [[medicine for medicine in cards if medicine.id in words]
             for cards in (approved, narrower, wider_group)]
    return list(heapq.merge(*lists, key=_a_to_z))


def no_regulator_box(approved: Iterable[ApprovedMedicine],
                     disease_id: str) -> List[ApprovedMedicine]:
    """The Approved-tab cards that go in the box above the red box (ticket 2.42).

    Kashish's decisions of 24 Nov: a card on the main Approved list whose
    grey line is NO_REGULATOR_LINE or JAPAN_LINE sits in its own folded
    box, not on the main list. approved is the MAIN Approved list
    (sort_into_tabs' approved). The red box wins: a card that
    wrong_approvals_box puts in the red box is never in this one. A card
    added by hand carries ADDED_LINE, so it is never in it either. The
    cards come back in the order they were handed in: the list's own, A
    to Z. Nothing is taken off the list and no card is changed. A card in
    the narrower box or the wider-group box is not handed in, so it stays
    where it is.
    """
    approved = list(approved)
    red = {medicine.id for medicine in wrong_approvals_box(approved, disease_id)}
    return [medicine for medicine in approved
            if medicine.id not in red and medicine.proof_note in (NO_REGULATOR_LINE, JAPAN_LINE)]


def _read_confirmed() -> list:
    """The one place the confirmed file is read. Tests replace this."""
    return json.loads(CONFIRMED_FILE.read_text(encoding="utf-8"))


def confirmed_by_label() -> Dict[Tuple[str, str], str]:
    """The hand-written list of confirmed approvals (ticket 2.42), as
    (medicine id, disease id) -> the link to the official label.

    Each entry holds exactly four things: the medicine's id, the disease's
    id, the date and the label, an https link to the label that names the
    disease as an indication. Checked like approvals.json: an entry that is
    not written this way raises ValueError, and the list is never half
    read. The same pair written twice with two labels is refused too.

    This list is written by hand. No code adds to it.
    """
    entries = _read_confirmed()
    if not isinstance(entries, list):
        raise ValueError("confirmed.json must hold a list.")
    found: Dict[Tuple[str, str], str] = {}
    moved: Dict[Tuple[str, str], str] = {}
    for entry in entries:
        pair = _checked_pair(entry, CONFIRMED_KEYS, "A confirmed approval")
        label = entry["label"]
        if not isinstance(label, str) or not label.startswith("https://"):
            raise ValueError(f"A confirmed approval needs an https link to its label: {entry!r}")
        if found.setdefault(pair, label) != label:
            raise ValueError(f"A confirmed approval is written twice in two ways: {entry!r}")
        successor = hand_list_moves.successor_for_hand_lists(pair[1])  # ticket OT2 (MAIN 9)
        if successor is not None:
            moved.setdefault((pair[0], successor), label)
    for pair, label in moved.items():  # the successor's own entry wins
        found.setdefault(pair, label)
    return found


def confirmed_through_moves(disease_id: str) -> Set[str]:
    """Ticket OT2 (MAIN 9, 7 Dec; DA's check 6.1). The medicine ids (and their folded cards' ids)
    of the confirmed.json entries keyed by a retired id whose successor is disease_id. sort_into_tabs
    puts these on the successor's main Approved list (confirmed_moved). confirmed_by_label already
    gave them the successor's label, but confirm_by_label only marks a card already on the main
    list, and in 26.12 the database files such an approval under a wider or narrower entry."""
    entries = _read_confirmed()
    return _with_folded(entry["medicine_id"] for entry in entries
                        if isinstance(entry, dict) and entry.get("disease_id") != disease_id
                        and hand_list_moves.successor_for_hand_lists(entry.get("disease_id", "")) == disease_id)


def confirm_by_label(approved: Iterable[ApprovedMedicine],
                     disease_id: str) -> List[ApprovedMedicine]:
    """The main Approved list, with the confirmed cards marked (ticket 2.42).

    approved is the MAIN Approved list (sort_into_tabs' approved). A card
    on the confirmed list for this disease comes back with its label: it
    then has no grey line, shows the label as its source, and so never
    goes in no_regulator_box. Every other card comes back as it was, in
    the same order. A card added by hand is never changed: its own label
    is already its source. Nothing is added or taken off the list.
    """
    labels = _own_first(confirmed_by_label())  # ticket FOLD1: a salt's label is its medicine's
    return [
        replace(medicine, confirmed_from_label=labels[(medicine.id, disease_id)])
        if (medicine.id, disease_id) in labels and not medicine.added_from_label
        else medicine
        for medicine in approved
    ]


def _read_diagnostic() -> list:
    """The one place the diagnostic file is read. Tests replace this."""
    return json.loads(DIAGNOSTIC_FILE.read_text(encoding="utf-8"))


def diagnostic_by_hand() -> Dict[Tuple[str, str], str]:
    """The hand-written list of scan medicines (ticket 3.10), as
    (medicine id, disease id or EVERY_PAGE) -> the link to the regulator's
    page that says it is a diagnostic or imaging agent.

    Each entry holds exactly four things: the medicine's id, the disease's
    id (or "*"), the date and the label, an https link. Checked like
    confirmed.json: an entry not written this way raises ValueError, and the
    list is never half read. The same pair written twice is refused.
    This list is written by hand. No code adds to it.
    """
    entries = _read_diagnostic()
    if not isinstance(entries, list):
        raise ValueError("diagnostic.json must hold a list.")
    found: Dict[Tuple[str, str], str] = {}
    for entry in entries:
        pair = _checked_pair(entry, DIAGNOSTIC_KEYS, "A diagnostic entry")
        label = entry["label"]
        if not isinstance(label, str) or not label.startswith("https://"):
            raise ValueError(f"A diagnostic entry needs an https link to its label: {entry!r}")
        if pair in found:
            raise ValueError(f"A diagnostic entry is written twice: {entry!r}")
        found[pair] = label
    return found


def diagnostic_ids(disease_id: str) -> Set[str]:
    """The ids of the medicines whose Approved cards carry DIAGNOSTIC_TAG on
    this disease's page: the entries for every page, and this disease's own.

    The tag is a label on the card only. It never moves a card, hides one,
    or changes the tab's count (ticket 3.10).
    """
    return {medicine_id for medicine_id, listed_for in diagnostic_by_hand()
            if listed_for in (EVERY_PAGE, disease_id)}
def _read_source_overrides() -> list:
    """The one place the source overrides file is read. Tests replace this."""
    return json.loads(SOURCE_OVERRIDES_FILE.read_text(encoding="utf-8"))


def source_overrides() -> Dict[Tuple[str, str], str]:
    """The hand-written list of each medicine's own current label (ticket
    3.17, Q8), as (medicine id, disease id or EVERY_PAGE) -> the label link.

    Each entry holds exactly six things: the medicine's id, the disease's id
    (or EVERY_PAGE), the url, the date, the note and the evidence_file. The
    url is an https link. The note and evidence_file are words, never empty.
    Checked like confirmed.json: an entry that is not written this way
    raises ValueError, and the list is never half read. The same pair
    written twice with two links is refused too.

    This list is written by hand. No code adds to it.
    """
    entries = _read_source_overrides()
    if not isinstance(entries, list):
        raise ValueError("source_overrides.json must hold a list.")
    found: Dict[Tuple[str, str], str] = {}
    for entry in entries:
        pair = _checked_pair(entry, SOURCE_OVERRIDE_KEYS, "A source override")
        url = entry["url"]
        if not isinstance(url, str) or not url.startswith("https://"):
            raise ValueError(f"A source override needs an https link to the label: {entry!r}")
        for key in ("note", "evidence_file"):
            if not isinstance(entry[key], str) or not entry[key]:
                raise ValueError(f"A source override needs a {key}: {entry!r}")
        if found.setdefault(pair, url) != url:
            raise ValueError(f"A source override is written twice in two ways: {entry!r}")
    return found


def override_sources(approved: Iterable[ApprovedMedicine],
                     disease_id: str) -> List[ApprovedMedicine]:
    """Approved cards, with the ones source_overrides.json names for this
    page given their own label as Source record (ticket 3.17).

    For the main Approved list and both folded boxes. A card's own entry
    for this disease wins over an EVERY_PAGE entry. Only source_override
    changes: no line, no box, no count. Every other card comes back as it
    was, in the same order. Nothing is added or taken off.
    """
    links = _own_first(source_overrides())  # ticket FOLD1: a salt's label is its medicine's
    out: List[ApprovedMedicine] = []
    for medicine in approved:
        link = links.get((medicine.id, disease_id)) or links.get((medicine.id, EVERY_PAGE))
        out.append(replace(medicine, source_override=link) if link else medicine)
    return out


def _read_source_unlinks() -> list:
    """The one place the source unlinks file is read. Tests replace this."""
    return json.loads(SOURCE_UNLINKS_FILE.read_text(encoding="utf-8"))


def source_unlinks() -> Dict[Tuple[str, str], Set[str]]:
    """The hand-written list of links to take off a card (ticket CORR5), as
    (medicine id, disease id) -> the links to drop.

    Each entry holds exactly five things: the medicine's id, the disease's id,
    the url (an https link), the date and the reason (words, never empty).
    An entry not written this way raises ValueError, and the list is never
    half read. The same pair and link twice is refused. Written by hand; no
    code adds to it.
    """
    entries = _read_source_unlinks()
    if not isinstance(entries, list):
        raise ValueError("source_unlinks.json must hold a list.")
    found: Dict[Tuple[str, str], Set[str]] = {}
    for entry in entries:
        pair = _checked_pair(entry, SOURCE_UNLINK_KEYS, "A source unlink")
        url = entry["url"]
        if not isinstance(url, str) or not url.startswith("https://"):
            raise ValueError(f"A source unlink needs the https link it takes off: {entry!r}")
        if not isinstance(entry["reason"], str) or not entry["reason"].strip():
            raise ValueError(f"A source unlink needs a reason: {entry!r}")
        links = found.setdefault(pair, set())
        if url in links:
            raise ValueError(f"A source unlink is written twice: {entry!r}")
        links.add(url)
    return found


def _unlinked(medicine: ApprovedMedicine, drop: Set[str]) -> ApprovedMedicine:
    """The same card without the links in drop, in its three lists of links."""
    return replace(
        medicine,
        listed_sources=tuple(link for link in medicine.listed_sources if link not in drop),
        approval_sources=tuple(link for link in medicine.approval_sources if link not in drop),
        regulator_sources=tuple(link for link in medicine.regulator_sources if link not in drop),
    )


def unlink_sources(tabs: Tabs, disease_id: str) -> Tabs:
    """Ticket CORR5. Each Approved card (main list and both folded boxes) that
    source_unlinks.json names for this page loses those links from its lists of
    links, so its Source record opens its next link. Nothing else changes: no
    card moves, no line is added, regulator_record is as it was. With no entry
    for this page, tabs comes back as it was, the same object."""
    wanted = {medicine_id: links for (medicine_id, listed_for), links in source_unlinks().items()
              if listed_for == disease_id}
    if not wanted:
        return tabs

    def drop(cards: List[ApprovedMedicine]) -> List[ApprovedMedicine]:
        return [_unlinked(card, wanted[card.id]) if card.id in wanted else card for card in cards]

    return replace(tabs, approved=drop(tabs.approved), narrower=drop(tabs.narrower),
                   wider_group=drop(tabs.wider_group))


def pmda_line(year: str) -> str:
    """The grey line of a Japan card with PMDA's English summary (ticket
    2.68): PMDA_LINE with the year of the summary's approval date."""
    return PMDA_LINE.format(year=year)


def _read_pmda_summaries() -> list:
    """The one place the PMDA summaries file is read. Tests replace this."""
    return json.loads(PMDA_SUMMARIES_FILE.read_text(encoding="utf-8"))


def _on_pmda(link: object) -> bool:
    """True for an https link on pmda.go.jp, other than Japan's general list."""
    if not isinstance(link, str) or link == JAPAN_LIST:
        return False
    address = urllib.parse.urlsplit(link)
    host = address.hostname or ""
    return address.scheme == "https" and (host == "pmda.go.jp" or host.endswith(".pmda.go.jp"))


def _pmda_entries() -> Dict[Tuple[str, str], Tuple[str, str, str]]:
    """The PMDA summaries file, checked: (medicine id, disease id) ->
    (link, year of summary_date, approval type). A missing approval_type
    reads as "new use" (ticket 2.69). Anything not written properly raises
    ValueError, and the list is never half read."""
    entries = _read_pmda_summaries()
    if not isinstance(entries, list):
        raise ValueError("pmda_summaries.json must hold a list.")
    found: Dict[Tuple[str, str], Tuple[str, str, str]] = {}
    for entry in entries:
        keys = set(PMDA_SUMMARY_KEYS)
        if isinstance(entry, dict) and PMDA_EXTRA_KEY in entry:
            said = entry[PMDA_EXTRA_KEY]
            if not isinstance(said, str) or not said.strip():
                raise ValueError(f"A PMDA summary's date_source must be words: {entry!r}")
            keys.add(PMDA_EXTRA_KEY)
        kind = "new use"
        if isinstance(entry, dict) and PMDA_TYPE_KEY in entry:
            kind = entry[PMDA_TYPE_KEY]
            if not isinstance(kind, str) or kind not in PMDA_TYPES:
                raise ValueError(f"A PMDA summary's approval_type must be one of "
                                 f"{list(PMDA_TYPES)}: {entry!r}")
            keys.add(PMDA_TYPE_KEY)
        pair = _checked_pair(entry, keys, "A PMDA summary")
        when = entry["summary_date"]
        if not isinstance(when, str) or len(when) != 10:
            raise ValueError(f"A PMDA summary needs its approval date, YYYY-MM-DD: {entry!r}")
        try:
            datetime.date.fromisoformat(when)
        except ValueError:
            raise ValueError(
                f"A PMDA summary needs its approval date, YYYY-MM-DD: {entry!r}") from None
        if not _on_pmda(entry["link"]):
            raise ValueError(f"A PMDA summary needs an https link on pmda.go.jp: {entry!r}")
        if pair in found:
            raise ValueError(f"A PMDA summary is written twice: {entry!r}")
        found[pair] = (entry["link"], when[:4], kind)
    return found


def pmda_summaries() -> Dict[Tuple[str, str], Tuple[str, str]]:
    """The hand-found list of PMDA English summaries (ticket 2.68), as
    (medicine id, disease id) -> (the link, the year of summary_date).

    Each entry holds the medicine's id, the disease's id, the date, the
    summary_date (the approval date the summary gives, written YYYY-MM-DD)
    and the link, an https link on pmda.go.jp that is not Japan's general
    list. It may also hold date_source, in words, and (ticket 2.69)
    approval_type, "original" or "new use". An entry with no approval date,
    or not written this way, raises ValueError, and the list is never half
    read. The same pair written twice is refused too.

    This list is written by hand. No code adds to it.
    """
    return {pair: (link, year) for pair, (link, year, _kind) in _pmda_entries().items()}


def pmda_original_approvals() -> Dict[Tuple[str, str], Tuple[str, int]]:
    """Ticket 2.69. The entries of pmda_summaries.json that are a medicine's
    original approval: (medicine id, disease id) -> (link, year). An entry
    that says "new use", or says nothing, is not here: it never sets a year."""
    return {pair: (link, int(year)) for pair, (link, year, kind) in _pmda_entries().items()
            if kind == "original"}


def folded_first_years(table: Dict[str, dict]) -> Dict[str, dict]:
    """FOLD1. approval_years.json with every salt's entry given to the medicine
    the hand list folds it into (fetch._hand_top), so a folded card keeps the
    year line its salt's card had. A medicine with several entries keeps the
    earliest year; on a tie its own entry stays. An entry not on the hand
    list is as it was."""
    folded: Dict[str, dict] = {}
    for medicine_id, entry in table.items():
        top = fetch._hand_top(medicine_id) or medicine_id
        held = folded.get(top)
        if held is None or entry["year"] < held["year"] \
                or (entry["year"] == held["year"] and medicine_id == top):
            folded[top] = entry
    return folded


def earliest_first_approved(table: Optional[dict],
                            original: Optional[Tuple[str, int]]) -> Optional[dict]:
    """Ticket 2.69. The "first_approved" entry for a card: its approval_years
    entry (table, or None) and its PMDA original approval (link, year), or None.

    Japan wins only when its year is strictly earlier than the table's, or
    when there is no table entry: {"year", "region": "Japan", "source": the
    PMDA link}. Otherwise the table's entry comes back as it was (a later
    Japan year or a tie changes nothing and is not logged).
    """
    if original is None:
        return table
    link, year = original
    if table is not None and year >= table["year"]:
        return table
    return {"year": year, "region": JAPAN_REGION, "source": link}


def link_pmda_summaries(approved: Iterable[ApprovedMedicine],
                        disease_id: str) -> List[ApprovedMedicine]:
    """The main Approved list, with the Japan cards that have PMDA's English
    summary marked (ticket 2.68).

    approved is the MAIN Approved list. A card that carries JAPAN_LINE and
    that pmda_summaries.json names for this disease comes back with the
    summary's link and year: it then shows pmda_line(year), opens the link
    as its Source record, and so never goes in no_regulator_box. Every
    other card comes back as it was, in the same order: a card with no
    entry keeps JAPAN_LINE. Nothing is added or taken off the list.
    """
    summaries = pmda_summaries()
    out: List[ApprovedMedicine] = []
    for medicine in approved:
        found = summaries.get((medicine.id, disease_id))
        if found and medicine.proof_note == JAPAN_LINE:
            medicine = replace(medicine, pmda_link=found[0], pmda_year=found[1])
        out.append(medicine)
    return out


def skip_boxed_pmda_summaries(boxed: Iterable[ApprovedMedicine],
                              disease_id: str) -> List[str]:
    """The ids of cards in the narrower or wider-group box that
    pmda_summaries.json names for this disease (ticket 2.68, MAIN 5, 26 Nov).

    Main list only: such a card is left untouched and keeps its line and
    link. Each entry skipped is written to the log as a warning, so a hand
    check can find it. The app never refuses to start for it.
    """
    summaries = pmda_summaries()
    skipped = [medicine.id for medicine in boxed if (medicine.id, disease_id) in summaries]
    for medicine_id in skipped:
        _log.warning("pmda_summaries.json: skipped the entry for %s on %s: the card is in "
                     "the narrower or wider-group box, not on the main list.",
                     medicine_id, disease_id)
    return skipped


def _read_left_out() -> list:
    """The one place the left-out file is read. Tests replace this."""
    return json.loads(LEFT_OUT_FILE.read_text(encoding="utf-8"))


def left_out_by_hand() -> Set[Tuple[str, str]]:
    """The left-out list as (medicine id, disease id) pairs (ticket 2.18).

    Each entry holds exactly three things: the medicine's id, the disease's
    id and the date; it may also carry a "source" (ticket G9). An entry that
    is not written this way raises
    ValueError, as for corrections: the list is never half read.

    Kashish's rule of 19 Nov: only a hand check may remove a card. This
    list is written by hand. No code adds to it.
    """
    entries = _read_left_out()
    if not isinstance(entries, list):
        raise ValueError("left_out.json must hold a list.")
    pairs = set()
    for entry in entries:
        keys = LEFT_OUT_KEYS
        if isinstance(entry, dict) and LEFT_OUT_EXTRA_KEY in entry:
            source = entry[LEFT_OUT_EXTRA_KEY]
            if not (isinstance(source, str) and (source.startswith(("https://", "http://"))
                                                 or source.startswith("DECISIONS.md"))):
                raise ValueError(f"A left-out entry's source must be a link or a DECISIONS.md "
                                 f"reference: {entry!r}")
            keys = LEFT_OUT_KEYS | {LEFT_OUT_EXTRA_KEY}
        pairs.add(_checked_pair(entry, keys, "A left-out entry"))
    return pairs


def pushes_wrong_way(disease_id: str) -> Set[str]:
    """The ids of the medicines left out by hand for this disease.

    The same medicine under another disease is not in the answer. Ticket
    FOLD1: a listed salt's folded medicine is in the answer too (Kashish,
    3 Dec: a salt is the same medicine).
    """
    return _with_folded(medicine_id for medicine_id, listed_for in left_out_by_hand()
                        if listed_for == disease_id)


def leave_out(new_clues: Iterable[Clue], listed: Iterable[str]) -> Tuple[List[Clue], int]:
    """New clues without the listed medicines, and how many were taken out.

    Like taking some cards out of a ranked pile: the rest keep their
    order. new_clues is the New clues tab only. Approved and In trials
    are never handed in, so the list cannot change them. The number
    counts only clues that were in the pile: a listed medicine that was
    not a new clue is not counted. listed holds family ids (pushes_wrong_way).
    """
    listed = set(listed)
    new_clues = list(new_clues)
    kept = [clue for clue in new_clues if _family_id(clue.medicine) not in listed]
    return kept, len(new_clues) - len(kept)


def wrong_way_line(count: int) -> Optional[str]:
    """Kashish's words of 19 Nov, exactly, for the bottom of the New clues
    list. None if no medicine was left out: then there is no line."""
    if count < 1:
        return None
    if count == 1:
        return "1 medicine left out because it pushes the wrong way for this disease."
    return f"{count} medicines left out because they push the wrong way for this disease."


def one_way_proteins(
    approved: Iterable[ApprovedMedicine], wrong: Iterable[str] = ()
) -> Dict[str, str]:
    """Protein id -> "up" or "down", for the proteins that are one-way.

    Like a one-way street: every approved medicine on it drives the same
    way. approved is the MAIN Approved list only (Tabs.approved), never
    the narrower box or the wider box. wrong holds the ids of the
    medicines with the red warning for this disease (looks_wrong): they
    are left out. A medicine that turns the protein "mixed" or "unknown"
    is ignored. A protein with some medicines up and some down is
    both-ways, and a protein with none left is not known: neither is in
    the answer.
    """
    wrong = set(wrong)
    seen: Dict[str, Set[str]] = {}  # protein id -> the directions met
    for medicine in approved:
        if medicine.id in wrong or medicine.clue is None:
            continue
        for path in medicine.clue.paths:
            if path.direction in ("up", "down"):
                seen.setdefault(path.target.id, set()).add(path.direction)
    return {
        target_id: next(iter(directions))
        for target_id, directions in seen.items()
        if len(directions) == 1
    }


def opposite_way(clue: Clue, one_way: Dict[str, str]) -> Set[str]:
    """The ids of the clue's proteins that carry OPPOSITE_LINE.

    clue is a New clues or In trials card, never an Approved one. one_way
    comes from one_way_proteins. Only up against down, or down against
    up, counts. A clue that turns the protein "mixed" or "unknown" never
    gets the line.
    """
    against = {"up": "down", "down": "up"}
    return {
        path.target.id
        for path in clue.paths
        if path.direction in against and one_way.get(path.target.id) == against[path.direction]
    }


def opposite_box(new_clues: Iterable[Clue], one_way: Dict[str, str]) -> List[Clue]:
    """The new clues that go in the folded opposite-way box (ticket 2.28).

    A clue is in the box when at least one of its proteins carries
    OPPOSITE_LINE (opposite_way). The clues come back in the order they
    were handed in: the list's own order. new_clues is the New clues tab
    after the hand-written left-out list (leave_out), so a clue left out
    by hand is never here. Nothing is taken off the tab by this: the
    answer only says which of its cards sit in the box.
    """
    return [clue for clue in new_clues if opposite_way(clue, one_way)]


def _parent_first(family_id: str, forms: Dict[str, str]) -> Tuple[str, ...]:
    """The form names in the order they were met, but the parent first."""
    ids = sorted(forms, key=lambda form_id: form_id != family_id)  # sorted keeps the rest in order
    return tuple(forms[form_id] for form_id in ids)


def preload(disease_ids: Iterable[str], top_targets: int = PRELOAD_TARGETS) -> List[str]:
    """Fill the saved results for these disease ids. -> the ids that were loaded.

    For each disease it asks for the disease record, its top proteins and
    the medicines for each protein: the questions a search for that disease
    asks. An id Open Targets does not know is skipped. Explanations are not
    made here.
    """
    loaded = []
    for disease_id in disease_ids:
        disease = fetch_disease(disease_id)
        if disease is None:
            continue
        find_clues(disease, fetch_targets(disease, top_targets))
        loaded.append(disease.id)
    return loaded


def main(argv: Optional[List[str]] = None) -> int:
    wanted = sys.argv[1:] if argv is None else argv
    if not wanted:
        print("Give one or more disease ids, like: python -m moonlight.engine MONDO_0015924")
        return 2
    loaded = preload(wanted)
    for disease_id in wanted:
        print(f"{disease_id}: {'saved' if disease_id in loaded else 'not known to Open Targets'}")
    return 0 if len(loaded) == len(wanted) else 1


if __name__ == "__main__":
    sys.exit(main())
