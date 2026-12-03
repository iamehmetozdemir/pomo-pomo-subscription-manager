-- Subscriptions: a user's subscription with its own price, dates and status (owner: Mehmet)
CREATE TABLE Subscriptions (
    subscription_id   INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    user_id           INTEGER NOT NULL REFERENCES Users(user_id) ON DELETE CASCADE,
    plan_id           INTEGER NOT NULL REFERENCES Plans(plan_id) ON DELETE RESTRICT,
    category_id       INTEGER NOT NULL REFERENCES Categories(category_id) ON DELETE RESTRICT,
    custom_name       VARCHAR(100),
    price             NUMERIC(10,2) NOT NULL CHECK (price >= 0),
    currency          CHAR(3) NOT NULL CHECK (currency ~ '^[A-Z]{3}$'),
    billing_interval  VARCHAR(10) NOT NULL
                      CHECK (billing_interval IN ('weekly', 'monthly', 'quarterly', 'yearly')),
    start_date        DATE NOT NULL,
    next_renewal_date DATE NOT NULL,
    status            VARCHAR(10) NOT NULL DEFAULT 'active'
                      CHECK (status IN ('active', 'paused', 'cancelled')),
    last_reviewed_at  TIMESTAMPTZ NOT NULL DEFAULT now(),
    CHECK (status = 'cancelled' OR next_renewal_date >= start_date)
);
CREATE INDEX idx_subscriptions_user ON Subscriptions(user_id);
CREATE INDEX idx_subscriptions_plan ON Subscriptions(plan_id);
