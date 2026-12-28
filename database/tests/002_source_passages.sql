
\set ON_ERROR_STOP on

BEGIN;

DO $$
DECLARE
    v_user uuid := gen_random_uuid();
    v_subject uuid := gen_random_uuid();
    v_document uuid := gen_random_uuid();
BEGIN

    -- Créer des données temporaires de test
    INSERT INTO users (id, email, password_hash)
    VALUES (
        v_user,
        'test-' || v_user::text || '@example.test',
        'test-hash'
    );

    INSERT INTO subjects (
        id, user_id, name, normalized_name
    )
    VALUES (
        v_subject, v_user, 'Test SQL', 'test sql'
    );

    INSERT INTO course_documents (
        id, subject_id, uploaded_by, title,
        original_filename, storage_key,
        mime_type, size_bytes, sha256
    )
    VALUES (
        v_document, v_subject, v_user, 'Cours test',
        'cours.pdf', 'tests/' || v_document::text,
        'application/pdf', 1024, repeat('a', 64)
    );

    -- Test 1 : passage valide
    INSERT INTO source_passages (
        document_id, chunk_index,
        page_start, page_end,
        content, content_hash
    )
    VALUES (
        v_document, 0,
        1, 2,
        'Introduction aux bases de données',
        repeat('b', 64)
    );

    -- Test 2 : refuser une plage de pages invalide
    BEGIN
        INSERT INTO source_passages (
            document_id, chunk_index,
            page_start, page_end,
            content, content_hash
        )
        VALUES (
            v_document, 1,
            5, 2,
            'Passage invalide',
            repeat('c', 64)
        );

        RAISE EXCEPTION 'ECHEC : pages invalides acceptées';

    EXCEPTION
        WHEN check_violation THEN NULL;
    END;

    -- Test 3 : refuser deux passages avec le même index
    BEGIN
        INSERT INTO source_passages (
            document_id, chunk_index,
            page_start, page_end,
            content, content_hash
        )
        VALUES (
            v_document, 0,
            3, 3,
            'Passage en double',
            repeat('d', 64)
        );

        RAISE EXCEPTION 'ECHEC : doublon accepté';

    EXCEPTION
        WHEN unique_violation THEN NULL;
    END;

END;
$$;

ROLLBACK;

SELECT 'Tests source_passages : OK' AS resultat;
