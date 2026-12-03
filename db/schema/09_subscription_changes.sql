-- SubscriptionChanges: audit trail of plan, price and status changes (owner: Eren)
-- Rows are never updated. Only erroneous entries may be deleted.
CREATE TABLE SubscriptionChanges (
    change_id       INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    subscription_id INTEGER NOT NULL REFERENCES Subscriptions(subscription_id) ON DELETE CASCADE,
    changed_at      TIMESTAMPTZ NOT NULL DEFAULT now(),
    change_type     VARCHAR(10) NOT NULL CHECK (change_type IN ('plan', 'price', 'status')),
    old_value       VARCHAR(100) NOT NULL,
    new_value       VARCHAR(100) NOT NULL,
    note            VARCHAR(255)
);
CREATE INDEX idx_subscription_changes_subscription ON SubscriptionChanges(subscription_id);
