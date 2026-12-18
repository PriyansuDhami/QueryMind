'use client';

import { Search } from 'lucide-react';
import styles from './practice-catalog.module.css';

const groups = [
  ['SQL basics', ['SELECT', 'WHERE', 'AND', 'BETWEEN', 'IN', 'LIKE', 'ORDER BY', 'LIMIT', 'DISTINCT', 'NULL', 'CASE', 'UNION', 'Expressions']],
  ['Joins and queries', ['JOIN', 'LEFT JOIN', 'Multiple joins', 'GROUP BY', 'HAVING', 'Subqueries', 'Correlated subqueries', 'EXISTS', 'NOT EXISTS', 'CTE']],
  ['Aggregates', ['COUNT', 'SUM', 'AVG', 'MIN', 'MAX']],
  ['Text', ['String functions', 'LOWER', 'UPPER', 'LENGTH', 'CHAR_LENGTH', 'SUBSTRING', 'TRIM', 'LTRIM', 'RTRIM', 'REPLACE', 'CONCAT']],
  ['Numbers', ['Numeric functions', 'ABS', 'ROUND', 'CEIL', 'FLOOR', 'MOD', 'POWER', 'SQRT', 'GREATEST', 'LEAST']],
  ['Dates', ['Date functions', 'YEAR', 'MONTH', 'DAY', 'DATE_FORMAT']],
  ['Missing values', ['COALESCE', 'NULLIF']],
  ['Window functions', ['Window functions', 'ROW_NUMBER', 'RANK', 'DENSE_RANK', 'LAG', 'LEAD', 'FIRST_VALUE', 'LAST_VALUE', 'ROWS', 'NTILE', 'PERCENT_RANK', 'CUME_DIST', 'NTH_VALUE']],
] as const;

type Props = {
  difficulty: string; onDifficulty: (value: string) => void;
  topic: string; onTopic: (value: string) => void;
  search: string; onSearch: (value: string) => void;
  counts: Map<string, number>; loading: boolean;
};

export default function PracticeFilters({ difficulty, onDifficulty, topic, onTopic, search, onSearch, counts, loading }: Props) {
  const known = new Set<string>(groups.flatMap(([, topics]) => [...topics]));
  const additional = [...counts.keys()].filter(name => !known.has(name)).sort();
  return <div className={styles.toolbar}>
    <div className="tabs" aria-label="Challenge difficulty">{['All', 'Easy', 'Medium', 'Hard', 'Solved', 'Daily'].map(value => <button key={value} className={difficulty === value ? 'active' : ''} aria-pressed={difficulty === value} onClick={() => onDifficulty(value)}>{value}</button>)}</div>
    <div className={styles.controls}>
      <label className="search-input"><Search size={16} aria-hidden="true" /><input aria-label="Search challenges" value={search} onChange={event => onSearch(event.target.value)} placeholder={topic ? 'Search within this topic…' : 'Search challenges…'} /></label>
      <label className={styles.topic}><span className="visually-hidden">Topic</span><select aria-label="Practice topic" value={topic} disabled={loading} onChange={event => onTopic(event.target.value)}>
        <option value="">All topics</option>
        {groups.map(([name, topics]) => <optgroup label={name} key={name}>{topics.filter(value => counts.has(value)).map(value => <option key={value} value={value}>{value} · {counts.get(value)}</option>)}</optgroup>)}
        {additional.length > 0 && <optgroup label="More topics">{additional.map(value => <option key={value} value={value}>{value} · {counts.get(value)}</option>)}</optgroup>}
      </select></label>
    </div>
  </div>;
}
