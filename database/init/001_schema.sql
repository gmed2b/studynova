BEGIN;

CREATE EXTENSION IF NOT EXISTS pgcrypto;
CREATE EXTENSION IF NOT EXISTS btree_gist;

CREATE TABLE users (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    email varchar(320) NOT NULL,
    password_hash varchar(255) NOT NULL,
    role varchar(20) NOT NULL DEFAULT 'student'
        CHECK (role IN ('student', 'admin')),
    first_name varchar(100),
    last_name varchar(100),
    study_level varchar(100),
    timezone varchar(64) NOT NULL DEFAULT 'Europe/Paris',
    email_verified_at timestamptz,
    is_active boolean NOT NULL DEFAULT true,
    last_login_at timestamptz,
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now(),
    deleted_at timestamptz,
    CHECK (length(btrim(email)) > 3),
    CHECK (length(btrim(password_hash)) > 0),
    CHECK (length(btrim(timezone)) > 0)
);

CREATE UNIQUE INDEX users_email_unique_active
    ON users (lower(email)) WHERE deleted_at IS NULL;
CREATE INDEX users_role_active_idx ON users (role, is_active) WHERE deleted_at IS NULL;

-- Tables techniques Laravel : authentification, sessions et tokens API.
CREATE TABLE password_reset_tokens (
    email varchar(320) PRIMARY KEY,
    token varchar(255) NOT NULL,
    created_at timestamptz
);

CREATE INDEX password_reset_tokens_created_idx ON password_reset_tokens (created_at);

CREATE TABLE user_sessions (
    id varchar(255) PRIMARY KEY,
    user_id uuid REFERENCES users(id) ON DELETE CASCADE,
    ip_address inet,
    user_agent text,
    payload text NOT NULL,
    last_activity bigint NOT NULL
);

CREATE INDEX user_sessions_user_idx ON user_sessions (user_id);
CREATE INDEX user_sessions_last_activity_idx ON user_sessions (last_activity);

CREATE TABLE personal_access_tokens (
    id bigserial PRIMARY KEY,
    tokenable_type varchar(255) NOT NULL,
    tokenable_id uuid NOT NULL,
    name varchar(255) NOT NULL,
    token char(64) NOT NULL UNIQUE,
    abilities text,
    last_used_at timestamptz,
    expires_at timestamptz,
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now()
);

CREATE INDEX personal_access_tokens_tokenable_idx
    ON personal_access_tokens (tokenable_type, tokenable_id);
CREATE INDEX personal_access_tokens_expires_idx
    ON personal_access_tokens (expires_at) WHERE expires_at IS NOT NULL;

CREATE TABLE cache (
    key varchar(255) PRIMARY KEY,
    value text NOT NULL,
    expiration bigint NOT NULL
);

CREATE INDEX cache_expiration_idx ON cache (expiration);

CREATE TABLE cache_locks (
    key varchar(255) PRIMARY KEY,
    owner varchar(255) NOT NULL,
    expiration bigint NOT NULL
);

CREATE INDEX cache_locks_expiration_idx ON cache_locks (expiration);

CREATE TABLE subjects (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id uuid NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    name varchar(150) NOT NULL,
    normalized_name varchar(150) NOT NULL,
    description text,
    color varchar(7),
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now(),
    deleted_at timestamptz,
    CHECK (length(btrim(name)) > 0),
    CHECK (length(btrim(normalized_name)) > 0),
    CHECK (color IS NULL OR color ~ '^#[0-9A-Fa-f]{6}$')
);

CREATE UNIQUE INDEX subjects_user_name_unique_active
    ON subjects (user_id, normalized_name) WHERE deleted_at IS NULL;
CREATE INDEX subjects_user_created_idx ON subjects (user_id, created_at DESC);

