ALTER TABLE auth_sessions
    ADD COLUMN token_type varchar(7) NOT NULL DEFAULT 'access',
    ADD COLUMN session_id uuid,
    ADD CONSTRAINT valid_token_type CHECK (token_type IN ('access', 'refresh')),
    ADD CONSTRAINT refresh_session_required CHECK (token_type <> 'refresh' OR session_id IS NOT NULL);

CREATE INDEX auth_sessions_family_idx ON auth_sessions (session_id, token_type);

CREATE TABLE journal_events (
    id serial PRIMARY KEY,
    actor_id integer REFERENCES users (id) ON DELETE SET NULL,
    action varchar(40) NOT NULL,
    entity varchar(24) NOT NULL,
    entity_id integer NOT NULL,
    created_at timestamptz NOT NULL
);

CREATE INDEX journal_events_created_idx ON journal_events (created_at, id);
