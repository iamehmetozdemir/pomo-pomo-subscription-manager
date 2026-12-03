-- CQ-07 (owner: Ahmet, FR-10/FR-06): ACTIVE subscriptions of ONE user that were not reviewed
-- for N days and have no paid payment in the last M days.
-- Parameters: %(user_id)s, %(review_days)s, %(paid_days)s
SELECT s.subscription_id,
       COALESCE(s.custom_name, pr.name || ' ' || p.plan_name) AS subscription_name,
       pr.name AS provider,
       s.price,
       s.currency,
       s.last_reviewed_at,
       (SELECT MAX(ph.paid_at)
        FROM PaymentHistory ph
        WHERE ph.subscription_id = s.subscription_id
          AND ph.status = 'paid') AS last_paid_at
FROM Subscriptions s
JOIN Plans p      ON p.plan_id = s.plan_id
JOIN Providers pr ON pr.provider_id = p.provider_id
WHERE s.user_id = %(user_id)s
  AND s.status = 'active'
  AND s.last_reviewed_at < now() - make_interval(days => %(review_days)s)
  AND NOT EXISTS (SELECT 1
                  FROM PaymentHistory ph
                  WHERE ph.subscription_id = s.subscription_id
                    AND ph.status = 'paid'
                    AND ph.paid_at >= now() - make_interval(days => %(paid_days)s))
ORDER BY s.last_reviewed_at;
