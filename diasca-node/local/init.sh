#!/bin/bash
set -eu
psql -v ON_ERROR_STOP=1 --username postgres --dbname diasca_node <<'SQL'
\getenv pass APP_PASSWORD
CREATE EXTENSION IF NOT EXISTS postgis;
CREATE EXTENSION IF NOT EXISTS pgcrypto;
CREATE ROLE diasca_app LOGIN PASSWORD :'pass';
CREATE SCHEMA diasca AUTHORIZATION diasca_app;
ALTER ROLE diasca_app IN DATABASE diasca_node SET search_path = diasca, public;
SQL
