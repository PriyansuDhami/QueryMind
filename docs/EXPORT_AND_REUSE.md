# Creating tables, mapping them, and using the data elsewhere

## Tested workflow

Create a personal SQLite workspace in Settings and select it in the database selector. In SQL Workspace, write a `CREATE TABLE` statement, choose **Review & run**, review the proposal, and choose **Approve & execute**. Reviewing alone does not create a table. Repeat for related tables, using a foreign key to define their relationship.

Database Map reads that selected connection's live metadata. Its table view lists columns, and its diagram draws relationships declared by foreign keys. It excludes the shared teaching connection. Refresh the schema after changes made elsewhere. Moving diagram nodes changes only their layout.

Table Designer generates and saves drafts; it does not execute those drafts. To apply a reviewed draft, use its SQL in SQL Workspace and approve execution there.

## Current download support

The **CSV** button downloads the rows returned by the current query, including column headers. Query limits still apply. Run a separate query for each table you need and save each CSV with an appropriate name.

CSV does not contain primary keys, foreign keys, indexes, SQL types, or table definitions. SQL Workspace's **Copy** button copies the current SQL statement; it is not a whole-database export. Keep the `CREATE TABLE` statements separately if you want to recreate the structure.

The current interface has no complete SQLite database download, SQL dump download, or diagram-image export. The database files are stored on the backend host, not automatically on the visitor's PC. A saved designer draft is also not a downloadable database.

## Reusing it in another project

For SQLite, recreate the schema with the copied SQL, then import the table CSV files into that local database. Import parent tables before child tables, enable foreign keys, and use parameterized inserts. A local application can then open that SQLite file using its normal database library. MySQL and PostgreSQL projects need engine-specific schema changes and their own CSV/import tooling; this check does not establish cross-engine compatibility.

An end-to-end check created `departments` and `students` through the public UI, verified that creation required approval, inserted two synthetic rows per table, checked the map's foreign-key edge, copied the actual normalized schema SQL, and downloaded both CSV files. Those copied/downloaded files were then imported into a separate SQLite database on this PC. A join returned the expected student/department names, a comma inside a name survived CSV parsing, and an invalid foreign key was rejected.

This confirms the manual schema-and-CSV route. It does not add a native database export feature or establish that every data type round-trips losslessly through CSV. In particular, the current CSV renderer represents SQL NULL as an empty field and prefixes spreadsheet-formula-like values, so it should not be treated as an exact database backup.
