-- PaymentHistory: recorded charges and their outcome (owner: Fehmi)
CREATE TABLE PaymentHistory (
    payment_id        INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    subscription_id   INTEGER NOT NULL REFERENCES Subscriptions(subscription_id) ON DELETE CASCADE,
    payment_method_id INTEGER REFERENCES PaymentMethods(payment_method_id) ON DELETE SET NULL,
    amount            NUMERIC(10,2) NOT NULL CHECK (amount >= 0),
    currency          CHAR(3) NOT NULL CHECK (currency ~ '^[A-Z]{3}$'),
    due_at            DATE NOT NULL,
    paid_at           TIMESTAMPTZ,
    status            VARCHAR(10) NOT NULL CHECK (status IN ('paid', 'failed', 'pending', 'refunded')),
    note              VARCHAR(255),
    CHECK (status NOT IN ('paid', 'refunded') OR paid_at IS NOT NULL)
);
CREATE INDEX idx_payment_history_subscription ON PaymentHistory(subscription_id);
