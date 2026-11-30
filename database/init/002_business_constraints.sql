BEGIN;

-- Fichier figé : la baseline Alembic 20261129_0001 l'exécute tel quel.
-- Ne plus le modifier après le merge ; toute évolution du schéma passe par
-- une nouvelle migration Alembic.

CREATE OR REPLACE FUNCTION set_updated_at()
RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
    NEW.updated_at := now();
    RETURN NEW;
END;
$$;

DO $$
DECLARE
    table_name text;
BEGIN
    FOREACH table_name IN ARRAY ARRAY[
        'users', 'subjects', 'course_documents', 'concepts', 'assessments',
        'questions', 'attempts', 'attempt_answers', 'concept_masteries',
        'exams', 'availabilities', 'revision_sessions', 'question_reports',
        'conversations', 'revision_sheets'
    ]
    LOOP
        EXECUTE format(
            'CREATE TRIGGER %I_set_updated_at BEFORE UPDATE ON %I '
            'FOR EACH ROW EXECUTE FUNCTION set_updated_at()',
            table_name, table_name
        );
    END LOOP;
END;
$$;

CREATE OR REPLACE FUNCTION enforce_subject_ownership()
RETURNS trigger LANGUAGE plpgsql AS $$
DECLARE
    owner_id uuid;
BEGIN
    SELECT user_id INTO owner_id FROM subjects WHERE id = NEW.subject_id;
    IF owner_id IS DISTINCT FROM NEW.user_id THEN
        RAISE EXCEPTION 'Subject % does not belong to user %', NEW.subject_id, NEW.user_id;
    END IF;
    RETURN NEW;
END;
$$;

CREATE TRIGGER exams_subject_owner
BEFORE INSERT OR UPDATE OF user_id, subject_id ON exams
FOR EACH ROW EXECUTE FUNCTION enforce_subject_ownership();

CREATE TRIGGER conversations_subject_owner
BEFORE INSERT OR UPDATE OF user_id, subject_id ON conversations
FOR EACH ROW EXECUTE FUNCTION enforce_subject_ownership();

CREATE TRIGGER revision_sheets_subject_owner
BEFORE INSERT OR UPDATE OF user_id, subject_id ON revision_sheets
FOR EACH ROW EXECUTE FUNCTION enforce_subject_ownership();

CREATE OR REPLACE FUNCTION enforce_document_owner()
RETURNS trigger LANGUAGE plpgsql AS $$
DECLARE
    owner_id uuid;
BEGIN
    SELECT user_id INTO owner_id FROM subjects WHERE id = NEW.subject_id;
    IF owner_id IS DISTINCT FROM NEW.uploaded_by THEN
        RAISE EXCEPTION 'Uploader % does not own subject %', NEW.uploaded_by, NEW.subject_id;
    END IF;
    RETURN NEW;
END;
$$;

CREATE TRIGGER course_documents_owner
BEFORE INSERT OR UPDATE OF subject_id, uploaded_by ON course_documents
FOR EACH ROW EXECUTE FUNCTION enforce_document_owner();

CREATE OR REPLACE FUNCTION enforce_assessment_creator()
RETURNS trigger LANGUAGE plpgsql AS $$
DECLARE
    owner_id uuid;
BEGIN
    SELECT user_id INTO owner_id FROM subjects WHERE id = NEW.subject_id;
    IF owner_id IS DISTINCT FROM NEW.created_by THEN
        RAISE EXCEPTION 'Assessment creator % does not own subject %', NEW.created_by, NEW.subject_id;
    END IF;
    RETURN NEW;
END;
$$;

CREATE TRIGGER assessments_creator_owner
BEFORE INSERT OR UPDATE OF subject_id, created_by ON assessments
FOR EACH ROW EXECUTE FUNCTION enforce_assessment_creator();

CREATE OR REPLACE FUNCTION enforce_assessment_document_subject()
RETURNS trigger LANGUAGE plpgsql AS $$
DECLARE
    assessment_subject uuid;
    document_subject uuid;
