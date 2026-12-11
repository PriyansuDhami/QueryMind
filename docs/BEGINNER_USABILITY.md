# Beginner usability pass — 11 December 2026

The walkthrough used a fresh synthetic student account and actual application endpoints. It followed starting practice, running an incomplete answer, submitting, editing, changing questions and opening the SQL workspace.

## Difficulties observed and changes

| Observed difficulty | Change |
|---|---|
| A new learner had several tools to choose from without a clear first step. | New accounts with no queries or solved exercises get a small Start learning SQL action, opening the first unsolved easy exercise. |
| Running a query displayed rows without saying whether the sample result was correct. | The isolated worker compares the actual result to the reference sample and reports matches/differs. This never marks the question solved; full submission still checks all four datasets. |
| Editing an answer left an outdated verdict visible. | Edits clear the old verdict, sample feedback and results. |
| Switching questions lost unfinished SQL and reset the selected editor mode. | Practice drafts are restored within the current browser tab, scoped to the signed-in user and question. The chosen plain-text/code-editor mode is retained in the tab. |
| SQL keywords and column types were unexplained. | An optional SQL basics section explains tables, columns, common types, SELECT, FROM, WHERE, ORDER BY and NULL. It shows a generic pattern rather than revealing the exercise solution. |
| A learner could finish a question without an obvious next step. | Accepted submissions offer the next unsolved question based on actual account progress. |
| Read-only connection permissions were easy to misunderstand. | The workspace states that the connection is read-only and links to Settings for creating a personal database. |
| A failed question load left a loading screen with no recovery. | A Retry question button reloads the real endpoint. Late responses cannot replace a different question currently open. |

Single-table exercises show their sample rows immediately. Multi-table examples remain collapsible to keep the page manageable. The existing hints, explicit reference solutions, daily archive, SQL approvals, grading rules, backend integrations and authentication remain available.

## Draft and grading boundaries

Drafts use session storage: they survive question switches and reloads in the same tab, but are not permanent account storage. Closing that tab may discard them. Draft keys include the actual authenticated user ID; another signed-in account does not restore the previous user's work. Storage errors do not prevent editing, and the editor reports when a draft is not stored.

Practice uses the existing synthetic fixtures and protected subprocess. Sample feedback reuses the same normalization, duplicate and ordering rules as full grading. A query may match the sample yet fail hidden datasets; the interface explicitly asks the learner to submit for full checking. Running sample queries does not increment attempts or set solved status.

## Verification

- 163 backend tests pass, including actual worker feedback, wrong columns/order, preserving attempts/progress on Run, and a sample-matching answer that correctly fails hidden tests. The 65 optional remote database/model gates were not rerun for this usability change.
- 16 Chromium browser tests pass, including the complete beginner journey, feedback clearing, next-question navigation, restored drafts, separate-account isolation, failed-load recovery, out-of-order responses, daily practice, actual local inference, existing workspace features and mobile layout.
- TypeScript and the production Webpack build pass. No lint script is configured.
- Synthetic browser-test servers use increased request budgets to accommodate many fresh accounts. Ordinary defaults remain 12 authentication requests and 120 general API requests per minute; model requests remain limited to 12 per minute.

Main files: practice module, SQL editor, dashboard, workspace guidance, practice-help component, tab-draft helper, practice worker/sample comparison, typed results, browser/backend tests and CI test-server configuration. No dependency was added.