CREATE TABLE course_documents (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    subject_id uuid NOT NULL REFERENCES subjects(id) ON DELETE CASCADE,
    uploaded_by uuid NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    title varchar(255) NOT NULL,
    original_filename varchar(255) NOT NULL,
    storage_key varchar(500) NOT NULL UNIQUE,
    mime_type varchar(100) NOT NULL,
    size_bytes bigint NOT NULL CHECK (size_bytes > 0 AND size_bytes <= 15728640),
    sha256 char(64) NOT NULL CHECK (sha256 ~ '^[0-9a-f]{64}$'),
    status varchar(20) NOT NULL DEFAULT 'uploaded'
        CHECK (status IN ('uploaded', 'validating', 'extracting', 'ready', 'failed', 'deleted')),
    page_count integer CHECK (page_count IS NULL OR page_count > 0),
    extracted_text_length integer CHECK (extracted_text_length IS NULL OR extracted_text_length >= 0),
    extraction_error text,
    processed_at timestamptz,
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now(),
    deleted_at timestamptz,
    CHECK (length(btrim(title)) > 0),
    CHECK (length(btrim(original_filename)) > 0),
    CHECK (length(btrim(storage_key)) > 0),
    CHECK (mime_type = 'application/pdf'),
    CHECK ((status = 'failed' AND extraction_error IS NOT NULL) OR status <> 'failed'),
    CHECK ((status = 'ready' AND processed_at IS NOT NULL AND page_count IS NOT NULL) OR status <> 'ready')
);

CREATE UNIQUE INDEX course_documents_subject_hash_unique_active
    ON course_documents (subject_id, sha256) WHERE deleted_at IS NULL;
CREATE INDEX course_documents_subject_status_idx ON course_documents (subject_id, status);

CREATE TABLE source_passages (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    document_id uuid NOT NULL REFERENCES course_documents(id) ON DELETE CASCADE,
    chunk_index integer NOT NULL CHECK (chunk_index >= 0),
    page_start integer NOT NULL CHECK (page_start >= 1),
    page_end integer NOT NULL,
    char_start integer,
    char_end integer,
    content text NOT NULL CHECK (length(btrim(content)) > 0),
    token_count integer CHECK (token_count IS NULL OR token_count >= 0),
    content_hash char(64) NOT NULL CHECK (content_hash ~ '^[0-9a-f]{64}$'),
    created_at timestamptz NOT NULL DEFAULT now(),
    UNIQUE (document_id, chunk_index),
    CHECK (page_end >= page_start),
    CHECK (char_start IS NULL OR char_start >= 0),
    CHECK (char_end IS NULL OR (char_start IS NOT NULL AND char_end > char_start))
);

CREATE INDEX source_passages_document_position_idx
    ON source_passages (document_id, page_start, chunk_index);
CREATE INDEX source_passages_search_idx
    ON source_passages USING gin (to_tsvector('simple', content));

CREATE TABLE concepts (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    subject_id uuid NOT NULL REFERENCES subjects(id) ON DELETE CASCADE,
    label varchar(180) NOT NULL,
    normalized_label varchar(180) NOT NULL,
    description text,
    created_by_ai boolean NOT NULL DEFAULT false,
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now(),
    UNIQUE (subject_id, normalized_label),
    CHECK (length(btrim(label)) > 0),
    CHECK (length(btrim(normalized_label)) > 0)
);

CREATE INDEX concepts_subject_idx ON concepts (subject_id);

CREATE TABLE concept_aliases (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    concept_id uuid NOT NULL REFERENCES concepts(id) ON DELETE CASCADE,
    alias varchar(180) NOT NULL,
    normalized_alias varchar(180) NOT NULL,
    created_at timestamptz NOT NULL DEFAULT now(),
    UNIQUE (concept_id, normalized_alias),
    CHECK (length(btrim(alias)) > 0),
    CHECK (length(btrim(normalized_alias)) > 0)
);

CREATE INDEX concept_aliases_normalized_idx ON concept_aliases (normalized_alias);

CREATE TABLE ai_generations (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id uuid NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    type varchar(30) NOT NULL
        CHECK (type IN ('quiz', 'mock_exam', 'assistant_answer', 'revision_sheet', 'concept_extraction')),
    status varchar(20) NOT NULL DEFAULT 'queued'
        CHECK (status IN ('queued', 'running', 'succeeded', 'failed', 'cancelled')),
    provider varchar(100) NOT NULL,
    model varchar(150) NOT NULL,
    prompt_version varchar(50) NOT NULL,
    input_tokens integer CHECK (input_tokens IS NULL OR input_tokens >= 0),
    output_tokens integer CHECK (output_tokens IS NULL OR output_tokens >= 0),
    estimated_cost numeric(12,6) CHECK (estimated_cost IS NULL OR estimated_cost >= 0),
    request_metadata jsonb NOT NULL DEFAULT '{}'::jsonb,
    error_code varchar(100),
    error_message text,
    started_at timestamptz,
    finished_at timestamptz,
    created_at timestamptz NOT NULL DEFAULT now(),
    CHECK (length(btrim(provider)) > 0),
    CHECK (length(btrim(model)) > 0),
    CHECK (length(btrim(prompt_version)) > 0),
    CHECK (finished_at IS NULL OR (started_at IS NOT NULL AND finished_at >= started_at)),
    CHECK ((status = 'failed' AND error_message IS NOT NULL) OR status <> 'failed')
);

