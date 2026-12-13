# Test report

Run on 12 December 2026 against a freshly unzipped copy of the project.

**Environment:** Linux x86_64 (Ubuntu 24.04), Python 3.13 (suite also run on 3.12), PostgreSQL 16, Node 22.

**Also run:** `pytest` on a MacBook Air (Apple Silicon, Python 3.13.15): 96 passed.

## Results
| Check | Result |
|---|---|
| Python compile (`compileall backend`) | OK |
| `pytest` with PostgreSQL | **96 passed**, 0 failed, 0 skipped (Python 3.13; 96 passed on 3.12 too) |
| `pytest` with database unreachable | 47 passed, 49 skipped (database and API tests skip as designed) |
| `init_db.py`, `psql -f sql/schema.sql` | OK |
| `analytics_queries.sql` run through `psql` | OK |
| `generate_data.py` rerun | CSVs byte-identical to the shipped files |
| `load_data.py` | 5,000 customers, 5 campaigns, 59,535 rows |
| `npm ci` and `npm run build` | OK, `npm audit` reported 0 vulnerabilities |
| Vite dev server and API proxy | OK |
| Browser end-to-end (Playwright, Chromium, production preview) | 23 checks passed |
| Python dependencies for macOS arm64 | Binary wheels resolve for 3.12 and 3.13 (downloaded, not installed) |

| Test file | Tests |
|---|---|
| test_api.py | 38 |
| test_calculations.py | 14 |
| test_statistics.py | 13 |
| test_database.py | 12 |
| test_segmentation.py | 8 |
| test_data_generation.py | 7 |
| test_ranking_insights.py | 4 |
| **Total** | **96** |

## Analytics verification
* Hand-computed DiD cases, including opposite-sign and adverse cases.
* DiD equals the interaction coefficient of a separately solved least-squares regression.
* Welch p-value and confidence interval match SciPy.
* Estimates fall in the expected range of the generator's planted effects.
* A separate pure-SQL DiD matched the API for all five campaigns (within 0.000001 kWh).

## Browser checks (done once with a throwaway script, not part of the repository)
All five pages render without errors or console warnings; region filter changes totals and persists
across pages; campaign selection, both "Run" buttons and report download work; no horizontal page
scroll at 390 px width; an error message appears when the API is unreachable.

## Not tested
* **A clean-machine macOS setup.** The Homebrew installation steps were not tested from scratch.
* Safari and Firefox.
* Rendering of the Swagger UI (`/docs` returns 200; its script comes from a CDN).
* Load, concurrency and security testing.
* There are no automated frontend unit tests.

To verify on your Mac: follow README steps 1 to 12. `pytest` should report 96 passed with nothing skipped.

