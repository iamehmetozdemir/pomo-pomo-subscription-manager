-- PaymentMethods: saved payment-method labels with masked details only (owner: Fehmi)
CREATE TABLE PaymentMethods (
    payment_method_id INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    user_id           INTEGER NOT NULL REFERENCES Users(user_id) ON DELETE CASCADE,
    label             VARCHAR(50) NOT NULL,
    method_type       VARCHAR(20) NOT NULL
                      CHECK (method_type IN ('credit_card', 'debit_card', 'bank_transfer', 'digital_wallet')),
    masked_details    VARCHAR(30) CHECK (masked_details ~ '^[*X -]*[0-9]{0,4}$'),
    is_default        BOOLEAN NOT NULL DEFAULT FALSE,
    UNIQUE (user_id, label)
);
-- at most one default payment method per user
CREATE UNIQUE INDEX uq_paymentmethods_one_default ON PaymentMethods(user_id) WHERE is_default;
