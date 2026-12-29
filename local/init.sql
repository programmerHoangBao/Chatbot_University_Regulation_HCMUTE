-- The PostgreSQL image runs this script once when creating the local volume.
CREATE EXTENSION IF NOT EXISTS vector;

\getenv app_password LOCAL_APP_PASSWORD
CREATE ROLE hcmute LOGIN PASSWORD :'app_password';
CREATE SCHEMA AUTHORIZATION hcmute;