BEGIN
    SELECT subject_id INTO assessment_subject FROM assessments WHERE id = NEW.assessment_id;
    SELECT subject_id INTO document_subject FROM course_documents WHERE id = NEW.document_id;
    IF assessment_subject IS DISTINCT FROM document_subject THEN
        RAISE EXCEPTION 'Assessment and document must belong to the same subject';
    END IF;
    RETURN NEW;
END;
$$;

CREATE TRIGGER assessment_documents_same_subject
BEFORE INSERT OR UPDATE ON assessment_documents
FOR EACH ROW EXECUTE FUNCTION enforce_assessment_document_subject();

CREATE OR REPLACE FUNCTION enforce_question_concept_subject()
RETURNS trigger LANGUAGE plpgsql AS $$
DECLARE
    assessment_subject uuid;
    concept_subject uuid;
BEGIN
    IF NEW.concept_id IS NULL THEN
        RETURN NEW;
    END IF;
    SELECT subject_id INTO assessment_subject FROM assessments WHERE id = NEW.assessment_id;
    SELECT subject_id INTO concept_subject FROM concepts WHERE id = NEW.concept_id;
    IF assessment_subject IS DISTINCT FROM concept_subject THEN
        RAISE EXCEPTION 'Question concept and assessment must belong to the same subject';
    END IF;
    RETURN NEW;
END;
$$;

CREATE TRIGGER questions_same_subject
BEFORE INSERT OR UPDATE OF assessment_id, concept_id ON questions
FOR EACH ROW EXECUTE FUNCTION enforce_question_concept_subject();

CREATE OR REPLACE FUNCTION enforce_published_assessment_immutable()
RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
    -- Une évaluation archivée reste figée comme une évaluation publiée : sinon,
    -- archiver puis supprimer (ou repasser en brouillon) emporterait ses tentatives.
    IF OLD.status IN ('published', 'archived') THEN
        IF TG_OP = 'DELETE' THEN
            -- Une cascade RGPD depuis le compte, la matière ou une version parente
            -- doit pouvoir supprimer tout le graphe. Une suppression directe reste interdite.
            IF NOT EXISTS (SELECT 1 FROM subjects WHERE id = OLD.subject_id)
                OR NOT EXISTS (SELECT 1 FROM users WHERE id = OLD.created_by)
                OR (
                    OLD.parent_assessment_id IS NOT NULL
                    AND NOT EXISTS (
                        SELECT 1 FROM assessments WHERE id = OLD.parent_assessment_id
                    )
                ) THEN
                RETURN OLD;
            END IF;
            RAISE EXCEPTION 'Published or archived assessments cannot be deleted';
        END IF;
        IF NEW.status NOT IN ('published', 'archived') THEN
            RAISE EXCEPTION 'Published or archived assessments cannot go back to draft';
        END IF;
        IF NEW.subject_id IS DISTINCT FROM OLD.subject_id
            OR NEW.type IS DISTINCT FROM OLD.type
            OR NEW.title IS DISTINCT FROM OLD.title
            OR NEW.instructions IS DISTINCT FROM OLD.instructions
            OR NEW.duration_minutes IS DISTINCT FROM OLD.duration_minutes
            OR NEW.version IS DISTINCT FROM OLD.version
            OR NEW.parent_assessment_id IS DISTINCT FROM OLD.parent_assessment_id
            OR NEW.question_count IS DISTINCT FROM OLD.question_count
            OR NEW.created_by IS DISTINCT FROM OLD.created_by THEN
            RAISE EXCEPTION 'Published assessment content is immutable';
        END IF;
    END IF;
    IF TG_OP = 'DELETE' THEN
        RETURN OLD;
    END IF;
    RETURN NEW;
END;
$$;

CREATE TRIGGER assessments_immutable_after_publish
BEFORE UPDATE OR DELETE ON assessments
FOR EACH ROW EXECUTE FUNCTION enforce_published_assessment_immutable();

