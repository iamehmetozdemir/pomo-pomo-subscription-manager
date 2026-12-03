-- Categories: used to organize subscriptions (owner: Mehmet)
CREATE TABLE Categories (
    category_id  INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    name         VARCHAR(50) NOT NULL UNIQUE,
    description  VARCHAR(255)
);
