\set ON_ERROR_STOP on

BEGIN;

DO $$
DECLARE
    missing_tables text[];
BEGIN
    SELECT array_agg(expected.name ORDER BY expected.name)
    INTO missing_tables
    FROM (VALUES
        ('users'), ('password_reset_tokens'), ('user_sessions'), ('personal_access_tokens'),
        ('cache'), ('cache_locks'),
        ('subjects'), ('course_documents'), ('source_passages'),
        ('concepts'), ('concept_aliases'), ('ai_generations'), ('assessments'),
        ('assessment_documents'), ('questions'), ('question_sources'),
        ('question_choices'), ('attempts'), ('attempt_answers'),
        ('attempt_answer_choices'), ('concept_masteries'), ('exams'),
        ('availabilities'), ('revision_sessions'), ('question_reports'),
        ('audit_actions'), ('conversations'), ('messages'), ('message_sources'),
        ('revision_sheets'), ('revision_sheet_sources'), ('jobs'), ('job_batches'), ('failed_jobs')
    ) AS expected(name)
    WHERE to_regclass('public.' || expected.name) IS NULL;

    IF missing_tables IS NOT NULL THEN
        RAISE EXCEPTION 'Missing tables: %', missing_tables;
    END IF;
END;
$$;

DO $$
DECLARE
    student_id uuid := gen_random_uuid();
    other_id uuid := gen_random_uuid();
    admin_id uuid := gen_random_uuid();
    subject_id uuid := gen_random_uuid();
    document_id uuid := gen_random_uuid();
    passage_id uuid := gen_random_uuid();
    concept_id uuid := gen_random_uuid();
    assessment_id uuid := gen_random_uuid();
    question_id uuid := gen_random_uuid();
    correct_choice_id uuid := gen_random_uuid();
    wrong_choice_id uuid := gen_random_uuid();
    exam_id uuid := gen_random_uuid();
    attempt_id uuid := gen_random_uuid();
BEGIN
    INSERT INTO users (id, email, password_hash) VALUES
        (student_id, 'student@example.test', 'hash'),
        (other_id, 'other@example.test', 'hash');
    INSERT INTO users (id, email, password_hash, role)
        VALUES (admin_id, 'admin@example.test', 'hash', 'admin');

    INSERT INTO subjects (id, user_id, name, normalized_name)
        VALUES (subject_id, student_id, 'Bases de données', 'bases de donnees');

    INSERT INTO course_documents (
        id, subject_id, uploaded_by, title, original_filename, storage_key,
        mime_type, size_bytes, sha256, status, page_count, processed_at
    ) VALUES (
        document_id, subject_id, student_id, 'SQL', 'sql.pdf', 'private/sql.pdf',
        'application/pdf', 1000, repeat('a', 64), 'ready', 1, now()
    );

    INSERT INTO source_passages (
        id, document_id, chunk_index, page_start, page_end, content, content_hash
    ) VALUES (passage_id, document_id, 0, 1, 1, 'Contenu SQL', repeat('b', 64));

    INSERT INTO concepts (id, subject_id, label, normalized_label)
        VALUES (concept_id, subject_id, 'Jointures', 'jointures');

    INSERT INTO assessments (
        id, subject_id, type, status, title, question_count, created_by
    ) VALUES (assessment_id, subject_id, 'quiz', 'ready', 'Quiz SQL', 1, student_id);

    INSERT INTO assessment_documents (assessment_id, document_id)
        VALUES (assessment_id, document_id);
    INSERT INTO questions (id, assessment_id, concept_id, position, prompt)
        VALUES (question_id, assessment_id, concept_id, 1, 'Que fait une jointure ?');
    INSERT INTO question_sources (question_id, source_passage_id)
        VALUES (question_id, passage_id);
    INSERT INTO question_choices (id, question_id, position, label, is_correct) VALUES
        (correct_choice_id, question_id, 1, 'Combine des lignes', true),
        (wrong_choice_id, question_id, 2, 'Supprime une table', false);

    UPDATE assessments
    SET status = 'published', published_at = now()
    WHERE id = assessment_id;

    INSERT INTO attempts (id, user_id, assessment_id, question_count)
        VALUES (attempt_id, student_id, assessment_id, 1);

    INSERT INTO exams (id, user_id, subject_id, title, exam_at)
        VALUES (exam_id, student_id, subject_id, 'Examen SQL', now() + interval '7 days');
    INSERT INTO availabilities (user_id, type, starts_at, ends_at)
        VALUES (student_id, 'one_time', now() + interval '1 day', now() + interval '1 day 2 hours');
    INSERT INTO revision_sessions (
        user_id, exam_id, concept_id, starts_at, ends_at, duration_minutes,
        priority_score, priority_error, priority_urgency, priority_recency
    ) VALUES (
        student_id, exam_id, concept_id,
        now() + interval '1 day', now() + interval '1 day 30 minutes', 30,
        0.7, 0.8, 0.6, 0.5
    );

    BEGIN
        INSERT INTO exams (user_id, subject_id, title, exam_at)
            VALUES (other_id, subject_id, 'Invalid ownership', now() + interval '1 day');
        RAISE EXCEPTION 'Ownership constraint did not reject invalid exam';
    EXCEPTION WHEN raise_exception THEN
        IF SQLERRM = 'Ownership constraint did not reject invalid exam' THEN RAISE; END IF;
    END;

    BEGIN
        UPDATE questions SET prompt = 'Forbidden edit' WHERE id = question_id;
        RAISE EXCEPTION 'Published assessment immutability failed';
    EXCEPTION WHEN raise_exception THEN
        IF SQLERRM = 'Published assessment immutability failed' THEN RAISE; END IF;
    END;

    BEGIN
        INSERT INTO revision_sessions (
            user_id, exam_id, concept_id, starts_at, ends_at, duration_minutes,
            priority_score, priority_error, priority_urgency, priority_recency
        ) VALUES (
            student_id, exam_id, concept_id,
            now() + interval '1 day 15 minutes', now() + interval '1 day 45 minutes', 30,
            0.7, 0.8, 0.6, 0.5
        );
        RAISE EXCEPTION 'Overlap constraint did not reject session';
    EXCEPTION WHEN exclusion_violation THEN
        NULL;
    END;
END;
$$;

ROLLBACK;

SELECT 'StudyNova schema contract: OK' AS result;
