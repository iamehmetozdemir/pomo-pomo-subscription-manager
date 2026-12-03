-- CQ-05 (owner: Sait, FR-11, admin only): users whose ACTIVE monthly commitment is above the
-- average per-user commitment in the same currency. Aggregates only, no private records.
-- Parameters: %(currency)s, %(limit)s
SELECT u.user_id,
       u.email,
       up.display_name,
       COUNT(*) AS active_subscriptions,
       SUM(CASE s.billing_interval
               WHEN 'weekly'    THEN s.price * 52 / 12
               WHEN 'monthly'   THEN s.price
               WHEN 'quarterly' THEN s.price / 3
               WHEN 'yearly'    THEN s.price / 12
           END) AS monthly_total
FROM Users u
JOIN UserProfiles up ON up.user_id = u.user_id
JOIN Subscriptions s ON s.user_id = u.user_id
WHERE s.status = 'active'
  AND s.currency = %(currency)s
GROUP BY u.user_id, u.email, up.display_name
HAVING SUM(CASE s.billing_interval
               WHEN 'weekly'    THEN s.price * 52 / 12
               WHEN 'monthly'   THEN s.price
               WHEN 'quarterly' THEN s.price / 3
               WHEN 'yearly'    THEN s.price / 12
           END)
       > (SELECT AVG(per_user.total)
          FROM (SELECT SUM(CASE s2.billing_interval
                               WHEN 'weekly'    THEN s2.price * 52 / 12
                               WHEN 'monthly'   THEN s2.price
                               WHEN 'quarterly' THEN s2.price / 3
                               WHEN 'yearly'    THEN s2.price / 12
                           END) AS total
                FROM Subscriptions s2
                WHERE s2.status = 'active'
                  AND s2.currency = %(currency)s
                GROUP BY s2.user_id) AS per_user)
ORDER BY monthly_total DESC
LIMIT %(limit)s;
