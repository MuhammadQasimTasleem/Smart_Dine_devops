-- Runs automatically only when PostgreSQL initializes an empty data volume.
-- Django migrations create and manage all application tables.
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
