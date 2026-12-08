# Ticket AG3d: for Kashish's sheet

MCP paging honesty. Nothing here is signed: every word below is UNSIGNED. The MCP server is not public
until Kashish signs its words (mcp_words.json, D2), and the .json routes are off unless DATA_JSON_ENABLED is set.

Why: in the AG5H-r review, AI assistants read the first part of a long list (200 trials of 263, 186 corrections
of 377) and said it was the whole list (Q12 and Q30). Each list now says how much of it is shown, and when it is
cut short it says so in words.

No safety words change. The safety line is already the first field (safety) of every answer, word for word.

## 1. New words on every list of a disease, medicine or protein answer (moonlight/data_json.py)

These are in the .json routes' answers too, because the MCP tools hand on those answers unchanged.

| Field | Words | When |
|---|---|---|
| shown | `shown {shown} of {total}` | every list |
| cut_short | `Cut short: this is part of a longer list, rows {first} to {last} of {total}. Ask again with {again} to read on, and read to the end before stating any total.` | the list goes on after these rows |
| cut_short | `Cut short: this is the last part of a longer list, rows {first} to {last} of {total}. The rows before them came in earlier answers; count them too before stating any total.` | the last part of a longer list |
| cut_short | `Cut short: no rows from here. The list has {total} rows in all, and they came in earlier answers.` | a cursor past the end |
| (inside cut_short, `{again}`) | `section "{section}" and cursor "{cursor}"` | a list of a disease, medicine or protein |

Example (rheumatoid arthritis, In trials, first answer): shown 200 of 263, and
"Cut short: this is part of a longer list, rows 1 to 200 of 263. Ask again with section "in_trials" and cursor "200" to read on, and read to the end before stating any total."

Not words: an in_trials row now keeps its trial phase (phase) without detail=full, as it does with it.

## 2. New words in the MCP's own answers (moonlight/mcp_words.json, 'reading_on')

| Where | Words |
|---|---|
| corrections, inside cut_short (`{again}`) | `cursor "{cursor}" and the same disease or medicine` |
| search, cut_short of one kind | `Cut short: {shown} of the {total} {kind} pages that match are listed. The search page at url lists them all, or search with more words; never state {shown} as the total.` |

Search takes no cursor (adding one would change its arguments), so its cut-short line points to the search page.

## 3. Tool descriptions: sentences added or changed (moonlight/mcp_words.json, each tool's 'ag3d')

| Tool | Sentence |
|---|---|
| moonlight_search | sections says, for each kind, rows_total and shown (such as "shown 25 of 40"), and cut_short when more pages of that kind match than are listed: the rest are on the search page at url, so never state the rows listed as a total. |
| moonlight_get_disease | Without detail a row holds its name, id, address, sources, hand corrections and box, and an in_trials row its trial phase too; detail "full" gives every field of each row. |
| moonlight_get_disease | Each list in tabs says shown (such as "shown 200 of 263") and, when its rows are not the whole list, cut_short: follow next_cursor until it is null before you state any total. |
| moonlight_get_medicine | Without detail a row holds its name, id, address, sources, hand corrections and box, and an in_trials row its trial phase too; detail "full" gives every field of each row. |
| moonlight_get_medicine | Each list in tabs says shown (such as "shown 200 of 263") and, when its rows are not the whole list, cut_short: follow next_cursor until it is null before you state any total. |
| moonlight_get_protein | Each list in tabs says shown (such as "shown 200 of 263") and, when its rows are not the whole list, cut_short: follow next_cursor until it is null before you state any total. |
| moonlight_list_corrections | Each answer says shown (such as "shown 186 of 377") and, when its rows are not the whole list, cut_short: follow next_cursor until it is null before you state any total. |

Changed, not new: the get_disease and get_medicine sentence on rows without detail now ends
"and an in_trials row its trial phase too".
