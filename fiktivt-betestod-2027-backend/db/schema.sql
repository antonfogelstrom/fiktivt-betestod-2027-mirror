-- Fiktivt betesstöd 2027: schema for the seven tables in docs/data-model.md.
-- Everything is fictional. Types and constraints are our own assumptions (see data-model.md).
-- Column order must match the CSV headers in data/ (COPY relies on it;
-- tests/test_data.py checks it). berakning has no CSV: it is engine output only.
-- Keep each column definition on one line and put table-level constraints on their
-- own lines starting with CONSTRAINT: the header test reads the first word of each line.
-- Drops and recreates everything: scripts/load_data.py runs this before loading.

DROP TABLE IF EXISTS berakning, utbetalning, beslut, djur, ansokan, gard, sokande CASCADE;

CREATE TABLE sokande (
    sokande_id  text PRIMARY KEY,
    namn        text NOT NULL,
    lan         text NOT NULL CHECK (lan IN ('Stockholm', 'Uppsala', 'Södermanland', 'Östergötland', 'Jönköping', 'Kronoberg', 'Kalmar', 'Gotland', 'Blekinge', 'Skåne', 'Halland', 'Västra Götaland', 'Värmland', 'Örebro', 'Västmanland', 'Dalarna', 'Gävleborg', 'Västernorrland', 'Jämtland', 'Västerbotten', 'Norrbotten'))
);

CREATE TABLE gard (
    gardsnummer        text PRIMARY KEY CHECK (gardsnummer ~ '^FG-[0-9]{5}$'),  -- D-01, ASCII digits only
    sokande_id         text NOT NULL REFERENCES sokande,
    lan                text NOT NULL CHECK (lan IN ('Stockholm', 'Uppsala', 'Södermanland', 'Östergötland', 'Jönköping', 'Kronoberg', 'Kalmar', 'Gotland', 'Blekinge', 'Skåne', 'Halland', 'Västra Götaland', 'Värmland', 'Örebro', 'Västmanland', 'Dalarna', 'Gävleborg', 'Västernorrland', 'Jämtland', 'Västerbotten', 'Norrbotten')),
    registrerad_datum  date NOT NULL,       -- R1, D-02
    eko_fran           date,                -- NULL = not organic (R8, D-10)
    eko_till           date,                -- NULL with eko_fran set = ongoing; earlier than eko_fran is allowed (BI anomaly)
    CONSTRAINT gard_eko_till_utan_fran CHECK (eko_till IS NULL OR eko_fran IS NOT NULL)
);

CREATE TABLE ansokan (
    ansokan_id      text PRIMARY KEY,
    gardsnummer     text NOT NULL,          -- not a FK: test data has malformed numbers (D-01)
    inkommen_datum  date,                   -- nullable: invalid data (D-14)
    betesmark_ha    numeric                 -- nullable/negative/0: invalid data (D-14, D-17)
);

CREATE TABLE djur (
    ansokan_id  text NOT NULL REFERENCES ansokan,
    djurslag    text NOT NULL CHECK (djurslag IN ('NOT_OVER_6M', 'NOT_UNDER_6M', 'FAR_GET')),  -- D-19
    antal       integer NOT NULL CHECK (antal >= 0)                                              -- D-19
);

CREATE TABLE beslut (
    ansokan_id  text PRIMARY KEY REFERENCES ansokan,
    beslut      text NOT NULL CHECK (beslut IN ('BEVILJAD', 'DELVIS', 'AVSLAG')),  -- D-15
    belopp_kr   integer NOT NULL CHECK (belopp_kr = 0 OR belopp_kr >= 500),     -- R9, D-11, D-20
    orsak       text NOT NULL DEFAULT '',                                       -- rule codes, D-16, D-21
    CONSTRAINT beslut_avslag_noll CHECK ((beslut = 'AVSLAG') = (belopp_kr = 0)),
    CONSTRAINT beslut_beviljad_tom CHECK ((beslut = 'BEVILJAD') = (orsak = '')),
    CONSTRAINT beslut_orsak_format CHECK (orsak = '' OR (orsak || ';') ~ '^(DATA:inkommen_datum;(DATA:betesmark_ha;)?|DATA:betesmark_ha;|R1;|R7;|R2;|R3;|(R5;)?(R2:-([1-9]|1[0-6])%;)?(R6;)?(R9;)?)$')
);

CREATE TABLE utbetalning (
    ansokan_id      text PRIMARY KEY REFERENCES beslut,  -- 0..1 per decision
    utbetald_datum  date NOT NULL CHECK (utbetald_datum <= '2027-12-20'),  -- R9, D-12
    belopp_kr       integer NOT NULL CHECK (belopp_kr >= 500)              -- R9, D-11
);

CREATE TABLE berakning (
    ansokan_id               text PRIMARY KEY REFERENCES ansokan,
    sokande_id               text REFERENCES sokande,                    -- NULL when no farm has the gardsnummer
    avslag_steg              text CHECK (avslag_steg IN ('DATA', 'R1', 'R7', 'R2', 'R3', 'R9')),  -- NULL = not rejected
    forseningsdagar          integer CHECK (forseningsdagar BETWEEN 0 AND 16),  -- R2, D-03
    de_totalt                numeric,                                    -- R3, D-05, D-19
    stodberattigad_areal_ha  numeric,                                    -- R5, D-07, D-22; not rounded
    belopp_utan_r5           numeric,                                    -- R4 on betesmark_ha (D-23)
    grundbelopp              numeric,                                    -- R4 on the eligible area; not rounded
    eko                      boolean,                                    -- R8, D-10
    belopp_fore_tak_kr       integer CHECK (belopp_fore_tak_kr >= 0)     -- after rounding (step 6), before R6
);
