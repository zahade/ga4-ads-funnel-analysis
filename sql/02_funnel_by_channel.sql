-- Funnel by acquisition channel (first-touch medium of the user)
SELECT
  traffic_source.medium          AS channel,
  event_name,
  COUNT(DISTINCT user_pseudo_id) AS users
FROM `bigquery-public-data.ga4_obfuscated_sample_ecommerce.events_*`
WHERE _TABLE_SUFFIX BETWEEN '20201101' AND '20210131'
  AND event_name IN ('session_start','view_item','add_to_cart','begin_checkout','purchase')
GROUP BY channel, event_name