CREATE INDEX ai_generations_user_created_idx ON ai_generations (user_id, created_at DESC);
CREATE INDEX ai_generations_status_created_idx ON ai_generations (status, created_at);

CREATE TABLE assessments (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    subject_id uuid NOT NULL REFERENCES subjects(id) ON DELETE CASCADE,
    type varchar(20) NOT NULL CHECK (type IN ('quiz', 'mock_exam')),
    status varchar(20) NOT NULL DEFAULT 'draft'
        CHECK (status IN ('draft', 'generating', 'ready', 'published', 'failed', 'archived')),
    title varchar(255) NOT NULL,
    instructions text,
    duration_minutes smallint,
    version integer NOT NULL DEFAULT 1 CHECK (version >= 1),
    parent_assessment_id uuid REFERENCES assessments(id) ON DELETE RESTRICT,
    question_count smallint NOT NULL DEFAULT 0 CHECK (question_count >= 0),
    ai_generation_id uuid REFERENCES ai_generations(id) ON DELETE SET NULL,
    published_at timestamptz,
    created_by uuid NOT NULL REFERENCES users(id) ON DELETE RESTRICT,
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now(),
    archived_at timestamptz,
    CHECK (length(btrim(title)) > 0),
    CHECK (
        (type = 'mock_exam' AND duration_minutes BETWEEN 1 AND 600)
        OR (type = 'quiz' AND duration_minutes IS NULL)
    ),
    CHECK (status <> 'published' OR published_at IS NOT NULL),
    CHECK (status <> 'archived' OR archived_at IS NOT NULL),
    CHECK (parent_assessment_id IS NOT NULL OR version = 1)
);

CREATE UNIQUE INDEX assessments_parent_version_unique
    ON assessments (parent_assessment_id, version) WHERE parent_assessment_id IS NOT NULL;
CREATE INDEX assessments_subject_status_idx ON assessments (subject_id, status, created_at DESC);

CREATE TABLE assessment_documents (
    assessment_id uuid NOT NULL REFERENCES assessments(id) ON DELETE CASCADE,
    document_id uuid NOT NULL REFERENCES course_documents(id) ON DELETE RESTRICT,
    created_at timestamptz NOT NULL DEFAULT now(),
    PRIMARY KEY (assessment_id, document_id)
);

CREATE INDEX assessment_documents_document_idx ON assessment_documents (document_id);

CREATE TABLE questions (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    assessment_id uuid NOT NULL REFERENCES assessments(id) ON DELETE CASCADE,
    concept_id uuid REFERENCES concepts(id) ON DELETE SET NULL,
    type varchar(20) NOT NULL DEFAULT 'single_choice'
        CHECK (type IN ('single_choice', 'multiple_choice')),
    position smallint NOT NULL CHECK (position >= 1),
    prompt text NOT NULL CHECK (length(btrim(prompt)) > 0),
    explanation text,
    points numeric(6,2) NOT NULL DEFAULT 1 CHECK (points > 0),
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now(),
    UNIQUE (assessment_id, position)
);

CREATE INDEX questions_assessment_idx ON questions (assessment_id);
CREATE INDEX questions_concept_idx ON questions (concept_id) WHERE concept_id IS NOT NULL;

CREATE TABLE question_sources (
    question_id uuid NOT NULL REFERENCES questions(id) ON DELETE CASCADE,
    source_passage_id uuid NOT NULL REFERENCES source_passages(id) ON DELETE RESTRICT,
    relevance_order smallint NOT NULL DEFAULT 1 CHECK (relevance_order >= 1),
    created_at timestamptz NOT NULL DEFAULT now(),
    PRIMARY KEY (question_id, source_passage_id),
    UNIQUE (question_id, relevance_order)
);

CREATE INDEX question_sources_passage_idx ON question_sources (source_passage_id);

CREATE TABLE question_choices (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    question_id uuid NOT NULL REFERENCES questions(id) ON DELETE CASCADE,
    position smallint NOT NULL CHECK (position >= 1),
    label text NOT NULL CHECK (length(btrim(label)) > 0),
    is_correct boolean NOT NULL DEFAULT false,
    created_at timestamptz NOT NULL DEFAULT now(),
    UNIQUE (question_id, position)
);

