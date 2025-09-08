-- Database initialization script for AI Learning Notes
-- This script is automatically executed when the database container starts

-- Create database if it doesn't exist
SELECT 'CREATE DATABASE ai_learning_notes'
WHERE NOT EXISTS (SELECT FROM pg_database WHERE datname = 'ai_learning_notes')\gexec

-- Switch to the ai_learning_notes database
\c ai_learning_notes;

-- Create extensions if they don't exist
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "pg_trgm";

-- Create enum types
DO $$ BEGIN
    CREATE TYPE userrole AS ENUM ('ADMIN', 'USER');
EXCEPTION
    WHEN duplicate_object THEN null;
END $$;

DO $$ BEGIN
    CREATE TYPE userstatus AS ENUM ('ACTIVE', 'INACTIVE', 'SUSPENDED', 'PENDING');
EXCEPTION
    WHEN duplicate_object THEN null;
END $$;

-- Create initial admin user function
CREATE OR REPLACE FUNCTION create_initial_admin()
RETURNS void AS
$func$
BEGIN
    -- Insert initial admin user if no users exist
    IF NOT EXISTS (SELECT 1 FROM users LIMIT 1) THEN
        INSERT INTO users (
            email,
            username,
            first_name,
            last_name,
            hashed_password,
            role,
            status,
            learning_preferences,
            ai_settings,
            created_at,
            updated_at
        ) VALUES (
            'admin@ailearning.dev',
            'Administrator',
            'System',
            'Admin',
            '$2b$12$LQv3c1yqBWVHxkd0LHAkCOYz6TtxMQJqhN8/LeQMIjGOUNJOgM8a6', -- hashed 'Admin123!@#'
            'ADMIN'::userrole,
            'ACTIVE'::userstatus,
            '{
                "daily_goal_minutes": 60,
                "reminder_time": "09:00",
                "difficulty_level": "advanced",
                "ai_assistance_level": "comprehensive"
            }'::json,
            '{
                "ai_enabled": true,
                "model_preference": "gpt-4o-mini",
                "response_style": "educational",
                "auto_suggestions": true,
                "context_aware": true,
                "smart_tags": true
            }'::json,
            NOW(),
            NOW()
        );
        
        RAISE NOTICE 'Initial admin user created: admin@ailearning.dev / Admin123!@#';
    END IF;
END
$func$ LANGUAGE plpgsql;

-- Create indexes for better performance
CREATE INDEX IF NOT EXISTS idx_users_email_btree ON users USING btree (email);
CREATE INDEX IF NOT EXISTS idx_users_role_status ON users (role, status);
CREATE INDEX IF NOT EXISTS idx_users_created_at ON users (created_at);

CREATE INDEX IF NOT EXISTS idx_notes_owner_category_status ON notes (owner_id, category, is_archived);
CREATE INDEX IF NOT EXISTS idx_notes_title_gin ON notes USING gin (title gin_trgm_ops);
CREATE INDEX IF NOT EXISTS idx_notes_content_gin ON notes USING gin (content gin_trgm_ops);
CREATE INDEX IF NOT EXISTS idx_notes_tags_gin ON notes USING gin (tags);

CREATE INDEX IF NOT EXISTS idx_chat_messages_user_session ON chat_messages (user_id, session_id);
CREATE INDEX IF NOT EXISTS idx_chat_messages_created_at ON chat_messages (created_at DESC);

CREATE INDEX IF NOT EXISTS idx_chat_sessions_user_active ON chat_sessions (user_id, is_active);
CREATE INDEX IF NOT EXISTS idx_chat_sessions_last_activity ON chat_sessions (last_activity DESC);

-- Create full-text search configuration
CREATE TEXT SEARCH CONFIGURATION IF NOT EXISTS notes_search (COPY = pg_catalog.english);

-- Create function to update note metadata automatically
CREATE OR REPLACE FUNCTION update_note_metadata()
RETURNS TRIGGER AS $$
BEGIN
    -- Update word count and reading time
    NEW.metadata = jsonb_build_object(
        'word_count', array_length(string_to_array(NEW.content, ' '), 1),
        'reading_time_minutes', GREATEST(1, array_length(string_to_array(NEW.content, ' '), 1) / 200),
        'version', COALESCE((NEW.metadata->>'version')::int, 0) + 1,
        'last_reviewed', COALESCE(OLD.metadata->>'last_reviewed', NULL)
    );
    
    NEW.updated_at = NOW();
    
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

-- Create trigger to automatically update note metadata
DROP TRIGGER IF EXISTS trigger_update_note_metadata ON notes;
CREATE TRIGGER trigger_update_note_metadata
    BEFORE INSERT OR UPDATE OF title, content ON notes
    FOR EACH ROW EXECUTE FUNCTION update_note_metadata();

