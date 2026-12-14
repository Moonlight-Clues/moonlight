# LIVE1: the old tests with the live switches on

Ticket LIVE1 (MAIN 13), fix 1 of `moonlight/for-main13/code-review.md`. Test only: no site code and no existing
test changed.

## How it was run

- The live set: every on/off switch in `deploy/service.yaml` and `deploy/mcp-service.yaml` at their live values,
  plus `DOCTOR_VIEW_ENABLED=1`, `HOME_V3_ENABLED=1` and `DOCTOR_ALERTS_ENABLED=1` (26 switches), and every real
  hand list loaded (all 8 conftest markers on every test). `tests/live1_site.py` reads the two yaml files, so the
  set follows them.
- New test `tests/test_live_switches_live1.py` (runs in CI with the rest): starts the real app with the website's
  live set and a small built site, a fake alerts store and mailer, no network, and opens every page type and every
  MCP tool once. 16 tests, all pass.
- The old suite again with the live set: `PYTHONPATH=tests python -m pytest tests/test_*.py -p live1_plugin`
  (the plugin, `tests/live1_plugin.py`, is never loaded by default). `LIVE1_ONLY=<name,...>` turns on only the
  named switches or markers, which is how each cause below was found.
- Both runs (plain and live) were split in 4 parts as CI splits them, offline (proxy set to a dead address).

## Counts

- Old suite, plain: 1,374 tests fail or error here, nearly all because the browser tests cannot download
  Chromium in this sandbox. The live run adds **413 tests in 121 files** that pass plain and fail live.
  No test passes live and fails plain.
- Of the 413: **3 real bugs**, **410 tests out of date**.
- Cause, found by running the 413 again with switches only, then hand lists only: switches 234, hand lists 137,
  either one alone 40, only both together 2.
- Kind: 408 assertion failures, 5 setup errors (the setup errors are the text-date fake below).
- One test (`test_preview_prv1.py::test_on_home_page_loses_umami_and_gets_the_footer_word`) failed in two of
  three live runs; it is listed with its reason.

## Not checked here

- Browser tests (Playwright): Chromium cannot be downloaded in this sandbox, so they error in both runs. CI runs them.
- Drawing tests that need RDKit: not installed here, the same in both runs.
- Which one of the 8 hand lists moves each "hand lists" test: only salt parents was run alone (it explains 87 of
  the 177 hand-list failures); the rest were not split further.

## Also seen (not test failures)

- `moonlight/description_credits.py` and `moonlight/guide_page.py` still mark the Orphanet line, the NCIt line
  and Orphanet's AI statement as UNSIGNED ("Kashish signs them before the switch goes on"), while
  `DESCRIPTION_CREDITS_ENABLED` is "1" in both deploy files. If they were signed, only the comments are behind.
- In the plain run and in the live runs, something now and then reached for `api.2612.platform.opentargets.org`
  (the sandbox refused it). It came and went between runs of the same files, and a guard on Python sockets logged
  no outside connection, so it was not traced. Tests must not touch the network (CLAUDE.md), so it may be worth a
  look. One run of the new LIVE1 test with ten other files saw it; the same files run again, with and without the
  LIVE1 test, did not.

## Real bugs: 3 tests


### 1 test (switches)

