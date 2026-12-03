-- CQ-01 (owner: Mehmet, FR-09/FR-04): estimated monthly recurring spend per category
-- of ONE user, active subscriptions only. Amounts are never mixed across currencies.
-- Parameters: %(user_id)s
SELECT c.category_id,
       c.name AS category,
       s.currency,
       COUNT(*) AS subscription_count,
       SUM(CASE s.billing_interval
               WHEN 'weekly'    THEN s.price * 52 / 12
               WHEN 'monthly'   THEN s.price
               WHEN 'quarterly' THEN s.price / 3
               WHEN 'yearly'    THEN s.price / 12
           END) AS monthly_total
FROM Subscriptions s
JOIN Categories c ON c.category_id = s.category_id
WHERE s.user_id = %(user_id)s
  AND s.status = 'active'
GROUP BY c.category_id, c.name, s.currency
ORDER BY s.currency, monthly_total DESC;
