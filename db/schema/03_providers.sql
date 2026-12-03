-- Providers: shared catalog of subscription providers (owner: Ahmet)
CREATE TABLE Providers (
    provider_id  INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    name         VARCHAR(100) NOT NULL UNIQUE,
    website_url  VARCHAR(255),
    support_url  VARCHAR(255),
    is_active    BOOLEAN NOT NULL DEFAULT TRUE
);
