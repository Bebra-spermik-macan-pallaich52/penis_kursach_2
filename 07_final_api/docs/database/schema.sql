CREATE TABLE schema_migrations (version varchar(50) PRIMARY KEY);

CREATE TABLE users (
	id SERIAL NOT NULL,
	username VARCHAR(50) NOT NULL,
	password_hash VARCHAR(256) NOT NULL,
	full_name VARCHAR(150) NOT NULL,
	birth_date DATE,
	email VARCHAR(254) NOT NULL,
	institution VARCHAR(200) NOT NULL,
	education_level VARCHAR(100) NOT NULL,
	course INTEGER,
	specialty VARCHAR(150) NOT NULL,
	role VARCHAR(20) NOT NULL,
	is_active BOOLEAN NOT NULL,
	token_version INTEGER NOT NULL,
	created_by INTEGER,
	PRIMARY KEY (id),
	UNIQUE (username),
	UNIQUE (email),
	FOREIGN KEY(created_by) REFERENCES users (id)
);
CREATE TABLE olympiads (
	id SERIAL NOT NULL,
	title VARCHAR(200) NOT NULL,
	description TEXT NOT NULL,
	teacher_id INTEGER NOT NULL,
	start_date DATE NOT NULL,
	end_date DATE NOT NULL,
	protocol_status VARCHAR(20) NOT NULL,
	PRIMARY KEY (id),
	CONSTRAINT dates_order CHECK (end_date >= start_date),
	FOREIGN KEY(teacher_id) REFERENCES users (id)
);
CREATE TABLE attachments (
	id SERIAL NOT NULL,
	olympiad_id INTEGER NOT NULL,
	kind VARCHAR(20) NOT NULL,
	title VARCHAR(150) NOT NULL,
	original_name VARCHAR(200) NOT NULL,
	stored_name VARCHAR(100) NOT NULL,
	PRIMARY KEY (id),
	FOREIGN KEY(olympiad_id) REFERENCES olympiads (id)
);
CREATE TABLE participations (
	id SERIAL NOT NULL,
	olympiad_id INTEGER NOT NULL,
	student_id INTEGER NOT NULL,
	score NUMERIC(8, 2),
	result VARCHAR(20),
	PRIMARY KEY (id),
	CONSTRAINT unique_enrollment UNIQUE (olympiad_id, student_id),
	CONSTRAINT nonnegative_score CHECK (score >= 0),
	FOREIGN KEY(olympiad_id) REFERENCES olympiads (id),
	FOREIGN KEY(student_id) REFERENCES users (id)
);

ALTER TABLE users ADD CONSTRAINT valid_role CHECK (role IN ('admin', 'teacher', 'student'));
ALTER TABLE users ADD CONSTRAINT valid_course CHECK (course BETWEEN 1 AND 6);
ALTER TABLE olympiads ADD CONSTRAINT valid_status CHECK (protocol_status IN ('draft', 'prepared', 'published'));
ALTER TABLE participations ADD CONSTRAINT valid_result CHECK (result IN ('winner', 'prize', 'participant'));
ALTER TABLE participations ADD CONSTRAINT maximum_score CHECK (score <= 999999.99);
ALTER TABLE attachments ADD CONSTRAINT valid_kind CHECK (kind IN ('regulation', 'task', 'certificate', 'award'));

CREATE TABLE auth_sessions (
    token_hash bytea PRIMARY KEY CHECK (octet_length(token_hash) = 32),
    user_id integer NOT NULL REFERENCES users (id) ON DELETE CASCADE,
    expires_at timestamptz NOT NULL
);

CREATE INDEX auth_sessions_user_expiry_idx ON auth_sessions (user_id, expires_at);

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
