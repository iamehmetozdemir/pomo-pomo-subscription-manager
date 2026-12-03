-- Reminders: scheduled renewal reminders (owner: Eren)
-- The owner of a reminder is Subscriptions.user_id (no user_id column here: 3NF).
CREATE TABLE Reminders (
    reminder_id     INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    subscription_id INTEGER NOT NULL REFERENCES Subscriptions(subscription_id) ON DELETE CASCADE,
    remind_at       TIMESTAMPTZ NOT NULL,
    channel         VARCHAR(10) NOT NULL DEFAULT 'in_app' CHECK (channel IN ('in_app', 'email', 'sms')),
    status          VARCHAR(10) NOT NULL DEFAULT 'pending' CHECK (status IN ('pending', 'completed')),
    completed_at    TIMESTAMPTZ,
    CHECK ((status = 'completed') = (completed_at IS NOT NULL))
);
CREATE INDEX idx_reminders_subscription ON Reminders(subscription_id);