## Pytest output
```
============================= test session starts ==============================
platform linux -- Python 3.13.18, pytest-9.2.0, pluggy-1.7.0 -- ImpactLens/.venv/bin/python3.13
rootdir: ImpactLens
configfile: pytest.ini
testpaths: backend/tests
plugins: anyio-4.16.0
collecting ... collected 96 items

backend/tests/test_api.py::test_get_endpoints_succeed[/health] PASSED    [  1%]
backend/tests/test_api.py::test_get_endpoints_succeed[/api/customers] PASSED [  2%]
backend/tests/test_api.py::test_get_endpoints_succeed[/api/campaigns] PASSED [  3%]
backend/tests/test_api.py::test_get_endpoints_succeed[/api/filters] PASSED [  4%]
backend/tests/test_api.py::test_get_endpoints_succeed[/api/campaigns/CMP01/evaluation] PASSED [  5%]
backend/tests/test_api.py::test_get_endpoints_succeed[/api/campaigns/CMP01/comparison] PASSED [  6%]
backend/tests/test_api.py::test_get_endpoints_succeed[/api/analytics/overview] PASSED [  7%]
backend/tests/test_api.py::test_get_endpoints_succeed[/api/analytics/monthly-trends] PASSED [  8%]
backend/tests/test_api.py::test_get_endpoints_succeed[/api/analytics/customer-segments] PASSED [  9%]
backend/tests/test_api.py::test_get_endpoints_succeed[/api/analytics/campaign-ranking] PASSED [ 10%]
backend/tests/test_api.py::test_get_endpoints_succeed[/api/analytics/insights] PASSED [ 11%]
backend/tests/test_api.py::test_get_endpoints_succeed[/api/reports/campaign/CMP01] PASSED [ 12%]
backend/tests/test_api.py::test_get_endpoints_succeed[/docs] PASSED      [ 13%]
backend/tests/test_api.py::test_get_endpoints_succeed[/openapi.json] PASSED [ 14%]
backend/tests/test_api.py::test_overview_is_consistent PASSED            [ 15%]
backend/tests/test_api.py::test_filters_narrow_results PASSED            [ 16%]
backend/tests/test_api.py::test_pagination PASSED                        [ 17%]
backend/tests/test_api.py::test_comparison_did_matches_groups PASSED     [ 18%]
backend/tests/test_api.py::test_unknown_campaign_is_404[/api/campaigns/NOPE/evaluation] PASSED [ 19%]
backend/tests/test_api.py::test_unknown_campaign_is_404[/api/campaigns/NOPE/comparison] PASSED [ 20%]
backend/tests/test_api.py::test_unknown_campaign_is_404[/api/reports/campaign/NOPE] PASSED [ 21%]
backend/tests/test_api.py::test_unknown_campaign_is_404[/api/analytics/overview?campaign_id=NOPE] PASSED [ 22%]
backend/tests/test_api.py::test_unknown_campaign_is_404[/api/analytics/monthly-trends?campaign_id=NOPE] PASSED [ 23%]
backend/tests/test_api.py::test_unknown_campaign_is_404[/api/analytics/campaign-ranking?campaign_id=NOPE] PASSED [ 25%]
backend/tests/test_api.py::test_invalid_input_is_422[/api/customers?page=0] PASSED [ 26%]
backend/tests/test_api.py::test_invalid_input_is_422[/api/customers?page_size=1000] PASSED [ 27%]
backend/tests/test_api.py::test_invalid_input_is_422[/api/customers?participant=maybe] PASSED [ 28%]
backend/tests/test_api.py::test_invalid_input_is_422[/api/analytics/overview?region=Atlantis] PASSED [ 29%]
backend/tests/test_api.py::test_invalid_input_is_422[/api/campaigns?customer_segment=Robots] PASSED [ 30%]
backend/tests/test_api.py::test_invalid_input_is_422[/api/reports/campaign/CMP01?format=pdf] PASSED [ 31%]
backend/tests/test_api.py::test_invalid_segmentation_body[body0] PASSED  [ 32%]
backend/tests/test_api.py::test_invalid_segmentation_body[body1] PASSED  [ 33%]
backend/tests/test_api.py::test_invalid_segmentation_body[body2] PASSED  [ 34%]
backend/tests/test_api.py::test_invalid_segmentation_body[body3] PASSED  [ 35%]
backend/tests/test_api.py::test_run_segmentation_and_read_back PASSED    [ 36%]
backend/tests/test_api.py::test_run_evaluation_persists PASSED           [ 37%]
backend/tests/test_api.py::test_markdown_report_download PASSED          [ 38%]
backend/tests/test_api.py::test_database_down_returns_503 PASSED         [ 39%]
backend/tests/test_calculations.py::test_absolute_and_percentage_savings PASSED [ 40%]
backend/tests/test_calculations.py::test_percentage_savings_undefined[0-10] PASSED [ 41%]
backend/tests/test_calculations.py::test_percentage_savings_undefined[-5-1] PASSED [ 42%]
backend/tests/test_calculations.py::test_percentage_savings_undefined[None-1] PASSED [ 43%]
backend/tests/test_calculations.py::test_percentage_savings_undefined[10-None] PASSED [ 44%]
backend/tests/test_calculations.py::test_did_known_values[args0--50] PASSED [ 45%]
backend/tests/test_calculations.py::test_did_known_values[args1--40] PASSED [ 46%]
backend/tests/test_calculations.py::test_did_known_values[args2-30] PASSED [ 47%]
backend/tests/test_calculations.py::test_did_known_values[args3-0] PASSED [ 48%]
backend/tests/test_calculations.py::test_evaluate_known_cohort PASSED    [ 50%]
backend/tests/test_calculations.py::test_did_matches_independent_regression PASSED [ 51%]
backend/tests/test_calculations.py::test_estimates_recover_planted_effects PASSED [ 52%]
backend/tests/test_calculations.py::test_periods_split_on_start_date_and_skip_missing PASSED [ 53%]
backend/tests/test_calculations.py::test_empty_control_group_gives_no_estimate PASSED [ 54%]
backend/tests/test_data_generation.py::test_reproducible_with_fixed_seed PASSED [ 55%]
backend/tests/test_data_generation.py::test_different_seed_changes_data PASSED [ 56%]
backend/tests/test_data_generation.py::test_full_size_shape_and_columns PASSED [ 57%]
backend/tests/test_data_generation.py::test_every_campaign_has_treatment_and_control PASSED [ 58%]
backend/tests/test_data_generation.py::test_missing_data_present_but_limited PASSED [ 59%]
backend/tests/test_data_generation.py::test_true_effects_are_not_exposed PASSED [ 60%]
backend/tests/test_data_generation.py::test_too_few_customers_rejected PASSED [ 61%]
backend/tests/test_database.py::test_tables_match_orm_models PASSED      [ 62%]
backend/tests/test_database.py::test_load_counts PASSED                  [ 63%]
backend/tests/test_database.py::test_constraints_reject_bad_rows[INSERT INTO customers VALUES ('Z1','a','b','c',0)] PASSED [ 64%]
backend/tests/test_database.py::test_constraints_reject_bad_rows[sql1] PASSED [ 65%]
backend/tests/test_database.py::test_constraints_reject_bad_rows[INSERT INTO energy_consumption (customer_id, month) VALUES ('NOBODY','2030-01-01')] PASSED [ 66%]
backend/tests/test_database.py::test_constraints_reject_bad_rows[INSERT INTO energy_consumption (customer_id, month) VALUES ('C00001','2030-01-15')] PASSED [ 67%]
backend/tests/test_database.py::test_constraints_reject_bad_rows[sql4] PASSED [ 68%]
backend/tests/test_database.py::test_constraints_reject_bad_rows[UPDATE campaign_participants SET is_participant = NOT is_participant] PASSED [ 69%]
backend/tests/test_database.py::test_every_named_query_runs PASSED       [ 70%]
backend/tests/test_database.py::test_sql_before_after_agrees_with_pandas PASSED [ 71%]
backend/tests/test_database.py::test_filters_are_bound_parameters PASSED [ 72%]
backend/tests/test_database.py::test_loader_requires_files PASSED        [ 73%]
backend/tests/test_ranking_insights.py::test_noisy_large_percentage_does_not_win PASSED [ 75%]
backend/tests/test_ranking_insights.py::test_empty_ranking_and_insights PASSED [ 76%]
backend/tests/test_ranking_insights.py::test_overlapping_segments_are_not_declared_a_clear_winner PASSED [ 77%]
backend/tests/test_ranking_insights.py::test_insights_use_supplied_numbers PASSED [ 78%]
backend/tests/test_segmentation.py::test_features_complete_and_controls_have_no_response PASSED [ 79%]
backend/tests/test_segmentation.py::test_every_customer_gets_one_descriptive_label PASSED [ 80%]
backend/tests/test_segmentation.py::test_segmentation_is_reproducible PASSED [ 81%]
backend/tests/test_segmentation.py::test_labels_follow_characteristics_not_cluster_numbers PASSED [ 82%]
backend/tests/test_segmentation.py::test_near_identical_usage_is_not_called_low_and_moderate PASSED [ 83%]
backend/tests/test_segmentation.py::test_invalid_cluster_count[1] PASSED [ 84%]
backend/tests/test_segmentation.py::test_invalid_cluster_count[9] PASSED [ 85%]
backend/tests/test_segmentation.py::test_too_few_customers PASSED        [ 86%]
backend/tests/test_statistics.py::test_describe_known_values PASSED      [ 87%]
backend/tests/test_statistics.py::test_describe_small_samples[values0] PASSED [ 88%]
backend/tests/test_statistics.py::test_describe_small_samples[values1] PASSED [ 89%]
backend/tests/test_statistics.py::test_describe_small_samples[values2] PASSED [ 90%]
backend/tests/test_statistics.py::test_welch_matches_scipy PASSED        [ 91%]
backend/tests/test_statistics.py::test_paired_tests_detect_shift PASSED  [ 92%]
backend/tests/test_statistics.py::test_identical_values_do_not_crash PASSED [ 93%]
backend/tests/test_statistics.py::test_holm_adjustment PASSED            [ 94%]
backend/tests/test_statistics.py::test_significant_is_not_the_same_as_practical PASSED [ 95%]
backend/tests/test_statistics.py::test_adverse_verdict PASSED            [ 96%]
backend/tests/test_statistics.py::test_parallel_trend_check PASSED       [ 97%]
backend/tests/test_statistics.py::test_segment_effects_flag_small_groups PASSED [ 98%]
backend/tests/test_statistics.py::test_pooled_segments_are_positive_overall PASSED [100%]

============================== 96 passed in 2.96s ==============================
```
