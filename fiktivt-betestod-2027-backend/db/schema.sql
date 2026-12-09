-- Fiktivt betesstöd 2027: schema for the six tables in docs/data-model.md.
-- Everything is fictional. Types are our own assumptions (see data-model.md).
-- Column order must match the CSV headers in data/ (COPY relies on it;
-- tests/test_data.py checks it).
-- Drops and recreates everything: scripts/load_data.py runs this before loading.

DROP TABLE IF EXISTS utbetalning, beslut, djur, ansokan, gard, sokande CASCADE;

CREATE TABLE sokande (
    sokande_id  text PRIMARY KEY,
    namn        text NOT NULL,
    lan         text NOT NULL
);

CREATE TABLE gard (
    gardsnummer        text PRIMARY KEY,
    sokande_id         text NOT NULL REFERENCES sokande,
    lan                text NOT NULL,
    registrerad_datum  date NOT NULL,       -- R1, D-02
    eko_fran           date,                -- NULL = not organic (R8, D-10)
    eko_till           date                 -- NULL with eko_fran set = ongoing
);

CREATE TABLE ansokan (
    ansokan_id      text PRIMARY KEY,
    gardsnummer     text NOT NULL,          -- not a FK: test data has malformed numbers (D-01)
    inkommen_datum  date,                   -- nullable: invalid data (D-14)
    betesmark_ha    numeric                 -- nullable/negative: invalid data (D-14)
);

CREATE TABLE djur (
    ansokan_id  text NOT NULL REFERENCES ansokan,
    djurslag    text NOT NULL CHECK (djurslag IN ('NOT_OVER_6M', 'NOT_UNDER_6M', 'FAR_GET')),
    antal       integer NOT NULL
);

CREATE TABLE beslut (
    ansokan_id  text PRIMARY KEY REFERENCES ansokan,
    beslut      text NOT NULL CHECK (beslut IN ('BEVILJAD', 'DELVIS', 'AVSLAG')),  -- D-15
    belopp_kr   integer NOT NULL,           -- 0 when rejected
    orsak       text                        -- rule codes, D-16
);

CREATE TABLE utbetalning (
    ansokan_id      text PRIMARY KEY REFERENCES beslut,  -- 0..1 per decision
    utbetald_datum  date NOT NULL CHECK (utbetald_datum <= '2027-12-20'),  -- R9, D-12
    belopp_kr       integer NOT NULL CHECK (belopp_kr >= 500)              -- R9, D-11
);
