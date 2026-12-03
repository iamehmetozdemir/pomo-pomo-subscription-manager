-- CQ-02 (owner: Mehmet, FR-09/FR-08): active subscriptions of ONE user that renew in the
-- next N days, with a flag that tells whether a pending reminder exists.
-- Parameters: %(user_id)s, %(days)s
SELECT s.subscription_id,
       COALESCE(s.custom_name, pr.name || ' ' || p.plan_name) AS subscription_name,
       pr.name AS provider,
       p.plan_name,
       s.price,
       s.currency,
       s.next_renewal_date,
       EXISTS (SELECT 1
               FROM Reminders r
               WHERE r.subscription_id = s.subscription_id
                 AND r.status = 'pending') AS has_pending_reminder
FROM Subscriptions s
JOIN Plans p      ON p.plan_id = s.plan_id
JOIN Providers pr ON pr.provider_id = p.provider_id
WHERE s.user_id = %(user_id)s
  AND s.status = 'active'
  AND s.next_renewal_date BETWEEN CURRENT_DATE AND CURRENT_DATE + %(days)s
ORDER BY s.next_renewal_date, subscription_name;