/sitemap.xml names sitemap-departments.xml whenever DOCTOR_VIEW_ENABLED is on, but the part answers 404 when Doctor View has no data to draw (this test's site has no Open Targets copy). The medicines, proteins and trials parts are named only when their data is there. On the real site the data is there and the part answers 200 (the new LIVE1 test checks it), so a reader sees nothing wrong today.

- `tests/test_seo1.py::test_every_sitemap_url_is_a_page_a_search_engine_may_index`

### 1 test (switches)

With DOCTOR_ALERTS_ENABLED on, the privacy page shows the Alerts line (signed 13 Dec, PR 482): 'Moonlight keeps only your email address...'. AG7b bans the word 'only' on the privacy page. Two signed rules clash: needs a call, reword the line or let the ban allow it.

- `tests/test_add_privacy_ag7b.py::test_every_privacy_sentence_is_signed_and_clean`

### 1 test (switches)

With TRIALS_PAGE_ENABLED on, every disease page links /trials/<slug>, and that page is noindex (TRIALS1d). LINK1 says an indexable page never links a noindex page: 18 such links on the 18-disease proof site. Needs a call: drop the link, let /trials/<slug> be indexed, or write the exception into LINK1.

- `tests/test_zz_link1_clean_addresses.py::test_indexable_pages_use_clean_addresses_and_skip_noindex_pages`

## Tests out of date: 410 tests


### 124 tests (hand lists)

It was written before a later hand list, so conftest blanks that list for it; LIVE1 loads every hand list, and the later list changes the answer it pins, as that list's ticket meant.

- `tests/test_api.py::test_53_an_approved_item_has_its_facts_and_no_rank_explanation_or_ending`
- `tests/test_approval_proof.py::test_example_atopic_eczema_exactly_twelve_cards_show_the_line`
- `tests/test_approval_proof.py::test_example_huntington_disease_exactly_four_cards_show_the_line`
- `tests/test_approvals_fourth_batch.py::test_elafibranor_and_seladelpar_are_each_under_approved_a_to_z`
- `tests/test_approvals_fourth_batch.py::test_the_approved_list_is_a_to_z_and_every_other_card_stays_where_it_was[autoimmune thrombocytopenic purpura]`
- `tests/test_approvals_fourth_batch.py::test_the_approved_list_is_a_to_z_and_every_other_card_stays_where_it_was[myasthenia gravis]`
- `tests/test_approvals_fourth_batch.py::test_they_are_no_longer_in_a_trials_box_or_list_and_nothing_else_changes`
- `tests/test_approvals_third_batch.py::test_before_valbenazine_was_only_in_the_wider_group_box_of_huntington_disease`
- `tests/test_approvals_third_batch.py::test_deutetrabenazine_is_under_approved_already_inside_tetrabenazines_card`
- `tests/test_approvals_third_batch.py::test_valbenazine_is_nowhere_else_on_the_page_and_nothing_else_changes`
- `tests/test_approvals_third_batch.py::test_valbenazine_is_on_the_approved_list_a_to_z_with_the_line_and_its_label`
- `tests/test_box_labels.py::test_example_5_no_card_moved[MONDO_0004979]`
- `tests/test_box_labels.py::test_example_5_no_card_moved[MONDO_0004980]`
- `tests/test_box_labels.py::test_example_5_no_card_moved[MONDO_0007254]`
- `tests/test_box_labels.py::test_example_5_no_card_moved[MONDO_0015924]`
- `tests/test_box_labels.py::test_example_5_no_card_moved[MONDO_0019065]`
- `tests/test_box_labels.py::test_example_5_no_card_moved[MONDO_0020511]`
- `tests/test_broad_groups.py::test_the_put_back_helper_gives_the_page_without_the_list[MONDO_0007915]`
- `tests/test_card_words_3_10.py::test_the_tag_changes_nothing_else_on_a_card`
- `tests/test_family.py::test_amyloidosis_main_list_is_5_the_narrower_box_is_6_and_the_box_is_empty`
- `tests/test_family.py::test_amyloidosis_one_medicine_leaves_new_clues`
- `tests/test_family.py::test_api_amyloidosis_labels_only_on_the_six_from_children`
- `tests/test_family.py::test_api_pre_b_all_main_list_empty_box_of_15_each_with_the_parent_label`
- `tests/test_family.py::test_atopic_eczema_33_medicines_leave_new_clues_and_in_trials_is_unchanged`
- `tests/test_family.py::test_atopic_eczema_main_list_is_41_the_narrower_box_is_4_and_the_box_is_68`
- `tests/test_family.py::test_pre_b_all_in_trials_and_new_clues_are_unchanged`
- `tests/test_family.py::test_the_runner_counts_33_for_atopic_eczema_and_keeps_in_trials`
- `tests/test_family.py::test_the_runner_does_not_print_a_labelled_medicine_as_a_new_clue`
- `tests/test_gene_evidence.py::test_the_clue_order_and_the_points_do_not_change`
- `tests/test_givosiran_2_61.py::test_before_givosiran_was_in_the_no_regulator_box_with_a_trial_source`
- `tests/test_givosiran_2_61.py::test_every_other_card_keeps_its_seat_and_its_source_record`
- `tests/test_hand_withdrawals_2_51.py::test_an_entry_for_a_medicine_not_on_the_page_changes_nothing`
- `tests/test_hand_withdrawals_2_51.py::test_an_entry_for_another_disease_changes_nothing`
- `tests/test_huntington_limit_line.py::test_example_every_other_part_is_what_main_sent`
- `tests/test_huntington_limit_line.py::test_example_the_two_cards_change_only_by_the_line`
- `tests/test_label_limit_line.py::test_methimazole_on_the_same_page_shows_the_first_line_only`
- `tests/test_label_limit_line.py::test_propylthiouracil_is_nowhere_else_on_the_page_and_nothing_else_changes`
- `tests/test_label_limit_line.py::test_propylthiouracil_is_under_approved_a_to_z`
- `tests/test_left_out_r1_r6.py::test_the_engine_reads_each_pages_new_entries`
- `tests/test_list_changes_2_58.py::test_nothing_else_on_the_asthma_page_changes`
- `tests/test_match.py::test_a_name_on_two_medicines_matches_nothing_and_is_logged`
- `tests/test_mcp_shape_view_shape2.py::test_a_protein_outside_the_ids_list_gets_no_panel_and_the_same_bytes`
- `tests/test_more_in_trials.py::test_breast_cancer_shows_all_365`
- `tests/test_more_in_trials.py::test_every_old_key_answers_what_it_answered_before`
- `tests/test_narrower_box.py::test_add_on_2_breast_cancer_and_asthma_boxes`
- `tests/test_narrower_box.py::test_add_on_2_nobody_goes_missing`
- `tests/test_narrower_box.py::test_add_on_the_line_for_each_example`
- `tests/test_narrower_box.py::test_amyloidosis_main_list_5_narrower_box_6_no_wider_box`
- `tests/test_narrower_box.py::test_api_amyloidosis_and_eczema_through_the_api`
- `tests/test_narrower_box.py::test_atopic_eczema_main_list_41_narrower_box_4_wider_box_68`
- `tests/test_narrower_box.py::test_in_trials_and_new_clues_are_as_they_were_for_every_example`
- `tests/test_new_in_trials.py::test_pbc_every_old_key_answers_what_it_answered_before`
- `tests/test_night_view_nv1.py::test_the_day_corrections_page_is_the_old_page_apart_from_tags_button_and_script`
- `tests/test_no_regulator_line.py::test_api_no_approved_card_gains_an_ending_or_an_explanation`
- `tests/test_no_regulator_line.py::test_every_saved_card_follows_the_rule_read_straight_from_the_saved_reports[Huntington disease]`
- `tests/test_no_regulator_line.py::test_example_6_the_same_cards_in_the_same_order_as_before[Duchenne muscular dystrophy]`
- `tests/test_no_regulator_line.py::test_example_6_the_same_cards_in_the_same_order_as_before[Huntington disease]`
- `tests/test_no_regulator_line.py::test_example_6_the_same_cards_in_the_same_order_as_before[narcolepsy]`
- `tests/test_no_regulator_line.py::test_example_6_the_same_cards_in_the_same_order_as_before[sarcoidosis]`
- `tests/test_no_regulator_line.py::test_example_7_an_answer_with_no_source_anywhere_is_not_said`
- `tests/test_no_regulator_line.py::test_fetch_agrees_with_the_saved_reports_for_every_approved_family`
- `tests/test_no_regulator_line.py::test_seven_of_the_forty_saved_approved_cards_carry_the_line`
- `tests/test_no_source_line.py::test_leukemia_has_cards_in_all_eight_places`
- `tests/test_no_source_line.py::test_the_five_asthma_clues_with_no_link_stay_in_the_answer`
- `tests/test_old_withdrawn_flag.py::test_every_card_shown_today_is_where_it_was_letter_for_letter[MONDO_0002050]`
- `tests/test_old_withdrawn_flag.py::test_every_card_shown_today_is_where_it_was_letter_for_letter[MONDO_0004979]`
- `tests/test_old_withdrawn_flag.py::test_every_card_shown_today_is_where_it_was_letter_for_letter[MONDO_0005027]`
- `tests/test_old_withdrawn_flag.py::test_every_card_shown_today_is_where_it_was_letter_for_letter[MONDO_0005148]`
- `tests/test_old_withdrawn_flag.py::test_every_card_shown_today_is_where_it_was_letter_for_letter[MONDO_0005180]`
- `tests/test_old_withdrawn_flag.py::test_every_card_shown_today_is_where_it_was_letter_for_letter[MONDO_0008383]`
- `tests/test_old_withdrawn_flag.py::test_every_card_shown_today_is_where_it_was_letter_for_letter[MONDO_0018874]`
- `tests/test_old_withdrawn_flag.py::test_every_card_shown_today_is_where_it_was_letter_for_letter[MONDO_0018912]`
- `tests/test_old_withdrawn_flag.py::test_exactly_the_eight_come_back_and_nothing_else`
- `tests/test_old_withdrawn_flag.py::test_the_tab_number_counts_the_cards_that_came_back[MONDO_0004979]`
- `tests/test_old_withdrawn_flag.py::test_the_tab_number_counts_the_cards_that_came_back[MONDO_0005027]`
- `tests/test_old_withdrawn_flag.py::test_the_tab_number_counts_the_cards_that_came_back[MONDO_0005148]`
- `tests/test_old_withdrawn_flag.py::test_the_tab_number_counts_the_cards_that_came_back[MONDO_0008383]`
- `tests/test_pmda_summaries_2_68.py::test_a_card_with_a_us_label_is_not_touched_even_with_an_entry`
- `tests/test_red_warnings_2_62.py::test_no_other_card_moves[MONDO_0005002]`
- `tests/test_red_warnings_2_62.py::test_part3_row8_the_card_shows_the_only_some_people_line_and_keeps_its_added_line[pair0]`
- `tests/test_red_warnings_2_62.py::test_the_card_is_in_the_red_box_with_the_note[row06-CHEMBL1676-MONDO_0005002]`
- `tests/test_red_warnings_2_62.py::test_the_card_was_not_red_before[row06-CHEMBL1676-MONDO_0005002]`
- `tests/test_red_warnings_2_62.py::test_the_eight_checked_not_red_cards_are_unchanged[MONDO_0005002-CHEMBL1473]`
- `tests/test_red_warnings_2_62.py::test_the_offline_before_is_the_live_answer_saved_at_recording[EFO_0803536]`
- `tests/test_red_warnings_2_62.py::test_the_offline_before_is_the_live_answer_saved_at_recording[MONDO_0004979]`
- `tests/test_red_warnings_2_62.py::test_the_offline_before_is_the_live_answer_saved_at_recording[MONDO_0005002]`
- `tests/test_red_warnings_2_62.py::test_the_offline_before_is_the_live_answer_saved_at_recording[MONDO_0008383]`
- `tests/test_red_warnings_2_62.py::test_the_offline_before_is_the_live_answer_saved_at_recording[MONDO_0010602]`
- `tests/test_salt_in_trials_3_28.py::test_no_card_leaves_an_approved_box[MONDO_0003233]`
- `tests/test_salt_in_trials_3_28.py::test_no_card_leaves_an_approved_box[MONDO_0007739]`
- `tests/test_salt_loose_ends_3_24.py::test_every_other_card_on_the_3_23_pages_is_unchanged[MONDO_0003233]`
- `tests/test_salt_loose_ends_3_24.py::test_every_other_card_on_the_3_23_pages_is_unchanged[MONDO_0005148]`
- `tests/test_salt_loose_ends_3_24.py::test_every_other_card_on_the_3_23_pages_is_unchanged[MONDO_0007739]`
- `tests/test_tab_counts_g16.py::test_the_server_approved_tab_counts_its_main_list[MONDO_0004979]`
- `tests/test_tafamidis_warning.py::test_the_card_keeps_its_place_and_nothing_else_on_the_page_changes`
- `tests/test_wider_labels_2_63.py::test_no_other_card_on_the_page_changes[MONDO_0005148]`
- `tests/test_wider_labels_2_63.py::test_no_other_card_on_the_page_changes[MONDO_0010602]`
- `tests/test_withdrawal_line.py::test_example_everything_else_is_letter_for_letter_what_main_gives`
- `tests/test_withdrawal_line.py::test_guard_a_wider_group_card_gets_the_line_from_the_list_it_came_from`
- `tests/test_withdrawal_wording_2_65.py::test_every_card_keeps_its_withdrawal_line_with_the_real_lists[MONDO_0004979]`
- `tests/test_withdrawal_wording_2_65.py::test_every_card_keeps_its_withdrawal_line_with_the_real_lists[MONDO_0005027]`
- `tests/test_withdrawal_wording_2_65.py::test_every_card_keeps_its_withdrawal_line_with_the_real_lists[MONDO_0005148]`
- `tests/test_withdrawal_wording_2_65.py::test_every_card_keeps_its_withdrawal_line_with_the_real_lists[MONDO_0008383]`
- `tests/test_wrong_approvals_box.py::test_example_approved_is_unchanged_the_same_six_in_the_same_order`
- `tests/test_wrong_approvals_box.py::test_example_every_old_key_answers_what_main_answered_and_one_key_is_new[MONDO_0007739]`
- `tests/test_wrong_approvals_box.py::test_example_every_old_key_answers_what_main_answered_and_one_key_is_new[MONDO_0019438]`
- `tests/test_wrong_approvals_box.py::test_example_in_trials_and_new_clues_are_letter_for_letter_what_main_gives`
- `tests/test_wrong_approvals_box.py::test_example_the_main_list_holds_tetrabenazine_then_valbenazine`
- `tests/test_wrong_approvals_box.py::test_example_the_number_on_the_tab_is_two`
- `tests/test_wrong_approvals_box.py::test_guard_a_hand_added_approval_with_a_corrections_entry_is_not_added_at_all`
- `tests/test_wrong_approvals_box.py::test_guard_sort_into_tabs_still_puts_the_four_on_the_approved_list`
- `tests/test_wrong_source_links.py::test_before_this_ticket_the_card_showed_the_old_link[CHEMBL1473-MONDO_0011786]`
- `tests/test_wrong_source_links.py::test_grey_line_box_and_place_are_otherwise_unchanged[CHEMBL1473-MONDO_0011786]`
- `tests/test_wrong_source_links.py::test_no_other_card_on_these_pages_changed_its_source_or_line`
- `tests/test_wrong_source_links.py::test_the_card_source_record_is_now_the_label_that_names_its_disease[CHEMBL1473-MONDO_0011786]`
- `tests/test_zz_shape3_show_protein_shape.py::test_any_other_value_is_off[0]`
- `tests/test_zz_shape3_show_protein_shape.py::test_any_other_value_is_off[2]`
- `tests/test_zz_shape3_show_protein_shape.py::test_any_other_value_is_off[]`
- `tests/test_zz_shape3_show_protein_shape.py::test_any_other_value_is_off[enabled]`
- `tests/test_zz_shape3_show_protein_shape.py::test_any_other_value_is_off[false]`
- `tests/test_zz_shape3_show_protein_shape.py::test_any_other_value_is_off[no]`
- `tests/test_zz_shape3_show_protein_shape.py::test_any_other_value_is_off[off]`
- `tests/test_zz_shape3_show_protein_shape.py::test_both_shape_switches_off_is_main_byte_for_byte[today]`
- `tests/test_zz_shape3_show_protein_shape.py::test_both_shape_switches_off_is_main_byte_for_byte[trials_off]`

### 40 tests (switches and hand lists, either alone)

It pins a page or answer made with the switches off and the later hand lists blanked; each of the two changes it on its own, on purpose.

- `tests/test_clean_print_is_the_only_change_prt3.py::test_taking_out_clean_print_gives_back_the_old_hash_of_every_page`
- `tests/test_lbl1_json_mcp.py::test_every_route_is_what_it_was_before_but_for_lbl1s_words_and_the_token_cap`
- `tests/test_lbl1_labels.py::test_the_three_pages_differ_from_before_only_by_the_new_words_and_the_two_notes`
- `tests/test_lbl1_pins.py::test_putting_lbl1s_words_back_gives_the_26_09_pins_of_before`
- `tests/test_lbl1_pins.py::test_putting_lbl1s_words_back_gives_the_26_12_pins_of_before`
- `tests/test_mcp_limit_ag3e.py::test_the_json_routes_are_byte_identical_to_before_and_take_no_limit`
- `tests/test_mcp_shape_image_shape1.py::test_any_other_value_is_off[0]`
- `tests/test_mcp_shape_image_shape1.py::test_any_other_value_is_off[2]`
- `tests/test_mcp_shape_image_shape1.py::test_any_other_value_is_off[]`
- `tests/test_mcp_shape_image_shape1.py::test_any_other_value_is_off[enabled]`
- `tests/test_mcp_shape_image_shape1.py::test_any_other_value_is_off[false]`
- `tests/test_mcp_shape_image_shape1.py::test_any_other_value_is_off[no]`
- `tests/test_mcp_shape_image_shape1.py::test_any_other_value_is_off[off]`
- `tests/test_mcp_shape_image_shape1.py::test_switch_off_is_main_byte_for_byte[both_on]`
- `tests/test_mcp_shape_view_shape2.py::test_switch_off_is_main_byte_for_byte[both_on]`
- `tests/test_medicine_pages_med3.py::test_chg1_taking_out_the_box_and_the_link_restores_the_old_pins`
- `tests/test_medicine_pages_med3.py::test_off_every_disease_page_is_byte_for_byte_what_main_drew_before_med3`
- `tests/test_name1_pages_proof.py::test_with_the_names_put_back_every_page_hashes_as_before_name1`
- `tests/test_ot2_pinned_pages_26_12.py::test_chg1_taking_out_the_box_and_the_link_restores_the_26_12_pins`
- `tests/test_ot2_pinned_pages_26_12.py::test_every_pinned_page_on_26_12_is_drawn_as_pinned`
- `tests/test_ot_copy_p3.py::test_the_11_diseases_from_the_copy_equal_the_saved_live_answers`
- `tests/test_red_warnings_2_62.py::test_the_offline_before_is_the_live_answer_saved_at_recording[MONDO_0005083]`
- `tests/test_red_warnings_2_62.py::test_the_offline_before_is_the_live_answer_saved_at_recording[MONDO_0005277]`
- `tests/test_search_is_the_only_change_srch1.py::test_without_the_chrome_every_page_hashes_as_before_srch1`
- `tests/test_search_is_the_only_change_srch1_pins.py::test_without_the_chrome_3d1s_protein_pages_hash_as_before_srch1`
- `tests/test_search_is_the_only_change_srch1_pins.py::test_without_the_chrome_ot2s_26_12_pages_hash_as_before_srch1`
- `tests/test_seo2.py::test_taking_out_seo2_gives_back_ot2s_26_12_pins`
- `tests/test_seo2.py::test_taking_out_seo2_gives_back_the_old_hash_of_every_disease_page`
- `tests/test_seo2.py::test_taking_out_seo2_gives_back_the_old_protein_page_hashes`
- `tests/test_shape3d_3d1.py::test_taking_out_the_three_pieces_gives_back_every_page_as_it_was`
- `tests/test_share_share1_pins.py::test_taking_out_share_gives_back_the_26_09_disease_pins`
- `tests/test_share_share1_pins.py::test_taking_out_share_gives_back_the_26_12_disease_pins`
- `tests/test_share_share1_pins.py::test_taking_out_share_gives_back_the_protein_pins`
- `tests/test_withdrawal_region_3_19.py::test_sickle_cell_saved_answers_give_the_saved_page`
- `tests/test_wordmark_is_the_only_change_prt1.py::test_taking_out_the_wordmark_gives_back_the_old_hash_of_every_page`
- `tests/test_zz_src2.py::test_guide_outside_sources_is_byte_identical_to_main[combo2]`
- `tests/test_zz_src2.py::test_guide_outside_sources_is_byte_identical_to_main[combo3]`
- `tests/test_zz_src2.py::test_guide_outside_sources_is_byte_identical_to_main[combo6]`
- `tests/test_zz_src2.py::test_guide_outside_sources_is_byte_identical_to_main[combo7]`
- `tests/test_zz_trialgap2.py::test_with_the_switch_off_the_pinned_pages_match_main`

### 17 tests (switches)

It sets api._today to a text date ('2026-12-05'); the site's _today gives a datetime.date, and with TRIALS_PAGE_ENABLED on the trials index subtracts dates, so the test's fake crashes, not the site.

- `tests/test_data_json_ag1.py::test_every_disease_row_has_its_fields_and_the_pages_words`
- `tests/test_data_json_ag1.py::test_the_18_proof_diseases_rows_equal_their_pages`
- `tests/test_data_json_d3.py::test_d4_rows_match_20_saved_pages_row_for_row`
- `tests/test_data_json_d3.py::test_the_date_is_the_one_the_page_shows`
- `tests/test_data_json_data1.py::test_every_disease_counts_match_its_page`
- `tests/test_data_json_data1.py::test_no_page_links_to_a_data_address_and_the_sitemap_has_none`
- `tests/test_data_json_data1.py::test_the_html_page_is_still_served_at_its_own_address`
- `tests/test_data_json_data1.py::test_the_html_pages_do_not_change_with_the_switch`
- `tests/test_home3.py::test_on_breast_cancer_s_numbers_are_its_own_page_s`
- `tests/test_home3.py::test_on_the_try_links_open_their_pages`
- `tests/test_protein_pages_pp2.py::test_diseases_are_exactly_the_pages_whose_top_proteins_hold_it_ordered_by_rank`
- `tests/test_protein_pages_pp2.py::test_off_a_disease_page_and_a_medicine_page_do_not_change`
- `tests/test_zz_combo2_combination_notes.py::test_the_acne_page_shows_the_tilia_and_ortho_notes_on_the_right_cards`
- `tests/test_zz_combo2_combination_notes.py::test_the_atopic_conjunctivitis_page_shows_the_zylet_note_on_both_cards`
- `tests/test_zz_lbl1b_bipolar2_page.py::test_the_two_notes_are_the_page_s_only_card_notes`
- `tests/test_zz_lbl1b_bipolar2_page.py::test_the_whole_bipolar_ii_page_shows_the_fluoxetine_note_with_its_own_label`
- `tests/test_zz_lbl1b_bipolar2_page.py::test_the_whole_bipolar_ii_page_shows_the_lithium_citrate_note_with_its_own_label`

### 16 tests (switches)

HOME_V3_ENABLED draws the new home (signed 13 Dec), so the old home's words, slots and markup this test reads are gone.

- `tests/test_design_pass.py::test_the_footer_keeps_the_contact_line_and_the_last_line_in_that_order`
- `tests/test_design_pass.py::test_the_heading_and_the_line_under_it_are_as_before`
- `tests/test_design_pass.py::test_the_search_box_is_as_before`
- `tests/test_guide_and_front_page.py::test_old_medicines_new_questions_is_removed`
- `tests/test_guide_and_front_page.py::test_the_big_heading_has_the_new_words`
- `tests/test_guide_and_front_page.py::test_the_line_under_the_heading_has_the_new_words`
- `tests/test_guide_and_front_page.py::test_the_search_box_the_chip_and_the_new_here_line_do_not_change`
- `tests/test_home_v2_hp4.py::test_every_link_on_the_new_home_is_44_px_tall`
- `tests/test_home_v2_hp4.py::test_off_the_home_page_is_byte_for_byte_today`
- `tests/test_home_v2_hp4.py::test_off_with_medicine_pages_on_the_home_page_is_what_it_was`
- `tests/test_home_v2_hp4.py::test_on_the_counts_come_from_the_files_and_a_missing_list_has_no_row`
- `tests/test_home_v2_hp4.py::test_on_the_rest_of_the_page_is_untouched`
- `tests/test_home_v2_hp4.py::test_on_the_words_are_h1_to_h13_without_proteins`
- `tests/test_home_v2_hp4.py::test_on_what_leaves_and_what_stays`
- `tests/test_page_tidy.py::test_b_it_is_the_front_pages_main_heading`
- `tests/test_page_tidy.py::test_b_the_new_heading_is_on_the_page_exactly_once`

### 14 tests (switches)

HOME_V3_ENABLED draws the new home (signed 13 Dec), so the old home's words, slots and markup this test reads are gone (HP-8's sky lives inside HOME_V2's home, which HOME_V3 replaces).

- `tests/test_home_sky_hp8.py::test_all_text_on_the_sky_passes_4_5_to_1[.guide-line a]`
- `tests/test_home_sky_hp8.py::test_all_text_on_the_sky_passes_4_5_to_1[.guide-line]`
- `tests/test_home_sky_hp8.py::test_all_text_on_the_sky_passes_4_5_to_1[.intro p]`
- `tests/test_home_sky_hp8.py::test_all_text_on_the_sky_passes_4_5_to_1[h1]`
- `tests/test_home_sky_hp8.py::test_all_text_on_the_sky_passes_4_5_to_1[label]`
- `tests/test_home_sky_hp8.py::test_only_colours_the_site_already_has`
- `tests/test_home_sky_hp8.py::test_only_the_lit_part_fades_in_once_and_never_with_reduced_motion`
- `tests/test_home_sky_hp8.py::test_sky_off_the_home_page_is_exactly_hp4s`
- `tests/test_home_sky_hp8.py::test_sky_on_the_moon_is_drawn_by_the_server_for_this_moment`
- `tests/test_home_sky_hp8.py::test_sky_on_the_sky_holds_the_headline_line_label_box_and_guide_line_and_not_the_rows`
- `tests/test_home_sky_hp8.py::test_the_box_keeps_its_own_fill`
- `tests/test_home_sky_hp8.py::test_the_headline_is_35_px_on_a_phone_and_56_at_1280_heavier_and_tighter`
- `tests/test_home_sky_hp8.py::test_the_sky_does_not_print`
- `tests/test_home_sky_hp8.py::test_the_sky_is_the_sites_navy_by_day_and_the_night_band_by_night`

### 14 tests (switches)

It expects the 6 MCP tools of its day; the live MCP service lists 10 (find_trials, get_trial, check_claim, show_protein_shape are on); it checks find_trials' switch-off state.

- `tests/test_zz_mcptrials1_find_trials.py::test_homepage_is_byte_for_byte_the_same`
- `tests/test_zz_mcptrials1_find_trials.py::test_off_by_default_five_tools_and_the_sixth_refused`
- `tests/test_zz_mcptrials1_find_trials.py::test_on_values_give_six[ YES ]`
- `tests/test_zz_mcptrials1_find_trials.py::test_on_values_give_six[1]`
- `tests/test_zz_mcptrials1_find_trials.py::test_on_values_give_six[on]`
- `tests/test_zz_mcptrials1_find_trials.py::test_on_values_give_six[true]`
- `tests/test_zz_mcptrials1_find_trials.py::test_on_values_give_six[yes]`
- `tests/test_zz_mcptrials1_find_trials.py::test_other_values_stay_off[0]`
- `tests/test_zz_mcptrials1_find_trials.py::test_other_values_stay_off[]`
- `tests/test_zz_mcptrials1_find_trials.py::test_other_values_stay_off[false]`
- `tests/test_zz_mcptrials1_find_trials.py::test_other_values_stay_off[no]`
- `tests/test_zz_mcptrials1_find_trials.py::test_other_values_stay_off[off]`
- `tests/test_zz_mcptrials1_find_trials.py::test_the_five_tools_and_instructions_are_byte_for_byte_the_same_with_the_switch_on`
- `tests/test_zz_mcptrials1_find_trials.py::test_the_tool_is_described_in_the_files_words`

### 14 tests (switches)

It pins tools/list and the website with MCP_SHAPE_VIEW off; with all live switches on, the list and pages differ.

- `tests/test_mcp_shape_view_shape2.py::test_a_changed_pinned_file_means_no_panel_at_all`
- `tests/test_mcp_shape_view_shape2.py::test_any_other_value_is_off[0]`
- `tests/test_mcp_shape_view_shape2.py::test_any_other_value_is_off[2]`
- `tests/test_mcp_shape_view_shape2.py::test_any_other_value_is_off[]`
- `tests/test_mcp_shape_view_shape2.py::test_any_other_value_is_off[enabled]`
- `tests/test_mcp_shape_view_shape2.py::test_any_other_value_is_off[false]`
- `tests/test_mcp_shape_view_shape2.py::test_any_other_value_is_off[no]`
- `tests/test_mcp_shape_view_shape2.py::test_any_other_value_is_off[off]`
- `tests/test_mcp_shape_view_shape2.py::test_switch_off_is_main_byte_for_byte[data_json_off]`
- `tests/test_mcp_shape_view_shape2.py::test_switch_off_is_main_byte_for_byte[protein_pages_off]`
- `tests/test_mcp_shape_view_shape2.py::test_switch_on_does_nothing_without_get_protein_s_two_switches[data_json_off]`
- `tests/test_mcp_shape_view_shape2.py::test_switch_on_does_nothing_without_get_protein_s_two_switches[protein_pages_off]`
- `tests/test_mcp_shape_view_shape2.py::test_the_shape_tool_names_the_panel_and_nothing_else_in_tools_list_changes`
- `tests/test_mcp_shape_view_shape2.py::test_the_website_does_not_change_with_the_switch`

### 10 tests (switches)

HOME_V3_ENABLED draws the new home (signed 13 Dec), so the old home's words, slots and markup this test reads are gone; 'no outside link' finds the new home's link to the code on GitHub (an <a> link, not a loaded font or script).

- `tests/test_api.py::test_54_example_2_no_http_link_to_any_outside_font_script_or_stylesheet`
- `tests/test_api.py::test_54_example_3_the_page_holds_the_two_links_to_the_guide_and_not_the_footer_line`
- `tests/test_api.py::test_54_how_to_read_a_card_is_beside_the_tabs_and_opens_at_the_card_and_its_key`
- `tests/test_api.py::test_54_the_small_line_is_under_the_search_box`
- `tests/test_api.py::test_did_you_mean_is_hidden_until_there_is_a_suggestion`
- `tests/test_api.py::test_did_you_mean_sits_above_the_matches_on_the_page`
- `tests/test_api.py::test_the_only_quick_start_chip_is_pah_by_its_id`
- `tests/test_api.py::test_the_page_has_no_outside_link`
- `tests/test_api.py::test_the_page_has_the_rule_text_slot_and_sidhas_other_slots`
- `tests/test_api.py::test_the_page_wording`

### 10 tests (switches)

SITEMAP_ENABLED adds the Sitemap line to robots.txt and the sitemap index gains the live parts.

- `tests/test_head_like_get_g8.py::test_get_answers_are_not_changed`
- `tests/test_medicine_pages_med3.py::test_off_the_sitemap_and_robots_are_as_before`
- `tests/test_preview_prv1.py::test_off_or_unset_is_byte_for_byte_as_today[0]`
- `tests/test_preview_prv1.py::test_off_or_unset_is_byte_for_byte_as_today[None]`
- `tests/test_preview_prv1.py::test_off_or_unset_is_byte_for_byte_as_today[]`
- `tests/test_preview_prv1.py::test_off_or_unset_is_byte_for_byte_as_today[false]`
- `tests/test_preview_prv1.py::test_off_or_unset_is_byte_for_byte_as_today[maybe]`
- `tests/test_preview_prv1.py::test_off_or_unset_is_byte_for_byte_as_today[no]`
- `tests/test_preview_prv1.py::test_off_or_unset_is_byte_for_byte_as_today[off]`
- `tests/test_search_basics_3_50.py::test_robots_txt_text_and_type`

### 10 tests (switches)

It pins a page or answer digest made with these switches off; the live switches change the page on purpose.

- `tests/test_mcp_limit_ag3e.py::test_remap1_breast_cancer_json_route_digests`
- `tests/test_medicine_pages_med3.py::test_on_a_disease_page_differs_from_before_only_by_its_links`
- `tests/test_zz_src2.py::test_add_outside_sources_is_byte_identical_to_main[False-False]`
- `tests/test_zz_src2.py::test_add_outside_sources_is_byte_identical_to_main[False-True]`
- `tests/test_zz_src2.py::test_add_outside_sources_is_byte_identical_to_main[True-False]`
- `tests/test_zz_src2.py::test_add_outside_sources_is_byte_identical_to_main[True-True]`
- `tests/test_zz_src2.py::test_guide_outside_sources_is_byte_identical_to_main[combo0]`
- `tests/test_zz_src2.py::test_guide_outside_sources_is_byte_identical_to_main[combo1]`
- `tests/test_zz_src2.py::test_guide_outside_sources_is_byte_identical_to_main[combo4]`
- `tests/test_zz_src2.py::test_guide_outside_sources_is_byte_identical_to_main[combo5]`

### 10 tests (switches)

It sets api._today to a text date ('2026-12-05'); the site's _today gives a datetime.date, and with TRIALS_PAGE_ENABLED on the trials index subtracts dates, so the test's fake crashes, not the site; one more expects the old /proteins search form, which HP-5 drops.

- `tests/test_protein_index_pp3.py::test_a_disease_page_links_its_top_proteins_the_same_way`
- `tests/test_protein_index_pp3.py::test_every_protein_link_on_every_medicine_and_disease_page_answers_200`
- `tests/test_protein_index_pp3.py::test_home_has_no_proteins_row_with_the_protein_switch_off`
- `tests/test_protein_index_pp3.py::test_home_prints_a_proteins_row_with_both_switches_on`
- `tests/test_protein_index_pp3.py::test_off_the_pages_are_the_ones_drawn_without_links`
- `tests/test_protein_index_pp3.py::test_off_the_sitemap_is_as_before`
- `tests/test_protein_index_pp3.py::test_off_there_is_no_protein_index_and_no_protein_link`
- `tests/test_protein_index_pp3.py::test_the_index_has_its_own_search_box_unless_home_v2_is_on`
- `tests/test_protein_index_pp3.py::test_the_medicine_part_is_still_named_beside_it`
- `tests/test_protein_index_pp3.py::test_the_sitemap_part_lists_exactly_the_index_s_pages`

### 9 tests (switches)

It reads the old home's <title> and opens /?disease=<id>; HOME_V3 draws the new home and DISEASE_ADDRESS_REDIRECTS moves old addresses to /disease/<slug>.

- `tests/test_page_title_3_29.py::test_a_known_disease_uses_open_targets_name`
- `tests/test_page_title_3_29.py::test_a_link_with_a_tab_still_uses_the_disease_name`
- `tests/test_page_title_3_29.py::test_a_name_with_html_is_escaped`
- `tests/test_page_title_3_29.py::test_an_unknown_id_is_not_written_into_the_page`
- `tests/test_page_title_3_29.py::test_an_unknown_id_uses_the_home_page_text`
- `tests/test_page_title_3_29.py::test_the_home_page_does_not_ask_open_targets`
- `tests/test_page_title_3_29.py::test_the_home_page_has_the_home_title_and_the_description`
- `tests/test_page_title_3_29.py::test_when_open_targets_does_not_answer_the_page_still_opens[problem0]`
- `tests/test_page_title_3_29.py::test_when_open_targets_does_not_answer_the_page_still_opens[problem1]`

### 8 tests (switches)

ONE_SEARCH and GUIDE_PAGE change the shared header (search icon, guide link); the test pins the header of its day.

- `tests/test_chrome.py::test_every_page_carries_exactly_the_pieces[on0]`
- `tests/test_chrome.py::test_every_page_carries_exactly_the_pieces[on1]`
- `tests/test_chrome.py::test_every_page_carries_exactly_the_pieces[on2]`
- `tests/test_chrome.py::test_every_page_carries_exactly_the_pieces[on3]`
- `tests/test_chrome.py::test_every_page_carries_exactly_the_pieces[on4]`
- `tests/test_chrome.py::test_one_page_of_every_type_has_byte_identical_header_and_footer`
- `tests/test_chrome.py::test_site_chrome_draws_the_pieces_for_every_switch[on1]`
- `tests/test_chrome.py::test_site_chrome_draws_the_pieces_for_every_switch[on3]`

### 8 tests (switches)

It expects the 6 MCP tools of its day; the live MCP service lists 10 (find_trials, get_trial, check_claim, show_protein_shape are on); it checks get_trial's switch-off state.

- `tests/test_zz_mcp5b2a_get_trial.py::test_find_trials_names_the_sibling_only_while_the_detail_switch_is_on`
- `tests/test_zz_mcp5b2a_get_trial.py::test_off_by_default_the_new_tool_is_absent`
- `tests/test_zz_mcp5b2a_get_trial.py::test_on_values_list_the_tool_after_the_five[1]`
- `tests/test_zz_mcp5b2a_get_trial.py::test_on_values_list_the_tool_after_the_five[on]`
- `tests/test_zz_mcp5b2a_get_trial.py::test_on_values_list_the_tool_after_the_five[true]`
- `tests/test_zz_mcp5b2a_get_trial.py::test_on_values_list_the_tool_after_the_five[yes]`
- `tests/test_zz_mcp5b2a_get_trial.py::test_the_description_is_the_draft_and_at_most_ninety_words`
- `tests/test_zz_mcp5b2a_get_trial.py::test_with_the_detail_switch_off_find_trials_keeps_mains_description`

### 6 tests (switches)

DESCRIPTION_CREDITS adds orphanet_statement to MCP disease answers only (DEF1, on purpose), and MCP lists 10 tools; AG3 says the MCP answer equals the .json route.

- `tests/test_mcp_server_ag3.py::test_every_disease_is_the_same_answer_as_its_json_route`
- `tests/test_mcp_server_ag3.py::test_streamable_http_is_stateless_and_answers_the_same`
- `tests/test_mcp_server_ag3.py::test_the_module_exposes_an_asgi_app_that_answers`
- `tests/test_mcp_server_ag3b.py::test_a_retired_id_of_moved_addresses_is_followed_as_the_address_does`
- `tests/test_mcp_server_ag3b.py::test_an_old_id_goes_to_its_page_as_the_disease_address_does_and_says_where_from`
- `tests/test_mcp_server_ag3b.py::test_every_tool_over_streamable_http_through_the_front_door_with_the_yamls_env`

### 5 tests (switches)

It expects the 6 MCP tools of its day; the live MCP service lists 10 (find_trials, get_trial, check_claim, show_protein_shape are on).

- `tests/test_agent_review_ag5h.py::test_saved_tool_list_is_what_the_real_server_lists`
- `tests/test_mcp_service_ag4.py::test_the_real_mcp_app_answers_on_both_names_and_lists_the_five_tools`
- `tests/test_zz_check1_claim.py::test_off_tools_list_and_descriptions_are_mains`
- `tests/test_zz_mcp2.py::test_the_sdk_client_sends_one_request_per_call`
- `tests/test_zz_mcpcount1_initialize.py::test_other_calls_write_no_session_line_and_tool_answers_are_unchanged`

### 5 tests (switches)

It pins tools/list and answers with MCP_SHAPE_IMAGE off; with all live switches on, they differ.

- `tests/test_mcp_shape_image_shape1.py::test_main_s_tools_and_schema_do_not_change_with_the_switch_on`
- `tests/test_mcp_shape_image_shape1.py::test_switch_off_is_main_byte_for_byte[data_json_off]`
- `tests/test_mcp_shape_image_shape1.py::test_switch_off_is_main_byte_for_byte[protein_pages_off]`
- `tests/test_mcp_shape_image_shape1.py::test_switch_on_does_nothing_without_get_protein_s_two_switches[data_json_off]`
- `tests/test_mcp_shape_image_shape1.py::test_switch_on_does_nothing_without_get_protein_s_two_switches[protein_pages_off]`

### 5 tests (hand lists)

It was written before a later hand list, so conftest blanks that list for it; LIVE1 loads every hand list, and the later list changes the answer it pins, as that list's ticket meant: APPROVAL_YEARS' list adds a first_approved line to the cards it pins.

- `tests/test_approvals_by_hand.py::test_a_medicine_on_the_corrections_list_for_this_disease_is_not_added`
- `tests/test_approvals_by_hand.py::test_methimazole_is_on_the_approved_list_of_graves_disease_a_to_z`
- `tests/test_approvals_by_hand.py::test_nothing_else_on_the_essential_tremor_page_changes`
- `tests/test_approvals_by_hand.py::test_nothing_else_on_the_graves_page_changes`
- `tests/test_approvals_by_hand.py::test_propranolol_is_the_approved_list_of_essential_tremor`

### 5 tests (switches)

Its fake _Pages has no _all(); with TRIALS_PAGE_ENABLED on the corrections page asks the pages file for listed diseases.

- `tests/test_zz_corr4a_pages.py::test_the_whole_congestive_heart_failure_page_shows_diovan_as_valsartan_source`
- `tests/test_zz_corr4a_pages.py::test_the_whole_myocardial_infarction_page_shows_lipitor_as_atorvastatin_source`
- `tests/test_zz_corr4c_pages.py::test_the_whole_dizziness_page_keeps_its_link`
- `tests/test_zz_corr4c_pages.py::test_the_whole_duodenal_ulcer_page_shows_omeprazoles_own_label`
- `tests/test_zz_corr4c_pages.py::test_the_whole_motion_sickness_page_shows_diphenhydramines_own_label`

### 5 tests (switches)

With every MCP switch on no tool refuses, and MCP_SHAPE_VIEW advertises resources (the MCP Apps view); MCP5c pins the switch-off state.

- `tests/test_zz_mcp5c_status.py::test_existing_tool_answers_stay_the_same_as_the_json_routes`
- `tests/test_zz_mcp5c_status.py::test_resources_are_not_advertised`
- `tests/test_zz_mcp5c_status.py::test_resources_list_is_not_a_method`
- `tests/test_zz_mcp5c_status.py::test_status_returns_the_listed_fields_with_no_arguments`
- `tests/test_zz_mcp5c_status.py::test_switched_off_names_the_tools_that_refuse`

### 4 tests (switches)

SITEMAP_ENABLED adds the Sitemap line to robots.txt and the sitemap index gains the live parts; this test pins the index with only the disease parts.

- `tests/test_sitemap_g6.py::test_on_serves_the_index_and_the_files[1]`
- `tests/test_sitemap_g6.py::test_on_serves_the_index_and_the_files[ON]`
- `tests/test_sitemap_g6.py::test_on_serves_the_index_and_the_files[Yes]`
- `tests/test_sitemap_g6.py::test_on_serves_the_index_and_the_files[true]`

### 4 tests (switches)

It opens old /?disease=<id> addresses; DISEASE_ADDRESS_REDIRECTS sends them for good to /disease/<slug> (not on this test's small site, so 404), and HOME_V3 changes the home's canonical and og lines.

- `tests/test_search_basics_3_50.py::test_canonical_of_a_disease_drops_tab_and_order`
- `tests/test_search_basics_3_50.py::test_every_tab_of_one_disease_has_the_same_canonical`
- `tests/test_search_basics_3_50.py::test_home_canonical`
- `tests/test_search_basics_3_50.py::test_og_title_is_unchanged_by_the_canonical`

### 4 tests (switches)

Its fake pages file has rows with no facts.disease; HOME_V3's 'For example' card reads breast cancer's real row (KeyError 'disease'). Real builds always carry facts.disease (the LIVE1 test opens the home).

- `tests/test_zz_trials1_page.py::test_home_card_is_the_fourth_row_and_computed`
- `tests/test_zz_trials1_page.py::test_home_card_never_shows_when_the_page_is_not_live`
- `tests/test_zz_trials1_page.py::test_setting_off_changes_nothing_on_other_pages`
- `tests/test_zz_trials1_page.py::test_setting_off_the_home_page_is_the_file`

### 3 tests (switches)

DESCRIPTION_CREDITS adds the Orphanet and NCIt source rows and other live switches add a small script; HP-6 pins its day's rows.

- `tests/test_guide_page_hp6.py::test_af3_e_each_source_row_names_its_licence_once_in_the_signed_words`
- `tests/test_guide_page_hp6.py::test_sources_rows_are_name_descriptor_and_small_type_with_main_8s_descriptors`
- `tests/test_guide_page_hp6.py::test_the_page_has_the_frame_of_every_server_page`

### 3 tests (switches)

NARROWER_HAND_LIST_ENABLED or a later hand list moves the card this test looks for.

- `tests/test_lbl1_labels.py::test_an_entry_for_every_page_follows_the_same_rule`
- `tests/test_lbl1_labels.py::test_the_bipolar_disorder_page_shows_the_note_on_its_own_main_list`
- `tests/test_lbl1_labels.py::test_the_json_row_of_a_card_carries_the_note_and_the_new_label`

### 3 tests (switches)

TRIALS_FAMILY_FIX and TRIALS_SYNONYMS add trials (In trials 81, not 79); P6 pins the old count.

- `tests/test_disease_page_p6.py::test_d2b_each_tab_reads_name_space_number_and_holds_a_name_part`
- `tests/test_disease_page_p6.py::test_the_fact_tiles_use_the_main_list`
- `tests/test_disease_page_p6.py::test_the_tab_numbers_are_todays`

### 3 tests (switches)

TRIALS_FAMILY_FIX/TRIALS_SYNONYMS change the In trials list that this test compares whole.

- `tests/test_broad_groups.py::test_lupus_psoriasis_and_copd_lose_the_listed_cards[MONDO_0005083-45]`
- `tests/test_broad_groups.py::test_the_put_back_helper_gives_the_page_without_the_list[MONDO_0005083]`
- `tests/test_broad_groups.py::test_the_put_back_helper_gives_the_page_without_the_list[MONDO_0009061]`

### 3 tests (switches)

The header also carries other live pieces (guide, departments), so it is not SRCH1's header alone and grows past SRCH1's 1 KB budget.

- `tests/test_search_srch1.py::test_the_boxes_words_are_hp4s_signed_words_and_the_form_goes_to_search`
- `tests/test_search_srch1.py::test_the_icon_keeps_its_place_after_guide_and_before_the_theme_button`
- `tests/test_search_srch1.py::test_the_page_weight_before_the_icon_is_tapped_grows_by_no_more_than_1_kb`

### 2 tests (switches)

CORRECTIONS_KEEP_TRIALS_ENABLED is live; the test checks the switch-off state against main.

- `tests/test_zz_corrtrial1_keep_trials.py::test_the_switch_name_is_corrections_keep_trials_enabled`
- `tests/test_zz_corrtrial1_keep_trials.py::test_with_the_switch_off_pages_match_main`

### 2 tests (switches)

DISEASE_ADDRESS_REDIRECTS sends /?disease=<id> to /disease/<slug>, so the front door's redirect ends at the clean address.

- `tests/test_front_door_3_71.py::test_example_run_app_goes_to_moonlightclues_com`
- `tests/test_front_door_3_71.py::test_head_is_redirected_too`

### 2 tests (switches)

GUIDE_PAGE_ENABLED sends /?guide=1 to /guide (302) and HOME_V3 changes the home this test pins as off.

- `tests/test_addresses_g1.py::test_setting_off_page_is_byte_for_byte_the_old_page`
- `tests/test_addresses_g1.py::test_the_home_page_and_guide_are_not_redirected`

### 2 tests (switches)

HOME_V3 draws the departments row as a card in 'Or browse', not as DOCTOR1h's home-row line.

- `tests/test_doctor_view_ways_in_doctor1h.py::test_on_the_row_is_second_with_a_counted_n`
- `tests/test_doctor_view_ways_in_doctor1h.py::test_the_home_diff_is_that_one_new_line_and_nothing_else`

### 2 tests (switches)

HOME_V3_ENABLED draws the new home (signed 13 Dec), so the old home's words, slots and markup this test reads are gone and GUIDE_PAGE moves the guide links to /guide.

- `tests/test_small_words.py::test_how_to_read_a_card_stays_as_it_is`
- `tests/test_small_words.py::test_the_line_near_the_search_box_has_the_new_words`

### 2 tests (switches)

HOME_V3_ENABLED draws the new home (signed 13 Dec), so the old home's words, slots and markup this test reads are gone; the medicines link is a home row now.

- `tests/test_ui1_medicine_ui.py::test_the_landing_page_links_to_the_medicines_only_with_the_switch_on`
- `tests/test_ui1_medicine_ui.py::test_with_the_switch_off_the_landing_page_is_byte_for_byte_the_file`

### 2 tests (switches)

HP-5 drops the index's own search form while ONE_SEARCH/HOME_V2 are on, and STRUCTURED_DATA adds a JSON-LD script.

- `tests/test_disease_index_ix1.py::test_each_page_has_the_skip_link_first_and_the_search_form`
- `tests/test_disease_index_ix1.py::test_index_pages_are_drawn_with_no_script_of_their_own`

### 2 tests (switches)

MCP_TRIAL_DETAIL adds 'For one trial's details, use moonlight_get_trial.' to find_trials, so the token line moves one sentence up (it is still there); and the list is 10 tools.

- `tests/test_zz_mcp5a_glama.py::test_each_description_is_at_most_100_words_and_names_a_sibling`
- `tests/test_zz_mcp5a_glama.py::test_titles_are_plain_longer_than_the_name_and_tools_list_serves_them`

### 2 tests (switches)

NARROWER_HAND_LIST_ENABLED moves a sickle cell card off the main list, so the card this test unpacks is not there.

- `tests/test_withdrawal_region_3_19.py::test_sickle_cell_cards_show_the_exact_sentences`
- `tests/test_withdrawal_region_3_19.py::test_sickle_cell_only_the_grey_lines_change`

### 2 tests (switches)

TRIALS_FAMILY_FIX/TRIALS_SYNONYMS change the pinned trial numbers.

- `tests/test_pages_p4.py::test_the_one_known_difference_is_a_medicine_the_copy_does_not_hold`
- `tests/test_pages_p4.py::test_the_pinned_numbers_of_the_ticket_diseases`

### 2 tests (switches)

It pins the Barth page with TRIALS_SYNONYMS off; with the live switches on, the page differs on purpose.

- `tests/test_zz_trialsyn1_barth.py::test_the_switch_off_barth_page_matches_main`
- `tests/test_zz_trialsyn1_barth.py::test_the_switch_on_barth_page_stays_the_same`

### 2 tests (hand lists)

It was written before a later hand list, so conftest blanks that list for it; LIVE1 loads every hand list, and the later list changes the answer it pins, as that list's ticket meant: APPROVAL_YEARS' list adds a first_approved line to the cards it pins; the wrong_approvals_box key it reads moved.

- `tests/test_approvals_batch.py::test_daratumumab_is_on_the_approved_list_of_al_amyloidosis_a_to_z_and_nowhere_else`
- `tests/test_approvals_batch.py::test_the_whole_page_is_as_it_was_before_the_entry`

### 2 tests (hand lists)

It was written before a later hand list, so conftest blanks that list for it; LIVE1 loads every hand list, and the later list changes the answer it pins, as that list's ticket meant: a later hand list (deuterated forms or salt parents) moves tetrabenazine on essential tremor, so the card the test looks up is not where it was.

- `tests/test_source_overrides.py::test_tetrabenazine_on_essential_tremor_opens_xenazine`
- `tests/test_source_overrides.py::test_the_essential_tremor_page_opens_xenazine_in_the_wider_box`

### 2 tests (hand lists)

It was written before a later hand list, so conftest blanks that list for it; LIVE1 loads every hand list, and the later list changes the answer it pins, as that list's ticket meant: later correction lists add red warnings to cards this batch left alone.

- `tests/test_red_warning_batch.py::test_each_new_card_shows_the_red_words_and_sits_in_the_folded_box[Dexamethasone Phosphoric Acid MONDO_0004247]`
- `tests/test_red_warning_batch.py::test_the_cards_left_alone_on_those_pages_show_no_new_red_words[MONDO_0005068]`

### 1 test (switches)

ADD3 adds the shape and claim prompts (copy-prompt-7 and -8) while MCP_SHAPE_* and MCP_CLAIM_CHECK_ENABLED are on.

- `tests/test_add_privacy_ag7b.py::test_umami_counts_each_copy_button_by_name_never_text`

### 1 test (switches)

DOCTOR_ALERTS_ENABLED adds the signed Alerts section to the privacy page.

- `tests/test_terms1.py::test_section_order`

### 1 test (switches)

GUIDE_PAGE_ENABLED and HOME_V3 replace the home's two in-page guide links.

- `tests/test_condensed_guide.py::test_the_two_links_still_open_the_guide_at_the_right_place`

### 1 test (switches)

HOME_V2/V3 give the home the newer heading ('explorer of diseases, medicines and proteins'); T0 pins the old tagline.

- `tests/test_tagline_t0.py::test_the_page_a_reader_opens_shows_that_tagline`

### 1 test (switches)

ONE_SEARCH and HOME_V2 take the index's own search box away for the header's search (HP-5).

- `tests/test_medicine_pages_med3.py::test_the_index_is_the_disease_index_with_medicines`

### 1 test (switches)

STRUCTURED_DATA_ENABLED adds JSON-LD to every page; MED3's test expects none.

- `tests/test_medicine_pages_med3.py::test_structured_data_names_the_medicine_its_forms_and_its_chembl_code_only`

### 1 test (switches)

TRIALS_FAMILY_FIX/TRIALS_SYNONYMS add one trial to cystic fibrosis (479, not 478).

- `tests/test_one_source_g17.py::test_cystic_fibrosis_says_478_in_trials`

### 1 test (switches)

It bans the word 'recruiting' in pages.sqlite; a later switch stores trial cards with Open Targets' status text ('Running, not recruiting'), not the live recruiting panel P4 meant.

- `tests/test_pages_p4.py::test_no_new_clue_no_clue_count_and_no_points_are_stored`

### 1 test (switches)

It checks STRUCTURED_DATA off is byte-identical; the switch is live.

- `tests/test_structured_data_g13.py::test_off_by_default_and_off_is_byte_identical`

### 1 test (switches)

It checks the home with every switch off against the file; LIVE1 keeps the live switches on.

- `tests/test_header_footer_hp1.py::test_with_every_switch_off_the_home_page_is_the_file_with_the_footers_facts`

### 1 test (switches)

It compares Cushing's page with answers saved with the switches off.

- `tests/test_ot_copy_p3.py::test_cushing_page_from_the_copy_equals_the_saved_live_answers`

### 1 test (switches and hand lists together)

It compares two home pages fetched a moment apart; with HOME_V3 and HOME_SKY on, the moon is drawn at each request, so the pages can differ by more than the preview script (it passed in one of three runs).

- `tests/test_preview_prv1.py::test_on_home_page_loses_umami_and_gets_the_footer_word`

### 1 test (switches and hand lists together)

It turns AGENTS_PAGE_ENABLED off after /corrections was drawn with it on; the corrections page is drawn once at start, so its footer keeps the /add line. The live site never changes a switch while running.

- `tests/test_human1.py::test_agents_off_no_page_links_add_or_shows_the_footer_ai_line`

### 1 test (switches)

It turns ONE_SEARCH off but other live switches (HOME_V2/V3, header search) still link /search.

- `tests/test_one_search_hp3.py::test_switch_off_search_is_a_404_and_nothing_else_changes`

### 1 test (hand lists)

It was written before a later hand list, so conftest blanks that list for it; LIVE1 loads every hand list, and the later list changes the answer it pins, as that list's ticket meant: a later hand list marks testosterone forms under prostate cancer as pushing the wrong way; the 25 Nov sheet left them alone in Being studied. Worth a glance that the later list meant to override it.

- `tests/test_sheet_25_nov_lists.py::test_prostate_testosterones_in_being_studied_are_untouched`

### 1 test (hand lists)

It was written before a later hand list, so conftest blanks that list for it; LIVE1 loads every hand list, and the later list changes the answer it pins, as that list's ticket meant: later correction lists add red warnings under more diseases than the first three.

- `tests/test_first_corrections.py::test_example_2_the_real_file_warns_under_the_three_diseases_only`

### 1 test (switches)

The MCP disease answer carries DEF1's orphanet_statement; the test compares it with the .json route.

- `tests/test_mcp_paging_ag3d.py::test_a_section_cut_short_says_shown_n_of_total_with_next_cursor_and_the_cut_short_line`

### 1 test (switches)

The new home (HOME_V3) does not print llms.txt's three numbers; LLM1 compared them with the old home.

- `tests/test_llms_txt_llm1.py::test_llms_txt_and_the_home_page_give_the_same_three_numbers`

### 1 test (switches)

The new home links to the code on GitHub (an <a> link); the test means no outside font, script or stylesheet.

- `tests/test_umami.py::test_nothing_else_comes_from_outside`

### 1 test (switches)

The shared header changed with the live search and guide switches.

- `tests/test_corrections_page_2_66.py::test_the_header_is_the_home_pages_with_the_wordmark_linking_home`