CREATE OR REPLACE FUNCTION prevent_published_child_change()
RETURNS trigger LANGUAGE plpgsql AS $$
DECLARE
    target_assessment uuid;
    target_status text;
BEGIN
    IF TG_TABLE_NAME = 'questions' THEN
        IF TG_OP = 'DELETE' THEN
            IF NOT EXISTS (SELECT 1 FROM assessments WHERE id = OLD.assessment_id) THEN
                RETURN OLD;
            END IF;
            target_assessment := OLD.assessment_id;
        ELSE
            IF TG_OP = 'UPDATE'
                AND OLD.concept_id IS NOT NULL
                AND NEW.concept_id IS NULL
                AND NOT EXISTS (SELECT 1 FROM concepts WHERE id = OLD.concept_id) THEN
                RETURN NEW;
            END IF;
            target_assessment := NEW.assessment_id;
        END IF;
    ELSIF TG_TABLE_NAME = 'assessment_documents' THEN
        IF TG_OP = 'DELETE' THEN
            IF NOT EXISTS (SELECT 1 FROM assessments WHERE id = OLD.assessment_id)
                OR NOT EXISTS (
                    SELECT 1 FROM course_documents WHERE id = OLD.document_id
                ) THEN
                RETURN OLD;
            END IF;
            target_assessment := OLD.assessment_id;
        ELSE
            target_assessment := NEW.assessment_id;
        END IF;
    ELSIF TG_TABLE_NAME = 'question_choices' THEN
        IF TG_OP = 'DELETE'
            AND NOT EXISTS (SELECT 1 FROM questions WHERE id = OLD.question_id) THEN
            RETURN OLD;
        END IF;
        SELECT assessment_id INTO target_assessment
        FROM questions WHERE id = CASE WHEN TG_OP = 'DELETE' THEN OLD.question_id ELSE NEW.question_id END;
    ELSIF TG_TABLE_NAME = 'question_sources' THEN
        IF TG_OP = 'DELETE'
            AND (
                NOT EXISTS (SELECT 1 FROM questions WHERE id = OLD.question_id)
                OR NOT EXISTS (
                    SELECT 1 FROM source_passages WHERE id = OLD.source_passage_id
                )
            ) THEN
            RETURN OLD;
        END IF;
        SELECT assessment_id INTO target_assessment
        FROM questions WHERE id = CASE WHEN TG_OP = 'DELETE' THEN OLD.question_id ELSE NEW.question_id END;
    END IF;

    SELECT status INTO target_status FROM assessments WHERE id = target_assessment;
    IF target_status IN ('published', 'archived') THEN
        RAISE EXCEPTION 'Children of a published or archived assessment are immutable';
    END IF;
    IF TG_OP = 'DELETE' THEN
        RETURN OLD;
    END IF;
    RETURN NEW;
END;
$$;

CREATE TRIGGER questions_immutable_after_publish
BEFORE INSERT OR UPDATE OR DELETE ON questions
FOR EACH ROW EXECUTE FUNCTION prevent_published_child_change();
CREATE TRIGGER choices_immutable_after_publish
BEFORE INSERT OR UPDATE OR DELETE ON question_choices
FOR EACH ROW EXECUTE FUNCTION prevent_published_child_change();
CREATE TRIGGER question_sources_immutable_after_publish
BEFORE INSERT OR UPDATE OR DELETE ON question_sources
FOR EACH ROW EXECUTE FUNCTION prevent_published_child_change();
CREATE TRIGGER assessment_documents_immutable_after_publish
BEFORE INSERT OR UPDATE OR DELETE ON assessment_documents
FOR EACH ROW EXECUTE FUNCTION prevent_published_child_change();

CREATE OR REPLACE FUNCTION validate_assessment_publication()
RETURNS trigger LANGUAGE plpgsql AS $$
DECLARE
    actual_questions integer;
    invalid_questions integer;
