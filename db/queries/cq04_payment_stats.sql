-- CQ-04 (owner: Fehmi, FR-06): paid total and failure rate of ONE user's payments,
-- per DUE month and currency (a payment counts for the month in which it was due).
-- Parameters: %(user_id)s, %(months)s
SELECT date_trunc('month', ph.due_at)::date AS due_month,
       ph.currency,
       COUNT(*) AS payment_count,
       COALESCE(SUM(ph.amount) FILTER (WHERE ph.status = 'paid'), 0) AS paid_total,
       ROUND(100.0 * COUNT(*) FILTER (WHERE ph.status = 'failed') / COUNT(*), 1) AS failure_rate_pct
FROM PaymentHistory ph
JOIN Subscriptions s ON s.subscription_id = ph.subscription_id
WHERE s.user_id = %(user_id)s
GROUP BY date_trunc('month', ph.due_at), ph.currency
ORDER BY due_month DESC, ph.currency
LIMIT %(months)s;
