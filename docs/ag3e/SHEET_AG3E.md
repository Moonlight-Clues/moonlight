# Ticket AG3e: for Kashish's sheet

Smaller first answers from the MCP. Nothing here is signed: every word below is UNSIGNED. The MCP server is not
public until Kashish signs its words (mcp_words.json, D2).

Why: a plain moonlight_get_disease call gave up to 200 rows a list (up to 20,000 tokens), and a plain
moonlight_list_corrections call filled 20,000 tokens. An assistant that wanted a summary paid for all of it. Since
AG3d every list says "shown N of TOTAL" and cut_short, so a shorter first answer is safe: it says it is part of a list.

No safety words change. The website and its .json routes do not change (they keep 200 rows a list, and take no limit).

## 1. New argument (moonlight/mcp_words.json, arguments.limit)

On moonlight_get_disease, moonlight_get_medicine, moonlight_get_protein and moonlight_list_corrections:

| Argument | Words |
|---|---|
| limit | Optional. The most rows of each list in this answer, a whole number from 1 to 200; 25 when left out. |

moonlight_search does not take it: it keeps its 25 pages of each kind.

## 2. New error words (moonlight/mcp_words.json, errors.bad_limit; the answer's error code is bad_argument)

| Field | Words |
|---|---|
| message | `The limit {typed} is not a whole number from 1 to 200.` |
| how_to_fix | `Call {tool} again with limit set to a whole number from 1 to 200, or with no limit for 25 rows of each list.` |

## 3. Tool descriptions: sentences added or changed (moonlight/mcp_words.json, each tool's 'ag3e')

| Tool | Sentence |
|---|---|
| moonlight_get_disease, moonlight_get_medicine, moonlight_get_protein | Each list in tabs holds up to limit rows (25 when limit is left out, at most 200), fewer when the answer would pass 20,000 tokens, with rows_total and next_cursor. |
| moonlight_get_disease | The error field is machine-readable: when a call goes wrong it holds one of the codes no_match, no_match_choices, bad_argument, empty, switched_off or moved_no_page, beside message and how_to_fix in words. |
| moonlight_get_medicine, moonlight_get_protein | The error field is machine-readable: when a call goes wrong it holds one of the codes no_match, no_match_choices, bad_argument, empty or switched_off, beside message and how_to_fix in words. |
| moonlight_list_corrections | Up to limit rows come at once (25 when limit is left out, at most 200), fewer when they would pass 20,000 tokens, with rows_total and next_cursor; to read on, call again with cursor (that next_cursor) and the same disease or medicine. |
| moonlight_search | Example: moonlight_search with q "asthma". |
| moonlight_get_disease | Example: moonlight_get_disease with name_or_id "asthma", section "in_trials", limit 50. |
| moonlight_get_medicine | Example: moonlight_get_medicine with name "sildenafil", section "approved", limit 50. |
| moonlight_get_protein | Example: moonlight_get_protein with symbol "PDE5A", section "medicines", limit 50. |
| moonlight_list_corrections | Example: moonlight_list_corrections with medicine "dexamethasone", limit 50. |

Changed, not new: the two "up to limit rows" sentences replace "Each list in tabs holds up to 200 rows, ..." and
"As many rows as fit in 20,000 tokens come at once, ...". The example is always the last sentence of a description.
