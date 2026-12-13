-- ImpactLens schema (PostgreSQL 14+). Re-running this file RESETS all tables.
BEGIN;

DROP TABLE IF EXISTS campaign_evaluation_results, customer_segments,
    energy_consumption, campaign_participants, campaigns, customers CASCADE;

CREATE TABLE customers (
    customer_id      VARCHAR(12)  PRIMARY KEY,
    customer_segment VARCHAR(40)  NOT NULL,
    region           VARCHAR(30)  NOT NULL,
    household_type   VARCHAR(30)  NOT NULL,
    household_size   SMALLINT     NOT NULL CHECK (household_size BETWEEN 1 AND 12),
    created_at       TIMESTAMPTZ  NOT NULL DEFAULT now()
);

CREATE TABLE campaigns (
    campaign_id   VARCHAR(12)  PRIMARY KEY,
    campaign_name VARCHAR(120) NOT NULL UNIQUE,
    campaign_type VARCHAR(40)  NOT NULL,
    description   TEXT         NOT NULL DEFAULT '',
    start_date    DATE         NOT NULL,
    created_at    TIMESTAMPTZ  NOT NULL DEFAULT now()
);

-- One cohort per customer, so treatment and control never overlap across campaigns.
CREATE TABLE campaign_participants (
    id             BIGSERIAL    PRIMARY KEY,
    campaign_id    VARCHAR(12)  NOT NULL REFERENCES campaigns ON DELETE CASCADE,
    customer_id    VARCHAR(12)  NOT NULL UNIQUE REFERENCES customers ON DELETE CASCADE,
    is_participant BOOLEAN      NOT NULL,
    enrolled_date  DATE,
    created_at     TIMESTAMPTZ  NOT NULL DEFAULT now(),
    CONSTRAINT enrolment_matches_status CHECK (is_participant = (enrolled_date IS NOT NULL))
);

CREATE TABLE energy_consumption (
    id              BIGSERIAL     PRIMARY KEY,
    customer_id     VARCHAR(12)   NOT NULL REFERENCES customers ON DELETE CASCADE,
    month           DATE          NOT NULL CHECK (EXTRACT(DAY FROM month) = 1),
    consumption_kwh NUMERIC(10,2) CHECK (consumption_kwh >= 0),  -- NULL = failed meter read
    bill_amount     NUMERIC(10,2) CHECK (bill_amount >= 0),
    created_at      TIMESTAMPTZ   NOT NULL DEFAULT now(),
    UNIQUE (customer_id, month)
);

-- Behavioural (K-Means) segments, rewritten by every segmentation run.
CREATE TABLE customer_segments (
    customer_id           VARCHAR(12)      PRIMARY KEY REFERENCES customers ON DELETE CASCADE,
    cluster_id            SMALLINT         NOT NULL CHECK (cluster_id >= 0),
    segment_label         VARCHAR(60)      NOT NULL,
    avg_consumption       DOUBLE PRECISION NOT NULL,
    variability           DOUBLE PRECISION NOT NULL,
    historical_usage      DOUBLE PRECISION NOT NULL,
    campaign_response_pct DOUBLE PRECISION NOT NULL,
    computed_at           TIMESTAMPTZ      NOT NULL DEFAULT now()
);

CREATE TABLE campaign_evaluation_results (
    id                  BIGSERIAL        PRIMARY KEY,
    campaign_id         VARCHAR(12)      NOT NULL REFERENCES campaigns ON DELETE CASCADE,
    n_treatment         INTEGER          NOT NULL CHECK (n_treatment >= 0),
    n_control           INTEGER          NOT NULL CHECK (n_control >= 0),
    treatment_pre       DOUBLE PRECISION,
    treatment_post      DOUBLE PRECISION,
    control_pre         DOUBLE PRECISION,
    control_post        DOUBLE PRECISION,
    did_kwh             DOUBLE PRECISION,
    savings_kwh         DOUBLE PRECISION,
    savings_pct         DOUBLE PRECISION,
    ci_low_kwh          DOUBLE PRECISION,
    ci_high_kwh         DOUBLE PRECISION,
    p_value             DOUBLE PRECISION CHECK (p_value BETWEEN 0 AND 1),
    p_value_adjusted    DOUBLE PRECISION CHECK (p_value_adjusted BETWEEN 0 AND 1),
    total_savings_kwh   DOUBLE PRECISION,
    verdict             VARCHAR(30)      NOT NULL,
    computed_at         TIMESTAMPTZ      NOT NULL DEFAULT now()
);

CREATE INDEX idx_customers_region_segment ON customers (region, customer_segment);
CREATE INDEX idx_participants_campaign    ON campaign_participants (campaign_id, is_participant);
CREATE INDEX idx_consumption_month        ON energy_consumption (month);
CREATE INDEX idx_segments_label           ON customer_segments (segment_label);
CREATE INDEX idx_results_campaign_time    ON campaign_evaluation_results (campaign_id, computed_at DESC);

COMMIT;
