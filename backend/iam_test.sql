-- One-time setup for an EMPTY local development database.
CREATE TABLE users (
    user_id serial PRIMARY KEY, asgardeo_id text UNIQUE NOT NULL,
    email text UNIQUE NOT NULL, first_name text NOT NULL, last_name text NOT NULL,
    role text NOT NULL
);
CREATE TABLE teachers (
    teacher_id serial PRIMARY KEY, user_id integer UNIQUE NOT NULL REFERENCES users,
    full_name text NOT NULL
);
CREATE TABLE classrooms (classroom_id serial PRIMARY KEY, teacher_id integer REFERENCES teachers, room_number text);
CREATE TABLE parents (parent_id serial PRIMARY KEY);
CREATE TABLE students (student_id serial PRIMARY KEY, name text, status text, parent_id integer REFERENCES parents, classroom_id integer REFERENCES classrooms);
CREATE TABLE announcements (id serial PRIMARY KEY, title text, created_at timestamp DEFAULT now());
CREATE TABLE calendar_events (id serial PRIMARY KEY, title text, event_date date, event_time text, event_type text);
CREATE TABLE timetable_slots (id serial PRIMARY KEY, day text, time_from text, time_to text, subject text, type text);
CREATE TABLE weekly_notes (id serial PRIMARY KEY, content text);
CREATE TABLE health_profiles (student_id integer PRIMARY KEY REFERENCES students, allergies text, emergency_contact text);
CREATE TABLE emergency_contacts (id serial PRIMARY KEY, name text, phone text, type text, icon text, created_at timestamp DEFAULT now());
CREATE TABLE medication_schedules (schedule_id serial PRIMARY KEY, student_id integer REFERENCES students, medication_name text, dosage text, time_of_day time, current_status text);
CREATE TABLE medication_logs (log_id serial PRIMARY KEY, schedule_id integer REFERENCES medication_schedules, administered_at timestamp, status text, seen_at timestamp, completed_at timestamp, notes text);
CREATE TABLE speech_assessments (id serial PRIMARY KEY, student_id integer REFERENCES students, score numeric, comments text);
CREATE TABLE phonetic_dictionary (word text PRIMARY KEY, phonemes text, target_sound text, difficulty text, category text);
CREATE TABLE media_assets (file_url text, asset_type text, search_query text, student_id integer);
CREATE TABLE revision_games (game_id serial PRIMARY KEY, teacher_id integer REFERENCES teachers, title text, instructions text, image_urls jsonb, created_at timestamp DEFAULT now());
CREATE TABLE revision_scores (student_id integer REFERENCES students, game_id integer REFERENCES revision_games, score integer);
CREATE TABLE lesson_plan (id text PRIMARY KEY, title text, description text, cover_image text, is_completed boolean DEFAULT false, created_at timestamp DEFAULT now(), updated_at timestamp DEFAULT now());
CREATE TABLE lesson_items (id text PRIMARY KEY, lesson_id text REFERENCES lesson_plan ON DELETE CASCADE, item_name text, spoken_text text, image_url text, display_order integer, created_at timestamp DEFAULT now());
