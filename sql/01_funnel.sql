-- Overall e-commerce funnel: unique users reaching each stage (Nov 2020 - Jan 2021)
SELECT
  event_name,
  COUNT(DISTINCT user_pseudo_id) AS users,
  COUNT(*)                       AS events
FROM `bigquery-public-data.ga4_obfuscated_sample_ecommerce.events_*`
WHERE _TABLE_SUFFIX BETWEEN '20201101' AND '20210131'
  AND event_name IN ('session_start','view_item','add_to_cart','begin_checkout','purchase')
GROUP BY event_name
