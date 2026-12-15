"""Ticket EA2. The expanded access words that are signed, listed in words.json with who signed them.

expanded_access_box.py (the box and the trial-card row) reads them from here. Its other words stay UNSIGNED in
moonlight/expanded_access_words.json. The list page's own lines are expanded_access_page.py's (PR 530).
"""

# The safety lines, signed by Kashish on 2026-12-15. The box's safety block is K1 (bold), K2, K3, then K8.
K1 = "These are records in a public register. They are not offers of treatment."
K2 = ("A record says a company or hospital has told ClinicalTrials.gov that it may provide a treatment that is still "
      "being studied, outside a trial.")
K3 = "It does not say who would be accepted. It may no longer be open."
K8 = "Only a doctor can ask for it for their patient."

# The rest, signed by Shreshth on 2026-12-15.
# The closed box's second line: how many records are listed as available.
COUNT_ONE = "1 record, not an offer."
COUNT_MANY = "{n} records, not offers."
COUNT_NONE = "None listed as available now."
# The link to the list page, /expanded-access.
LIST_LINK = "The expanded access list"
# On a wide page (expanded_access_box.WIDE). {name} is the page's own name both times, as signed.
WIDE_LINE = ("{name} is a wide group. Records written for one kind of {name} are on that disease's page and in the "
             "list, under {department}.")
# The trial-card row, and the line under it with one of the two statuses.
TRIAL_ROW = "An expanded access record is linked to this trial"
TRIAL_UNDER = "{status}. A register record, not an offer."
STATUS_AVAILABLE = "Listed as available"
STATUS_TEMPORARY = "Listed as temporarily not available"
