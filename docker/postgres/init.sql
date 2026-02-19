-- Auth2X Database Initialization Script

-- Create extensions
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "pgcrypto";

-- Create database roles if needed (for development)
-- CREATE ROLE IF NOT EXISTS auth2x_user WITH LOGIN PASSWORD 'auth2x_pass';
-- GRANT ALL PRIVILEGES ON DATABASE auth2x TO auth2x_user;

-- Log initialization
DO $$
BEGIN
    RAISE NOTICE 'Auth2X database initialized successfully';
END $$;
