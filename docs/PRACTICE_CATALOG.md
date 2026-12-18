# Practice catalog

The 18 December 2026 update contains 375 core exercises across 69 topic/function
labels. Every label has at least seven exercises. The existing scheduled daily
catalog is separate and continues to release at midnight in India time.

The source contains fixed lesson definitions and reference SQL. It does not
scrape other sites or generate new questions with a running model. Function
lessons reuse seven clearly specified data contexts so learners can apply the
same function to different columns and business cases.

Coverage includes selection, filtering, sorting, pagination, joins, grouping,
aggregates, scalar/correlated subqueries, EXISTS, CTEs, NULL handling, CASE,
UNION, text/numeric/date functions, ranking, neighboring rows, percentile
functions, window frames and rolling summaries.

## Compatibility and progress

- Original exercise IDs 1–60 are unchanged.
- Existing daily IDs 61–90 and saved release dates are unchanged.
- New lessons use explicit blocks in the 10,000–999,999 namespace.
- Daily administrator imports skip that namespace when necessary.
- Question lookup uses identifiers rather than list positions. New lessons must
  keep their IDs; append entries within their reserved blocks instead of
  reordering or renumbering published content.
- The UI derives topic counts and progress from API data and shows 20 rows per
  page. Its visible row positions are separate from persistent question IDs.

## Verification

Every reference runs against four isolated SQLite datasets through the normal
read-only MySQL-syntax practice pipeline. Independent reviewed expectations
cover joins retaining missing rows, duplicate-preserving UNION ALL, ranking
ties, full-partition LAST_VALUE, rolling frames, zero denominators, UTF-8 byte
versus character lengths, and calendar boundaries.

MySQL YEAR/MONTH/DAY are translated to SQLite date-part expressions; MySQL
LENGTH uses UTF-8 byte length while CHAR_LENGTH counts characters. The sandbox
keeps its statement, table, function, timeout and row-count restrictions.

The visible sample dataset is unchanged. Hidden cases additionally include
year boundaries, a zero-priced category, an order without lines and a UTF-8
product label. Reference SQL and hidden fixtures are not exposed by list APIs.
