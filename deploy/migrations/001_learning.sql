BEGIN;

DO $$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'banhgau_app') THEN
        CREATE ROLE banhgau_app LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOINHERIT NOBYPASSRLS;
    END IF;
END
$$;

CREATE SCHEMA IF NOT EXISTS banhgau;
REVOKE ALL ON SCHEMA banhgau FROM PUBLIC;
GRANT USAGE ON SCHEMA banhgau TO banhgau_app;

CREATE OR REPLACE FUNCTION banhgau.request_user() RETURNS uuid
LANGUAGE sql STABLE SET search_path = pg_catalog
AS $$ SELECT nullif(current_setting('banhgau.user_id', true), '')::uuid $$;

CREATE TABLE IF NOT EXISTS banhgau.notebook (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    owner_id uuid NOT NULL DEFAULT banhgau.request_user(),
    word text NOT NULL,
    phonetic text, pos text, meaning_vi text,
    level integer NOT NULL DEFAULT 0,
    added_date text NOT NULL, next_review_date text NOT NULL,
    UNIQUE (owner_id, word), UNIQUE (owner_id, id)
);

CREATE TABLE IF NOT EXISTS banhgau.user_vocabulary (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    owner_id uuid NOT NULL DEFAULT banhgau.request_user(),
    user_id integer NOT NULL DEFAULT 1,
    word_id bigint NOT NULL UNIQUE,
    stage integer NOT NULL DEFAULT 1 CHECK (stage BETWEEN 1 AND 5),
    next_review_at text NOT NULL, last_review_at text,
    review_count integer NOT NULL DEFAULT 0, correct_count integer NOT NULL DEFAULT 0,
    wrong_count integer NOT NULL DEFAULT 0, streak integer NOT NULL DEFAULT 0,
    ease_factor double precision NOT NULL DEFAULT 2.5, interval_days double precision NOT NULL DEFAULT 0,
    created_at text NOT NULL, updated_at text NOT NULL,
    UNIQUE (owner_id, id),
    FOREIGN KEY (owner_id, word_id) REFERENCES banhgau.notebook (owner_id, id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS banhgau.review_history (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    owner_id uuid NOT NULL DEFAULT banhgau.request_user(),
    user_vocabulary_id bigint NOT NULL,
    stage_before integer NOT NULL, stage_after integer NOT NULL,
    question_type text NOT NULL,
    is_correct integer NOT NULL CHECK (is_correct IN (0, 1)),
    response_time double precision NOT NULL DEFAULT 0, reviewed_at text NOT NULL,
    FOREIGN KEY (owner_id, user_vocabulary_id) REFERENCES banhgau.user_vocabulary (owner_id, id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS banhgau.review_log (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    owner_id uuid NOT NULL DEFAULT banhgau.request_user(),
    word_id bigint NOT NULL,
    review_date text NOT NULL, quiz_type text NOT NULL,
    is_correct integer NOT NULL CHECK (is_correct IN (0, 1)),
    FOREIGN KEY (owner_id, word_id) REFERENCES banhgau.notebook (owner_id, id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS banhgau.learner_settings (
    owner_id uuid PRIMARY KEY DEFAULT banhgau.request_user(),
    preferences jsonb NOT NULL DEFAULT '{}'
);

CREATE INDEX IF NOT EXISTS vocab_owner_due ON banhgau.user_vocabulary (owner_id, next_review_at, id);
CREATE INDEX IF NOT EXISTS vocab_owner_stage ON banhgau.user_vocabulary (owner_id, stage);
CREATE INDEX IF NOT EXISTS history_owner_date ON banhgau.review_history (owner_id, reviewed_at);
CREATE INDEX IF NOT EXISTS history_owner_word ON banhgau.review_history (owner_id, user_vocabulary_id);
CREATE INDEX IF NOT EXISTS log_owner_word ON banhgau.review_log (owner_id, word_id);

DO $$
DECLARE table_name text;
BEGIN
    FOREACH table_name IN ARRAY ARRAY['notebook','user_vocabulary','review_history','review_log','learner_settings'] LOOP
        EXECUTE format('ALTER TABLE banhgau.%I ENABLE ROW LEVEL SECURITY', table_name);
        EXECUTE format('ALTER TABLE banhgau.%I FORCE ROW LEVEL SECURITY', table_name);
        EXECUTE format('DROP POLICY IF EXISTS learner_scope ON banhgau.%I', table_name);
        EXECUTE format('CREATE POLICY learner_scope ON banhgau.%I TO banhgau_app '
                       'USING (owner_id = banhgau.request_user()) WITH CHECK (owner_id = banhgau.request_user())', table_name);
        EXECUTE format('GRANT SELECT, INSERT, UPDATE, DELETE ON banhgau.%I TO banhgau_app', table_name);
    END LOOP;
END
$$;

GRANT USAGE ON ALL SEQUENCES IN SCHEMA banhgau TO banhgau_app;
COMMIT;