BEGIN
    IF NEW.status = 'published' AND OLD.status IS DISTINCT FROM 'published' THEN
        SELECT count(*) INTO actual_questions FROM questions WHERE assessment_id = NEW.id;
        IF actual_questions < 1 OR actual_questions <> NEW.question_count THEN
            RAISE EXCEPTION 'Published assessment question_count must match a non-empty question set';
        END IF;

        SELECT count(*) INTO invalid_questions
        FROM questions q
        LEFT JOIN LATERAL (
            SELECT count(*) AS total, count(*) FILTER (WHERE is_correct) AS correct
            FROM question_choices qc WHERE qc.question_id = q.id
        ) counts ON true
        WHERE q.assessment_id = NEW.id
          AND (counts.total < 2
            OR (q.type = 'single_choice' AND counts.correct <> 1)
            OR (q.type = 'multiple_choice' AND counts.correct < 1));

        IF invalid_questions > 0 THEN
            RAISE EXCEPTION 'Assessment has questions with invalid choices';
        END IF;
    END IF;
    RETURN NEW;
END;
$$;

CREATE TRIGGER assessments_validate_publication
BEFORE UPDATE OF status ON assessments
FOR EACH ROW EXECUTE FUNCTION validate_assessment_publication();

CREATE OR REPLACE FUNCTION enforce_attempt_rules()
RETURNS trigger LANGUAGE plpgsql AS $$
DECLARE
    assessment_row assessments%ROWTYPE;
    owner_id uuid;
BEGIN
    SELECT * INTO assessment_row FROM assessments WHERE id = NEW.assessment_id;
    SELECT user_id INTO owner_id FROM subjects WHERE id = assessment_row.subject_id;
    IF assessment_row.status <> 'published' THEN
        RAISE EXCEPTION 'Attempts require a published assessment';
    END IF;
    IF owner_id IS DISTINCT FROM NEW.user_id THEN
        RAISE EXCEPTION 'User cannot attempt an assessment owned by another user';
    END IF;
    IF assessment_row.type = 'mock_exam' THEN
        IF NEW.expires_at IS NULL THEN
            NEW.expires_at := NEW.started_at + make_interval(mins => assessment_row.duration_minutes);
        END IF;
    ELSIF NEW.expires_at IS NOT NULL THEN
        RAISE EXCEPTION 'A quiz attempt must not have an expiration time';
    END IF;
    RETURN NEW;
END;
$$;

CREATE TRIGGER attempts_validate
BEFORE INSERT OR UPDATE OF user_id, assessment_id, started_at, expires_at ON attempts
FOR EACH ROW EXECUTE FUNCTION enforce_attempt_rules();

CREATE OR REPLACE FUNCTION enforce_attempt_answer_question()
RETURNS trigger LANGUAGE plpgsql AS $$
DECLARE
    attempt_assessment uuid;
    question_assessment uuid;
BEGIN
    SELECT assessment_id INTO attempt_assessment FROM attempts WHERE id = NEW.attempt_id;
    SELECT assessment_id INTO question_assessment FROM questions WHERE id = NEW.question_id;
    IF attempt_assessment IS DISTINCT FROM question_assessment THEN
        RAISE EXCEPTION 'Answer question does not belong to attempt assessment';
    END IF;
    RETURN NEW;
END;
$$;

CREATE TRIGGER attempt_answers_same_assessment
BEFORE INSERT OR UPDATE OF attempt_id, question_id ON attempt_answers
FOR EACH ROW EXECUTE FUNCTION enforce_attempt_answer_question();

CREATE OR REPLACE FUNCTION prevent_finished_attempt_answer_change()
RETURNS trigger LANGUAGE plpgsql AS $$
DECLARE
    target_attempt uuid;
    target_status text;
BEGIN
    target_attempt := CASE WHEN TG_OP = 'DELETE' THEN OLD.attempt_id ELSE NEW.attempt_id END;
    SELECT status INTO target_status FROM attempts WHERE id = target_attempt;

    -- La ligne parente n'existe plus pendant une cascade d'effacement RGPD.
    IF target_status IS NULL THEN
        IF TG_OP = 'DELETE' THEN RETURN OLD; END IF;
        RETURN NEW;
    END IF;
    IF target_status <> 'in_progress' THEN
        RAISE EXCEPTION 'Answers of a finished attempt are immutable';
    END IF;
    IF TG_OP = 'DELETE' THEN RETURN OLD; END IF;
    RETURN NEW;