-- Create function to update chat session activity
CREATE OR REPLACE FUNCTION update_chat_session_activity()
RETURNS TRIGGER AS $$
BEGIN
    -- Update the chat session's last_activity and message count
    UPDATE chat_sessions 
    SET 
        last_activity = NOW(),
        context = jsonb_set(
            COALESCE(context, '{}'::jsonb),
            '{total_messages}',
            to_jsonb(COALESCE((context->>'total_messages')::int, 0) + 1)
        )
    WHERE session_id = NEW.session_id AND user_id = NEW.user_id;
    
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

-- Create trigger to update chat session activity
DROP TRIGGER IF EXISTS trigger_update_chat_session_activity ON chat_messages;
CREATE TRIGGER trigger_update_chat_session_activity
    AFTER INSERT ON chat_messages
    FOR EACH ROW EXECUTE FUNCTION update_chat_session_activity();

-- Create function for user statistics
CREATE OR REPLACE FUNCTION get_user_stats()
RETURNS json AS $$
DECLARE
    result json;
BEGIN
    SELECT json_build_object(
        'total_users', (SELECT COUNT(*) FROM users),
        'active_users', (SELECT COUNT(*) FROM users WHERE status = 'ACTIVE'),
        'admin_users', (SELECT COUNT(*) FROM users WHERE role = 'ADMIN'),
        'recent_users', (SELECT COUNT(*) FROM users WHERE created_at >= NOW() - INTERVAL '7 days'),
        'total_notes', (SELECT COUNT(*) FROM notes WHERE is_archived = false),
        'total_chat_messages', (SELECT COUNT(*) FROM chat_messages)
    ) INTO result;
    
    RETURN result;
END;
$$ LANGUAGE plpgsql;

-- Create function for note statistics by user
CREATE OR REPLACE FUNCTION get_user_note_stats(user_id_param int)
RETURNS json AS $$
DECLARE
    result json;
BEGIN
    SELECT json_build_object(
        'total_notes', (
            SELECT COUNT(*) FROM notes 
            WHERE owner_id = user_id_param AND is_archived = false
        ),
        'favorite_notes', (
            SELECT COUNT(*) FROM notes 
            WHERE owner_id = user_id_param AND is_favorite = true AND is_archived = false
        ),
        'categories', (
            SELECT json_object_agg(category, count)
            FROM (
                SELECT COALESCE(category, 'Uncategorized') as category, COUNT(*) as count
                FROM notes 
                WHERE owner_id = user_id_param AND is_archived = false
                GROUP BY category
            ) t
        ),
        'recent_notes', (
            SELECT COUNT(*) FROM notes 
            WHERE owner_id = user_id_param AND created_at >= NOW() - INTERVAL '7 days'
        ),
        'total_words', (
            SELECT COALESCE(SUM((metadata->>'word_count')::int), 0) 
            FROM notes 
            WHERE owner_id = user_id_param AND is_archived = false
        )
    ) INTO result;
    
    RETURN result;
END;
$$ LANGUAGE plpgsql;

-- Create materialized view for search optimization (optional)
CREATE MATERIALIZED VIEW IF NOT EXISTS notes_search_view AS
SELECT 
    id,
    owner_id,
    title,
    content,
    category,
    tags,
    is_archived,
    is_favorite,
    created_at,
    updated_at,
    to_tsvector('notes_search', title || ' ' || content) as search_vector
FROM notes;

-- Create index on search vector
CREATE INDEX IF NOT EXISTS idx_notes_search_vector ON notes_search_view USING gin(search_vector);

-- Create function to refresh search view
CREATE OR REPLACE FUNCTION refresh_notes_search()
RETURNS void AS $$
BEGIN
    REFRESH MATERIALIZED VIEW CONCURRENTLY notes_search_view;
END;
$$ LANGUAGE plpgsql;

-- Create sample categories
INSERT INTO categories (name, description, color) VALUES
    ('Programming', 'Programming languages, frameworks, and development concepts', '#3B82F6'),
    ('Mathematics', 'Mathematical concepts, formulas, and problem solving', '#10B981'),
    ('Science', 'Scientific theories, experiments, and discoveries', '#8B5CF6'),
    ('Languages', 'Foreign language learning and linguistics', '#F59E0B'),
    ('History', 'Historical events, figures, and analysis', '#EF4444'),
    ('Literature', 'Books, authors, and literary analysis', '#6366F1'),
    ('Personal', 'Personal notes and reflections', '#EC4899')
ON CONFLICT (name) DO NOTHING;

-- Grant permissions for application user (if using separate app user)
-- GRANT USAGE ON SCHEMA public TO ailearning_app;
-- GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA public TO ailearning_app;
-- GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA public TO ailearning_app;

RAISE NOTICE 'Database initialization completed successfully';
RAISE NOTICE 'Default admin user: admin@ailearning.dev / Admin123!@#';
RAISE NOTICE 'Application ready for first login';