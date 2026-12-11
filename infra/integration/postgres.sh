#!/bin/sh
set -eu
psql -v ON_ERROR_STOP=1 --username postgres --dbname qm_test <<SQL
CREATE ROLE qm_test_reader LOGIN PASSWORD '$TEST_READER_PASSWORD';
CREATE ROLE qm_test_writer LOGIN PASSWORD '$TEST_WRITER_PASSWORD';
CREATE SCHEMA university AUTHORIZATION qm_test_writer;
GRANT USAGE ON SCHEMA university TO qm_test_reader;
ALTER DEFAULT PRIVILEGES FOR ROLE qm_test_writer IN SCHEMA university GRANT SELECT ON TABLES TO qm_test_reader;
SQL