END;
$$;

CREATE TRIGGER attempt_answers_immutable_after_finish
BEFORE INSERT OR UPDATE OR DELETE ON attempt_answers
FOR EACH ROW EXECUTE FUNCTION prevent_finished_attempt_answer_change();

CREATE OR REPLACE FUNCTION prevent_finished_attempt_choice_change()
RETURNS trigger LANGUAGE plpgsql AS $$
DECLARE
    target_answer uuid;
    target_status text;
BEGIN
    target_answer := CASE
        WHEN TG_OP = 'DELETE' THEN OLD.attempt_answer_id
        ELSE NEW.attempt_answer_id
    END;
    SELECT a.status INTO target_status
    FROM attempt_answers aa
    JOIN attempts a ON a.id = aa.attempt_id
    WHERE aa.id = target_answer;

    -- La réponse ou la tentative n'existe plus pendant une cascade autorisée.
    IF target_status IS NULL THEN
        IF TG_OP = 'DELETE' THEN RETURN OLD; END IF;
        RETURN NEW;
    END IF;
    IF target_status <> 'in_progress' THEN
        RAISE EXCEPTION 'Choices of a finished attempt are immutable';
    END IF;
    IF TG_OP = 'DELETE' THEN RETURN OLD; END IF;
    RETURN NEW;
END;
$$;

CREATE TRIGGER attempt_answer_choices_immutable_after_finish
BEFORE INSERT OR UPDATE OR DELETE ON attempt_answer_choices
FOR EACH ROW EXECUTE FUNCTION prevent_finished_attempt_choice_change();

CREATE OR REPLACE FUNCTION enforce_answer_choice_question()
RETURNS trigger LANGUAGE plpgsql AS $$
DECLARE
    answer_question uuid;
    choice_question uuid;
    answer_question_type text;
    selected_count integer;
BEGIN
    SELECT aa.question_id, q.type INTO answer_question, answer_question_type
    FROM attempt_answers aa JOIN questions q ON q.id = aa.question_id
    WHERE aa.id = NEW.attempt_answer_id;
    SELECT question_id INTO choice_question FROM question_choices WHERE id = NEW.choice_id;
    IF answer_question IS DISTINCT FROM choice_question THEN
        RAISE EXCEPTION 'Selected choice does not belong to answered question';
    END IF;
    IF answer_question_type = 'single_choice' THEN
        IF TG_OP = 'UPDATE' THEN
            SELECT count(*) INTO selected_count
            FROM attempt_answer_choices
            WHERE attempt_answer_id = NEW.attempt_answer_id
              AND (attempt_answer_id, choice_id)
                    <> (OLD.attempt_answer_id, OLD.choice_id);
        ELSE
            SELECT count(*) INTO selected_count
            FROM attempt_answer_choices
            WHERE attempt_answer_id = NEW.attempt_answer_id;
        END IF;
        IF selected_count >= 1 THEN
            RAISE EXCEPTION 'Single-choice answer accepts only one selected choice';
        END IF;
    END IF;
    RETURN NEW;
END;
$$;

CREATE TRIGGER attempt_answer_choices_validate
BEFORE INSERT OR UPDATE ON attempt_answer_choices
FOR EACH ROW EXECUTE FUNCTION enforce_answer_choice_question();

CREATE OR REPLACE FUNCTION enforce_concept_user_ownership()
RETURNS trigger LANGUAGE plpgsql AS $$
DECLARE
    owner_id uuid;
BEGIN
    SELECT s.user_id INTO owner_id
    FROM concepts c JOIN subjects s ON s.id = c.subject_id
    WHERE c.id = NEW.concept_id;
    IF owner_id IS DISTINCT FROM NEW.user_id THEN
        RAISE EXCEPTION 'Concept does not belong to user';
    END IF;
    RETURN NEW;