CREATE INDEX question_choices_question_idx ON question_choices (question_id);

CREATE TABLE attempts (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id uuid NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    assessment_id uuid NOT NULL REFERENCES assessments(id) ON DELETE RESTRICT,
    status varchar(20) NOT NULL DEFAULT 'in_progress'
        CHECK (status IN ('in_progress', 'submitted', 'expired', 'abandoned')),
    started_at timestamptz NOT NULL DEFAULT now(),
    expires_at timestamptz,
    submitted_at timestamptz,
    score_points numeric(8,2),
    max_points numeric(8,2),
    score_percent numeric(5,2),
    correct_count integer,
    question_count integer NOT NULL CHECK (question_count > 0),
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now(),
    CHECK (expires_at IS NULL OR expires_at > started_at),
    CHECK (submitted_at IS NULL OR submitted_at >= started_at),
    CHECK (score_points IS NULL OR score_points >= 0),
    CHECK (max_points IS NULL OR max_points > 0),
    CHECK (score_percent IS NULL OR score_percent BETWEEN 0 AND 100),
    CHECK (correct_count IS NULL OR correct_count BETWEEN 0 AND question_count),
    CHECK (
        (status = 'in_progress' AND submitted_at IS NULL AND score_percent IS NULL)
        OR status <> 'in_progress'
    ),
    CHECK (
        status NOT IN ('submitted', 'expired')
        OR (submitted_at IS NOT NULL AND score_points IS NOT NULL AND max_points IS NOT NULL AND score_percent IS NOT NULL)
    )
);

CREATE INDEX attempts_user_started_idx ON attempts (user_id, started_at DESC);
CREATE INDEX attempts_assessment_status_idx ON attempts (assessment_id, status);
CREATE UNIQUE INDEX attempts_one_active_per_assessment
    ON attempts (user_id, assessment_id) WHERE status = 'in_progress';

CREATE TABLE attempt_answers (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    attempt_id uuid NOT NULL REFERENCES attempts(id) ON DELETE CASCADE,
    question_id uuid NOT NULL REFERENCES questions(id) ON DELETE RESTRICT,
    is_correct boolean,
    points_awarded numeric(6,2) CHECK (points_awarded IS NULL OR points_awarded >= 0),
    answered_at timestamptz,
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now(),
    UNIQUE (attempt_id, question_id)
);

CREATE INDEX attempt_answers_question_idx ON attempt_answers (question_id);

CREATE TABLE attempt_answer_choices (
    attempt_answer_id uuid NOT NULL REFERENCES attempt_answers(id) ON DELETE CASCADE,
    choice_id uuid NOT NULL REFERENCES question_choices(id) ON DELETE RESTRICT,
    created_at timestamptz NOT NULL DEFAULT now(),
    PRIMARY KEY (attempt_answer_id, choice_id)
);

CREATE INDEX attempt_answer_choices_choice_idx ON attempt_answer_choices (choice_id);

CREATE TABLE concept_masteries (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id uuid NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    concept_id uuid NOT NULL REFERENCES concepts(id) ON DELETE CASCADE,
    success_rate numeric(5,4) NOT NULL CHECK (success_rate BETWEEN 0 AND 1),
    weighted_error_rate numeric(5,4) NOT NULL CHECK (weighted_error_rate BETWEEN 0 AND 1),
    answer_count integer NOT NULL CHECK (answer_count >= 0),
    confidence numeric(5,4) NOT NULL CHECK (confidence BETWEEN 0 AND 1),
    last_assessed_at timestamptz,
    last_revised_at timestamptz,
    calculation_version integer NOT NULL DEFAULT 1 CHECK (calculation_version >= 1),
    updated_at timestamptz NOT NULL DEFAULT now(),
    UNIQUE (user_id, concept_id)
);

CREATE INDEX concept_masteries_user_priority_idx
    ON concept_masteries (user_id, weighted_error_rate DESC, confidence DESC);

CREATE TABLE exams (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id uuid NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    subject_id uuid NOT NULL REFERENCES subjects(id) ON DELETE CASCADE,
    title varchar(255) NOT NULL CHECK (length(btrim(title)) > 0),
    exam_at timestamptz NOT NULL,
    coefficient numeric(6,2) NOT NULL DEFAULT 1 CHECK (coefficient > 0),
    estimated_study_minutes integer CHECK (estimated_study_minutes IS NULL OR estimated_study_minutes > 0),
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now(),
    deleted_at timestamptz
);

