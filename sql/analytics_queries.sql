-- ImpactLens analytics queries. The API loads these by "name:" header, so this
-- file is the single source of truth. Every filter is optional (NULL = all).
-- To try one in psql, first run:  \set campaign_id NULL   \set region NULL ...

-- name: monthly_trends
SELECT e.month,
       p.is_participant,
       COUNT(e.consumption_kwh)                AS readings,
       AVG(e.consumption_kwh)::float8          AS avg_kwh,
       percentile_cont(0.5) WITHIN GROUP (ORDER BY e.consumption_kwh)::float8 AS median_kwh
FROM energy_consumption e
JOIN campaign_participants p USING (customer_id)
JOIN customers c USING (customer_id)
WHERE (CAST(:campaign_id AS text) IS NULL OR p.campaign_id = :campaign_id)
  AND (CAST(:region AS text) IS NULL OR c.region = :region)
  AND (CAST(:customer_segment AS text) IS NULL OR c.customer_segment = :customer_segment)
GROUP BY e.month, p.is_participant
ORDER BY e.month, p.is_participant;

-- name: segmentation_summary
SELECT s.segment_label,
       COUNT(*)                               AS customers,
       AVG(s.avg_consumption)::float8         AS avg_consumption_kwh,
       AVG(s.variability)::float8             AS avg_variability,
       AVG(c.household_size)::float8          AS avg_household_size,
       AVG(s.historical_usage)::float8        AS avg_historical_kwh,
       AVG(s.campaign_response_pct) FILTER (WHERE p.is_participant)::float8 AS avg_response_pct,
       COUNT(*) FILTER (WHERE p.is_participant) AS participants
FROM customer_segments s
JOIN customers c USING (customer_id)
JOIN campaign_participants p USING (customer_id)
WHERE (CAST(:campaign_id AS text) IS NULL OR p.campaign_id = :campaign_id)
  AND (CAST(:region AS text) IS NULL OR c.region = :region)
  AND (CAST(:customer_segment AS text) IS NULL OR c.customer_segment = :customer_segment)
GROUP BY s.segment_label
ORDER BY avg_consumption_kwh;

-- name: participation_statistics
SELECT k.campaign_id, k.campaign_name, k.campaign_type, k.description, k.start_date,
       COUNT(c.customer_id)                                       AS cohort_size,
       COUNT(c.customer_id) FILTER (WHERE p.is_participant)       AS participants,
       COUNT(c.customer_id) FILTER (WHERE NOT p.is_participant)   AS controls,
       COALESCE(100.0 * COUNT(c.customer_id) FILTER (WHERE p.is_participant)
                / NULLIF(COUNT(c.customer_id), 0), 0)::float8     AS participation_rate_pct
FROM campaigns k
LEFT JOIN (campaign_participants p JOIN customers c USING (customer_id))
       ON p.campaign_id = k.campaign_id
      AND (CAST(:region AS text) IS NULL OR c.region = :region)
      AND (CAST(:customer_segment AS text) IS NULL OR c.customer_segment = :customer_segment)
GROUP BY k.campaign_id
ORDER BY k.campaign_id;

-- name: before_after_comparison
WITH per_customer AS (
    SELECT p.campaign_id, p.is_participant, e.customer_id,
           AVG(e.consumption_kwh) FILTER (WHERE e.month <  k.start_date) AS pre_kwh,
           AVG(e.consumption_kwh) FILTER (WHERE e.month >= k.start_date) AS post_kwh,
           COUNT(e.consumption_kwh) FILTER (WHERE e.month <  k.start_date) AS n_pre,
           COUNT(e.consumption_kwh) FILTER (WHERE e.month >= k.start_date) AS n_post
    FROM energy_consumption e
    JOIN campaign_participants p USING (customer_id)
    JOIN campaigns k USING (campaign_id)
    GROUP BY p.campaign_id, p.is_participant, e.customer_id
)
SELECT campaign_id, is_participant, COUNT(*) AS customers,
       AVG(pre_kwh)::float8 AS avg_pre_kwh,
       AVG(post_kwh)::float8 AS avg_post_kwh,
       (AVG(pre_kwh) - AVG(post_kwh))::float8 AS raw_saving_kwh
FROM per_customer
WHERE n_pre >= 2 AND n_post >= 2
GROUP BY campaign_id, is_participant
ORDER BY campaign_id, is_participant;

-- name: campaign_performance_report
SELECT DISTINCT ON (r.campaign_id)
       r.campaign_id, k.campaign_name, r.n_treatment, r.n_control,
       r.savings_kwh, r.savings_pct, r.ci_low_kwh, r.ci_high_kwh,
       r.p_value_adjusted, r.total_savings_kwh, r.verdict, r.computed_at
FROM campaign_evaluation_results r
JOIN campaigns k USING (campaign_id)
ORDER BY r.campaign_id, r.computed_at DESC, r.id DESC;
