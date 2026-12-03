-- Plans: plans offered by providers with default price and interval (owner: Ahmet)
CREATE TABLE Plans (
    plan_id          INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    provider_id      INTEGER NOT NULL REFERENCES Providers(provider_id) ON DELETE RESTRICT,
    plan_name        VARCHAR(100) NOT NULL,
    description      TEXT,
    default_price    NUMERIC(10,2) NOT NULL CHECK (default_price >= 0),
    currency         CHAR(3) NOT NULL CHECK (currency ~ '^[A-Z]{3}$'),
    billing_interval VARCHAR(10) NOT NULL
                     CHECK (billing_interval IN ('weekly', 'monthly', 'quarterly', 'yearly')),
    UNIQUE (provider_id, plan_name)
);
