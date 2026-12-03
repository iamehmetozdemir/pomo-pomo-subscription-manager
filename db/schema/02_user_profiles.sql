-- UserProfiles: exactly one profile per user, shared primary key (owner: Sait)
CREATE TABLE UserProfiles (
    user_id             INTEGER PRIMARY KEY REFERENCES Users(user_id) ON DELETE CASCADE,
    display_name        VARCHAR(100) NOT NULL,
    preferred_currency  CHAR(3)      NOT NULL DEFAULT 'TRY' CHECK (preferred_currency ~ '^[A-Z]{3}$'),
    timezone            VARCHAR(50)  NOT NULL DEFAULT 'Europe/Istanbul',
    reminder_preference VARCHAR(10)  NOT NULL DEFAULT 'in_app'
                        CHECK (reminder_preference IN ('in_app', 'email', 'sms'))
);