END;
$$;

CREATE TRIGGER concept_masteries_owner
BEFORE INSERT OR UPDATE OF user_id, concept_id ON concept_masteries
FOR EACH ROW EXECUTE FUNCTION enforce_concept_user_ownership();

CREATE OR REPLACE FUNCTION enforce_revision_session_rules()
RETURNS trigger LANGUAGE plpgsql AS $$
DECLARE
    exam_row exams%ROWTYPE;
    concept_subject uuid;
    available boolean;
BEGIN
    SELECT * INTO exam_row FROM exams WHERE id = NEW.exam_id;
    -- Pendant une cascade de suppression d'une matière ou d'un compte,
    -- le concept peut être mis à NULL après la disparition de l'examen parent.
    -- La séance sera ensuite supprimée par sa propre clé étrangère.
    IF NOT FOUND THEN
        RETURN NEW;
    END IF;
    IF exam_row.user_id IS DISTINCT FROM NEW.user_id THEN
        RAISE EXCEPTION 'Revision session exam does not belong to user';
    END IF;
    IF NEW.ends_at > exam_row.exam_at THEN
        RAISE EXCEPTION 'Revision session must finish before the exam';
    END IF;
    IF NEW.concept_id IS NOT NULL THEN
        SELECT subject_id INTO concept_subject FROM concepts WHERE id = NEW.concept_id;
        IF concept_subject IS DISTINCT FROM exam_row.subject_id THEN
            RAISE EXCEPTION 'Revision concept must belong to exam subject';
        END IF;
    END IF;

    IF NEW.status = 'planned' THEN
        SELECT EXISTS (
            SELECT 1 FROM availabilities a
            JOIN users u ON u.id = a.user_id
            WHERE a.user_id = NEW.user_id
              AND (
                (a.type = 'one_time' AND NEW.starts_at >= a.starts_at AND NEW.ends_at <= a.ends_at)
                OR
                (a.type = 'weekly'
                  AND extract(isodow FROM NEW.starts_at AT TIME ZONE u.timezone) = a.day_of_week
                  AND (NEW.starts_at AT TIME ZONE u.timezone)::time >= a.local_start_time
                  AND (NEW.ends_at AT TIME ZONE u.timezone)::time <= a.local_end_time
                  AND (a.valid_from IS NULL OR (NEW.starts_at AT TIME ZONE u.timezone)::date >= a.valid_from)
                  AND (a.valid_until IS NULL OR (NEW.ends_at AT TIME ZONE u.timezone)::date <= a.valid_until))
              )
        ) INTO available;
        IF NOT available THEN
            RAISE EXCEPTION 'Revision session is outside declared availability';
        END IF;
    END IF;
    RETURN NEW;
END;
$$;

CREATE TRIGGER revision_sessions_validate
BEFORE INSERT OR UPDATE OF user_id, exam_id, concept_id, status, starts_at, ends_at ON revision_sessions
FOR EACH ROW EXECUTE FUNCTION enforce_revision_session_rules();

CREATE OR REPLACE FUNCTION enforce_report_admin()
RETURNS trigger LANGUAGE plpgsql AS $$
DECLARE
    handler_role text;
BEGIN
    IF NEW.handled_by IS NOT NULL THEN
        SELECT role INTO handler_role FROM users WHERE id = NEW.handled_by;
        IF handler_role IS DISTINCT FROM 'admin' THEN
            RAISE EXCEPTION 'Report handler must be an administrator';
        END IF;
    END IF;
    RETURN NEW;
END;
$$;

CREATE TRIGGER question_reports_admin_handler
BEFORE INSERT OR UPDATE OF handled_by ON question_reports
FOR EACH ROW EXECUTE FUNCTION enforce_report_admin();

CREATE OR REPLACE FUNCTION enforce_audit_admin()
RETURNS trigger LANGUAGE plpgsql AS $$
DECLARE
    actor_role text;
