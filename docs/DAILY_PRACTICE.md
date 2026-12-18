# Daily SQL practice

The [core catalog](PRACTICE_CATALOG.md) now contains 375 exercises across 69 topics, with at least seven per topic. The original 60 exercises retain their IDs and progress. The installation now has a durable queue of 30 additional original SQL exercises, IDs 61–90. The first is released when the application calendar is initialized; one more becomes available each following day at midnight India time (UTC+05:30). The queue does not depend on Ollama or internet access.

Published questions remain in the question bank and its Daily filter. All users see the same release calendar; attempts and solved status remain private to each account. Dashboard totals, navigation and progress use the number of released questions. Future question details, solutions and submissions are inaccessible until their release date.

The publication date is enforced by the backend on every request. After downtime, all questions whose dates have passed are immediately available. Practice refreshes when its browser window regains focus and at the next India-time midnight. There is no separate cron service to keep running.

Migration `0003` adds `practice_calendar` and `daily_questions`. It preserves the existing exercise IDs, users and progress. The queue stores a snapshot of each problem, reference SQL and date, so restarts and later catalogue edits cannot silently change published exercises. Keep the application database in your normal backups.

The supplied questions cover filtering, NULLs, CASE, aggregation, joins, subqueries and window functions. Every reference is checked against the sample dataset and three hidden variants. CASE was added to the safe syntax boundary; write/admin statements remain blocked. Daily problems use the existing isolated practice worker, not a connected user database. Imported reference SQL is passed only from the server to that worker and is never accepted from a submission body.

## Extending the queue

This is a prepared publication queue, not an unlimited automatic question-writing or web-scraping service. When it runs out, the UI states that all scheduled questions have been released. It does not recycle problems or invent new activity. Add more original, reviewed exercises before exhaustion to maintain uninterrupted daily releases.

Save a UTF-8 JSON file with this shape:

```json
{
  "title": "Customer city labels",
  "description": "Return id and city for all customers, ordered by id.",
  "difficulty": "Easy",
  "topics": ["SELECT", "ORDER BY"],
  "solution": "SELECT id,city FROM customers ORDER BY id",
  "hint": "Select the two requested columns and sort by id.",
  "explanation": "The SELECT returns each customer once; ORDER BY makes the result deterministic.",
  "ordered": true
}
```

From `E:\QueryMind\backend`, after migrations:

```powershell
..\.venv\Scripts\python.exe -m app.practice_admin path\to\question.json
```

The administrator-only local command checks the required fields, validates SELECT-only SQL, executes the reference on all four datasets and rejects duplicate titles/reference queries. A new problem receives a stable ID and the next free publication date, no earlier than tomorrow. No browser endpoint accepts arbitrary question definitions. Execution checks establish that the reference runs; a person must still review whether the task, hint and reference agree.

The shared synthetic schema is defined in `backend/app/fixtures.py`: customers, products, orders and order_items. Custom-schema practice generation is not part of this release.

## Verification

`backend/tests/test_daily_practice.py` checks all 30 reference solutions, catalogue uniqueness, independent expected rows, India-time midnight, repeated requests/restarts, missed-day catch-up, future-question protection, worker grading, progress isolation, queue exhaustion and safe queue extension. `frontend/e2e/daily-practice.spec.ts` exercises opening, hints, solution display, sample execution, grading, persistence, the archive and mobile layout against real endpoints.

Practice now provides sample-result feedback and tab-scoped drafts; see [beginner usability](BEGINNER_USABILITY.md). Full submission remains the authoritative four-dataset check.
