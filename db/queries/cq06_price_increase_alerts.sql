-- CQ-06 (owner: Eren, FR-07/FR-08): price increases of ONE user's subscriptions that also have
-- at least one pending reminder in the next seven days.
-- The CASE guards make the CAST run only on 'price' rows (old/new values of other change
-- types are text such as 'active'); NULLIF avoids a division by zero for free plans.
-- Parameters: %(user_id)s
SELECT s.subscription_id,
       COALESCE(s.custom_name, pr.name || ' ' || p.plan_name) AS subscription_name,
       s.currency,
       sc.changed_at,
       CAST(sc.old_value AS NUMERIC) AS old_price,
       CAST(sc.new_value AS NUMERIC) AS new_price,
       ROUND(100.0 * (CAST(sc.new_value AS NUMERIC) - CAST(sc.old_value AS NUMERIC))
             / NULLIF(CAST(sc.old_value AS NUMERIC), 0), 1) AS increase_pct,
       (SELECT MIN(r.remind_at)
        FROM Reminders r
        WHERE r.subscription_id = s.subscription_id
          AND r.status = 'pending'
          AND r.remind_at BETWEEN now() AND now() + interval '7 days') AS next_reminder_at
FROM SubscriptionChanges sc
JOIN Subscriptions s ON s.subscription_id = sc.subscription_id
JOIN Plans p         ON p.plan_id = s.plan_id
JOIN Providers pr    ON pr.provider_id = p.provider_id
WHERE s.user_id = %(user_id)s
  AND sc.change_type = 'price'
  AND (CASE WHEN sc.change_type = 'price' THEN CAST(sc.new_value AS NUMERIC) END)
    > (CASE WHEN sc.change_type = 'price' THEN CAST(sc.old_value AS NUMERIC) END)
  AND EXISTS (SELECT 1
              FROM Reminders r
              WHERE r.subscription_id = s.subscription_id
                AND r.status = 'pending'
                AND r.remind_at BETWEEN now() AND now() + interval '7 days')
ORDER BY next_reminder_at, increase_pct DESC;