BEGIN
    SELECT role INTO actor_role FROM users WHERE id = NEW.admin_id;
    IF actor_role IS DISTINCT FROM 'admin' THEN
        RAISE EXCEPTION 'Audit actor must be an administrator';
    END IF;
    RETURN NEW;
END;
$$;

-- Le journal d'audit ne disparaît jamais, même avec le compte de l'admin :
-- admin_id est en RESTRICT, un compte admin qui a agi se désactive (is_active).
CREATE OR REPLACE FUNCTION prevent_audit_mutation()
RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
    RAISE EXCEPTION 'Audit actions are append-only';
END;
$$;

CREATE TRIGGER audit_actions_admin_only
BEFORE INSERT ON audit_actions
FOR EACH ROW EXECUTE FUNCTION enforce_audit_admin();
CREATE TRIGGER audit_actions_append_only
BEFORE UPDATE OR DELETE ON audit_actions
FOR EACH ROW EXECUTE FUNCTION prevent_audit_mutation();

CREATE OR REPLACE FUNCTION enforce_message_source_rules()
RETURNS trigger LANGUAGE plpgsql AS $$
DECLARE
    message_role_value text;
    conversation_subject uuid;
    passage_subject uuid;
BEGIN
    SELECT m.role, c.subject_id INTO message_role_value, conversation_subject
    FROM messages m JOIN conversations c ON c.id = m.conversation_id
    WHERE m.id = NEW.message_id;
    SELECT cd.subject_id INTO passage_subject
    FROM source_passages sp JOIN course_documents cd ON cd.id = sp.document_id
    WHERE sp.id = NEW.source_passage_id;
    IF message_role_value IS DISTINCT FROM 'assistant' THEN
        RAISE EXCEPTION 'Only assistant messages can cite sources';
    END IF;
    IF conversation_subject IS DISTINCT FROM passage_subject THEN
        RAISE EXCEPTION 'Message source must belong to conversation subject';
    END IF;
    RETURN NEW;
END;
$$;

CREATE TRIGGER message_sources_validate
BEFORE INSERT OR UPDATE ON message_sources
FOR EACH ROW EXECUTE FUNCTION enforce_message_source_rules();

CREATE OR REPLACE FUNCTION enforce_revision_sheet_concept()
RETURNS trigger LANGUAGE plpgsql AS $$
DECLARE
    concept_subject uuid;
BEGIN
    IF NEW.concept_id IS NOT NULL THEN
        SELECT subject_id INTO concept_subject FROM concepts WHERE id = NEW.concept_id;
        IF concept_subject IS DISTINCT FROM NEW.subject_id THEN
            RAISE EXCEPTION 'Revision sheet concept must belong to its subject';
        END IF;
    END IF;
    RETURN NEW;
END;
$$;

CREATE TRIGGER revision_sheets_concept_subject
BEFORE INSERT OR UPDATE OF subject_id, concept_id ON revision_sheets
FOR EACH ROW EXECUTE FUNCTION enforce_revision_sheet_concept();

CREATE OR REPLACE FUNCTION enforce_revision_sheet_source()
RETURNS trigger LANGUAGE plpgsql AS $$
DECLARE
    sheet_subject uuid;
    passage_subject uuid;
BEGIN
    SELECT subject_id INTO sheet_subject FROM revision_sheets WHERE id = NEW.revision_sheet_id;
    SELECT cd.subject_id INTO passage_subject
    FROM source_passages sp JOIN course_documents cd ON cd.id = sp.document_id
    WHERE sp.id = NEW.source_passage_id;
    IF sheet_subject IS DISTINCT FROM passage_subject THEN
        RAISE EXCEPTION 'Revision sheet source must belong to sheet subject';
    END IF;
    RETURN NEW;
END;
$$;

CREATE TRIGGER revision_sheet_sources_validate
BEFORE INSERT OR UPDATE ON revision_sheet_sources
FOR EACH ROW EXECUTE FUNCTION enforce_revision_sheet_source();

COMMIT;
