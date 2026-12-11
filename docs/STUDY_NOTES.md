# Study Notes

Study Notes is an authenticated course reader at `/study`, linked from the main navigation and dashboard. It has 34 chapters, searchable across lesson text, examples, and revision questions. Chapter URLs use `?topic=transactions` or another stable topic identifier.

## Course scope

- Foundations: data, databases, DBMS, RDBMS, architecture, abstraction, data models, and workloads.
- Design: ER modeling, keys, integrity, NULL, relational algebra/calculus, dependencies, and normalization through introductory 5NF.
- SQL: schema definitions, filtering, joins, aggregation, subqueries, CTEs, windows, functions, recursive queries, routines, triggers, CRUD, and migrations.
- Transactions: ACID, isolation, schedules, locking, MVCC, and deadlocks.
- Internals and operations: storage, indexes, query processing, recovery, backups, permissions, JSON, pagination, ORMs, and connection pools.
- Advanced introductions: distributed databases, CAP, warehouses, GraphQL, API performance, and authorization.
- Revision: a library project, worked query outputs, attribute closure, study plan, and glossary.

Examples use explicitly described teaching schemas. They do not install tables or bypass SQL approval. Transaction scripts, GraphQL operations, procedures, and other advanced syntax are educational content, not newly supported workspace execution modes. Advanced chapters introduce their subjects; the course does not claim to cover every database product or research topic. Relevant chapters link to engine or GraphQL documentation for further reading.

## Optional personal notes

A small Notes icon beside each chapter title opens a collapsible editor. The editor is hidden by default and supports Escape to close and return keyboard focus. Students can type or select lesson text and choose **Add selected text to notes**, then **Save notes**. The doubts field is removed from the reader. Notes are plain text and private to the authenticated account. The application stores them in its application database, independently of the selected query connection.

- Notes: up to 20,000 characters per chapter. Existing stored data is preserved.
- Saving is explicit. The UI distinguishes unsaved changes, saving, saved, and failure states.
- Unsaved drafts use account-and-chapter-scoped session storage when available. They survive chapter changes and refresh in that tab, but are not an account backup and end with the browser session.
- Successful saves clear the tab draft. The UI warns when tab storage is unavailable.
- Revision checks reject a stale write with HTTP 409 instead of overwriting another tab's saved version. Keep/copy the draft before reloading and merging.
- Clearing the notes field and saving clears its stored contents.

Migration `0004` adds `study_notes` with an account/chapter composite key. Local development applies it through the existing bootstrap; production must run Alembic as documented in [Setup](SETUP.md). No dependency was added.

## Implementation

- `frontend/lib/study-material.ts`: course catalog, core lessons, and text search.
- `frontend/lib/study-foundations.ts`, `study-advanced.ts`: extended lesson content.
- `frontend/components/modules/study.tsx`, `study.module.css`: reader, responsive contents list, accessible tables, code, revision answers, and chapter links.
- `frontend/components/study-notes.tsx`: selected-text capture, personal notes, draft recovery, save states.
- `backend/app/study_api.py`: authenticated read/save API with validation and optimistic concurrency.
- Shell, dynamic route, and dashboard reuse existing navigation and button components.

## Validation

Backend: 170 tests passed; 65 optional external database/service checks skipped. Coverage includes notes authentication, account/chapter isolation, limits, CSRF, stale saves, clearing, and migration upgrade/downgrade. TypeScript and the production build pass. The project has no configured standalone lint command.

Browser coverage includes search/no-results, direct links, back/forward chapter navigation, focus placement, mobile layout, self-checks, selected-text saving, persistent doubts, per-chapter draft restoration, another account's empty notes, and failed load/save recovery. The full browser regression run passed 18 checks, including existing workspace journeys; two opt-in live inference checks were skipped. Live inference checks are separate from this static course and notes feature; Docker Ollama validation is documented in [Docker Ollama](DOCKER_OLLAMA.md).