CREATE INDEX exams_user_date_idx ON exams (user_id, exam_at) WHERE deleted_at IS NULL;

CREATE TABLE availabilities (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id uuid NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    type varchar(20) NOT NULL CHECK (type IN ('one_time', 'weekly')),
    starts_at timestamptz,
    ends_at timestamptz,
    day_of_week smallint,
    local_start_time time,
    local_end_time time,
    valid_from date,
    valid_until date,
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now(),
    CHECK (
        (type = 'one_time'
            AND starts_at IS NOT NULL AND ends_at IS NOT NULL AND ends_at > starts_at
            AND day_of_week IS NULL AND local_start_time IS NULL AND local_end_time IS NULL)
        OR
        (type = 'weekly'
            AND starts_at IS NULL AND ends_at IS NULL
            AND day_of_week BETWEEN 1 AND 7
            AND local_start_time IS NOT NULL AND local_end_time IS NOT NULL
            AND local_end_time > local_start_time)
    ),
    CHECK (valid_until IS NULL OR valid_from IS NULL OR valid_until >= valid_from)
);

CREATE INDEX availabilities_user_type_idx ON availabilities (user_id, type);

CREATE TABLE revision_sessions (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id uuid NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    exam_id uuid NOT NULL REFERENCES exams(id) ON DELETE CASCADE,
    concept_id uuid REFERENCES concepts(id) ON DELETE SET NULL,
    status varchar(20) NOT NULL DEFAULT 'planned'
        CHECK (status IN ('planned', 'completed', 'missed', 'cancelled', 'superseded')),
    starts_at timestamptz NOT NULL,
    ends_at timestamptz NOT NULL,
    duration_minutes smallint NOT NULL CHECK (duration_minutes IN (30, 60)),
    priority_score numeric(5,4) NOT NULL CHECK (priority_score BETWEEN 0 AND 1),
    priority_error numeric(5,4) NOT NULL CHECK (priority_error BETWEEN 0 AND 1),
    priority_urgency numeric(5,4) NOT NULL CHECK (priority_urgency BETWEEN 0 AND 1),
    priority_recency numeric(5,4) NOT NULL CHECK (priority_recency BETWEEN 0 AND 1),
    rescheduled_from_id uuid REFERENCES revision_sessions(id) ON DELETE SET NULL,
    completed_at timestamptz,
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now(),
    CHECK (ends_at > starts_at),
    CHECK (duration_minutes = (extract(epoch FROM (ends_at - starts_at)) / 60)::integer),
    CHECK ((status = 'completed' AND completed_at IS NOT NULL) OR status <> 'completed'),
    EXCLUDE USING gist (
        user_id WITH =,
        tstzrange(starts_at, ends_at, '[)') WITH &&
    ) WHERE (status = 'planned')
);

CREATE INDEX revision_sessions_user_date_idx ON revision_sessions (user_id, starts_at);
CREATE INDEX revision_sessions_exam_status_idx ON revision_sessions (exam_id, status);

CREATE TABLE question_reports (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    question_id uuid NOT NULL REFERENCES questions(id) ON DELETE RESTRICT,
    reported_by uuid NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    reason text NOT NULL CHECK (length(btrim(reason)) > 0),
    status varchar(20) NOT NULL DEFAULT 'open'
        CHECK (status IN ('open', 'in_review', 'resolved', 'rejected')),
    handled_by uuid REFERENCES users(id) ON DELETE SET NULL,
    admin_note text,
    handled_at timestamptz,
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now(),
    CHECK (
        status IN ('open', 'in_review')
        OR (handled_by IS NOT NULL AND handled_at IS NOT NULL)
    )
);

CREATE UNIQUE INDEX question_reports_one_open_per_user
    ON question_reports (question_id, reported_by)
    WHERE status IN ('open', 'in_review');
CREATE INDEX question_reports_status_created_idx ON question_reports (status, created_at);

CREATE TABLE audit_actions (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    admin_id uuid NOT NULL REFERENCES users(id) ON DELETE RESTRICT,
    action_type varchar(100) NOT NULL CHECK (length(btrim(action_type)) > 0),
    target_type varchar(100) NOT NULL CHECK (length(btrim(target_type)) > 0),
    target_id uuid NOT NULL,
    details jsonb NOT NULL DEFAULT '{}'::jsonb,
    ip_address inet,
    created_at timestamptz NOT NULL DEFAULT now()
);

CREATE INDEX audit_actions_admin_created_idx ON audit_actions (admin_id, created_at DESC);
CREATE INDEX audit_actions_target_idx ON audit_actions (target_type, target_id);

