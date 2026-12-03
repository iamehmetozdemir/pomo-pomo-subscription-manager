-- CQ-03 (owner: Ahmet, FR-10/FR-03): providers/plans with the highest estimated monthly
-- cost over all active subscriptions. Runs for ONE currency at a time, so amounts in
-- different currencies are never added or ranked together. Aggregates only (no user data).
-- Parameters: %(currency)s, %(limit)s
SELECT pr.name AS provider,
       p.plan_name,
       s.currency,
       COUNT(*) AS subscriber_count,
       SUM(CASE s.billing_interval
               WHEN 'weekly'    THEN s.price * 52 / 12
               WHEN 'monthly'   THEN s.price
               WHEN 'quarterly' THEN s.price / 3
               WHEN 'yearly'    THEN s.price / 12
           END) AS total_monthly_cost,
       ROUND(AVG(CASE s.billing_interval
               WHEN 'weekly'    THEN s.price * 52 / 12
               WHEN 'monthly'   THEN s.price
               WHEN 'quarterly' THEN s.price / 3
               WHEN 'yearly'    THEN s.price / 12
           END), 2) AS avg_monthly_cost
FROM Providers pr
JOIN Plans p          ON p.provider_id = pr.provider_id
JOIN Subscriptions s  ON s.plan_id = p.plan_id
WHERE s.status = 'active'
  AND s.currency = %(currency)s
GROUP BY pr.provider_id, pr.name, p.plan_id, p.plan_name, s.currency
HAVING COUNT(*) >= 2
ORDER BY total_monthly_cost DESC
LIMIT %(limit)s;