CREATE TABLE conversations (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id uuid NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    subject_id uuid NOT NULL REFERENCES subjects(id) ON DELETE CASCADE,
    title varchar(255),
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now(),
    archived_at timestamptz
);

CREATE INDEX conversations_user_updated_idx ON conversations (user_id, updated_at DESC);

CREATE TABLE messages (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    conversation_id uuid NOT NULL REFERENCES conversations(id) ON DELETE CASCADE,
    role varchar(20) NOT NULL CHECK (role IN ('user', 'assistant', 'system')),
    content text NOT NULL CHECK (length(btrim(content)) > 0),
    sequence_number integer NOT NULL CHECK (sequence_number >= 1),
    ai_generation_id uuid REFERENCES ai_generations(id) ON DELETE SET NULL,
    created_at timestamptz NOT NULL DEFAULT now(),
    UNIQUE (conversation_id, sequence_number)
);

CREATE INDEX messages_conversation_created_idx ON messages (conversation_id, created_at);

CREATE TABLE message_sources (
    message_id uuid NOT NULL REFERENCES messages(id) ON DELETE CASCADE,
    source_passage_id uuid NOT NULL REFERENCES source_passages(id) ON DELETE RESTRICT,
    citation_order smallint NOT NULL CHECK (citation_order >= 1),
    quote_start integer,
    quote_end integer,
    created_at timestamptz NOT NULL DEFAULT now(),
    PRIMARY KEY (message_id, source_passage_id),
    UNIQUE (message_id, citation_order),
    CHECK (quote_start IS NULL OR quote_start >= 0),
    CHECK (quote_end IS NULL OR (quote_start IS NOT NULL AND quote_end > quote_start))
);

CREATE INDEX message_sources_passage_idx ON message_sources (source_passage_id);

CREATE TABLE revision_sheets (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id uuid NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    subject_id uuid NOT NULL REFERENCES subjects(id) ON DELETE CASCADE,
    concept_id uuid REFERENCES concepts(id) ON DELETE SET NULL,
    title varchar(255) NOT NULL CHECK (length(btrim(title)) > 0),
    content text NOT NULL CHECK (length(btrim(content)) > 0),
    ai_generation_id uuid REFERENCES ai_generations(id) ON DELETE SET NULL,
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now()
);

CREATE INDEX revision_sheets_user_subject_idx
    ON revision_sheets (user_id, subject_id, updated_at DESC);

CREATE TABLE revision_sheet_sources (
    revision_sheet_id uuid NOT NULL REFERENCES revision_sheets(id) ON DELETE CASCADE,
    source_passage_id uuid NOT NULL REFERENCES source_passages(id) ON DELETE RESTRICT,
    citation_order smallint NOT NULL CHECK (citation_order >= 1),
    created_at timestamptz NOT NULL DEFAULT now(),
    PRIMARY KEY (revision_sheet_id, source_passage_id),
    UNIQUE (revision_sheet_id, citation_order)
);

CREATE INDEX revision_sheet_sources_passage_idx ON revision_sheet_sources (source_passage_id);

-- Tables techniques Laravel : queue requise pour extraction PDF et appels IA asynchrones.
CREATE TABLE jobs (
    id bigserial PRIMARY KEY,
    queue varchar(255) NOT NULL,
    payload text NOT NULL,
    attempts smallint NOT NULL CHECK (attempts >= 0),
    reserved_at bigint,
    available_at bigint NOT NULL,
    created_at bigint NOT NULL
);

CREATE INDEX jobs_queue_idx ON jobs (queue);

CREATE TABLE job_batches (
    id varchar(255) PRIMARY KEY,
    name varchar(255) NOT NULL,
    total_jobs integer NOT NULL CHECK (total_jobs >= 0),
    pending_jobs integer NOT NULL CHECK (pending_jobs >= 0),
    failed_jobs integer NOT NULL CHECK (failed_jobs >= 0),
    failed_job_ids text NOT NULL,
    options text,
    cancelled_at bigint,
    created_at bigint NOT NULL,
    finished_at bigint
);

CREATE TABLE failed_jobs (
    id bigserial PRIMARY KEY,
    uuid varchar(255) NOT NULL UNIQUE,
    connection text NOT NULL,
    queue text NOT NULL,
    payload text NOT NULL,
    exception text NOT NULL,
    failed_at timestamptz NOT NULL DEFAULT now()
);

COMMIT;
