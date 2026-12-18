'use client';
import { useEffect, useRef, useState } from 'react';
import { Database, ChevronRight, Play, ShieldCheck, Check, Code2, CircleHelp, BookOpen, CheckCircle2 } from 'lucide-react';
import { api, post, type Results } from '@/lib/api';
import { useLoad, Notice, Empty, Status, Heading } from '../shared';
import { Button } from '../ui/button';
import ResultView from '../results';
import SqlEditor from '../sql-editor';
import PracticeHelp from '../practice-help';
import PracticeFilters from '../practice-filters';
import { readPracticeDraft, savePracticeDraft } from '@/lib/practice-drafts';
type ProblemSummary = { id: number; title: string; difficulty: string; topics: string[]; solved: boolean; attempts: number; published_on?: string | null };
type DailyStatus = { date: string; timezone: string; question: Pick<ProblemSummary, 'id' | 'title' | 'difficulty' | 'topics'> | null; next_release_at: string | null };
export default function Practice({ userId }: { userId: string }) {
  const { data: bank, error: bankError, reload } = useLoad<ProblemSummary[]>('/practice'); const [filter, setFilter] = useState('All'); const [search, setSearch] = useState(''); const [topic, setTopic] = useState(''); const [page, setPage] = useState(1); const [selected, setSelected] = useState<number>();
  const { data: daily, error: dailyError, reload: reloadDaily } = useLoad<DailyStatus>('/practice/daily');
  useEffect(() => {
    const refresh = () => { reload(); reloadDaily(); };
    window.addEventListener('focus', refresh);
    const midnight = daily ? Date.parse(`${daily.date}T00:00:00+05:30`) + 86400000 : null;
    const refreshAt = midnight === null ? null : Math.min(midnight, daily?.next_release_at ? Date.parse(daily.next_release_at) : Infinity);
    const remaining = refreshAt === null ? null : refreshAt - Date.now();
    const timer = remaining !== null ? window.setTimeout(refresh, Math.min(Math.max(remaining + 1000, 1000), 2147483647)) : undefined;
    return () => { window.removeEventListener('focus', refresh); if (timer !== undefined) window.clearTimeout(timer); };
  }, [daily?.next_release_at]);
  const bankElement = useRef<HTMLElement>(null);
  useEffect(() => setPage(1), [filter, topic, search]);
  function changePage(value: number) {
    setPage(value);
    bankElement.current?.focus({ preventScroll: true });
    bankElement.current?.scrollIntoView({ block: 'start', behavior: window.matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth' });
  }
  const selectedIndex = bank?.findIndex(q => q.id === selected) ?? -1;
  const [problem, setProblem] = useState<any>(); const [sql, setSql] = useState('-- Write your query here\nSELECT '); const [result, setResult] = useState<Results>(); const [verdict, setVerdict] = useState<any>(); const [hint, setHint] = useState(false); const [solution, setSolution] = useState<any>(); const [busy, setBusy] = useState(''); const [error, setError] = useState('');
  const requestVersion = useRef(0);
  const activeQuestion = useRef<number | undefined>(undefined);
  const autoStarted = useRef(false);
  const [draftStatus, setDraftStatus] = useState('');
  const nextUnsolved = bank?.find(q => q.id > (selected ?? 0) && !q.solved) || bank?.find(q => q.id !== selected && !q.solved);
  useEffect(() => {
    if (autoStarted.current || !bank || new URLSearchParams(window.location.search).get('start') !== '1') return;
    autoStarted.current = true;
    const first = bank.find(q => q.difficulty === 'Easy' && !q.solved) || bank.find(q => q.difficulty === 'Easy');
    if (first) open(first.id);
  }, [bank]);
  function closeProblem() {
    requestVersion.current += 1; activeQuestion.current = undefined; setSelected(undefined); setBusy('');
  }
  async function open(id: number) {
    const version = ++requestVersion.current;
    activeQuestion.current = id;
    const draft = readPracticeDraft(userId, id);
    setSelected(id); setProblem(undefined); setError(''); setBusy(''); setResult(undefined); setVerdict(undefined); setHint(false); setSolution(undefined);
    setSql(draft ?? '-- Write your query here\nSELECT '); setDraftStatus(draft === undefined ? '' : 'Draft restored from this tab');
    try { const data = await api(`/practice/${id}`); if (requestVersion.current === version) setProblem(data); }
    catch (e) { if (requestVersion.current === version) setError((e as Error).message); }
  }
  function editSql(value: string) {
    setSql(value); setResult(undefined); setVerdict(undefined); setError('');
    if (selected) setDraftStatus(savePracticeDraft(userId, selected, value) ? 'Draft saved in this tab' : 'Draft is not stored; keep this page open');
  }
  async function run(submit: boolean) {
    const id = selected;
    const version = requestVersion.current;
    setBusy(submit ? 'submit' : 'run'); setError(''); setVerdict(undefined);
    try {
      const r = await post(`/practice/${id}/${submit ? 'submit' : 'run'}`, { sql });
      if (activeQuestion.current !== id || requestVersion.current !== version) return;
      if (submit) { setVerdict(r); reload(); } else setResult(r);
    } catch (e) {
      if (activeQuestion.current !== id || requestVersion.current !== version) return;
      const message = (e as Error).message;
      setError(/incomplete input/i.test(message) ? 'Your SQL is incomplete. Add the columns after SELECT and the table after FROM, or choose Show hint.' : /could not be resolved|no such column|not authorized/i.test(message) ? 'Check the table and column names in Available tables. ' + message : message);
    } finally { if (activeQuestion.current === id && requestVersion.current === version) setBusy(''); }
  }
  if (selected) return <><div className="practice-problem-heading"><Button variant="ghost" onClick={closeProblem}>All challenges</Button><span className="muted">Question {selectedIndex >= 0 ? selectedIndex + 1 : '—'} of {bank?.length ?? '—'}</span><div className="actions"><Button variant="outline" size="sm" disabled={!!busy || selectedIndex <= 0} onClick={() => bank && selectedIndex > 0 && open(bank[selectedIndex - 1].id)}>Previous</Button><Button variant="outline" size="sm" disabled={!!busy || !bank || selectedIndex < 0 || selectedIndex >= bank.length - 1} onClick={() => bank && selectedIndex >= 0 && selectedIndex < bank.length - 1 && open(bank[selectedIndex + 1].id)}>Next</Button></div></div><Notice text={error} error />{problem ? <div className="practice-split"><section className="panel problem-description"><div className="actions"><Status status={problem.difficulty} /><span className="muted">{problem.topics.join(' · ')}</span></div><h1>{problem.title}</h1><p className="problem-text">{problem.description}</p><div className="notice"><ShieldCheck size={16} />Practice data is separate from your database. Match the columns and sorting shown in Expected output.</div><PracticeHelp /><h3>Available tables</h3>{Object.entries(problem.schema as Record<string, Record<string, string>>).map(([name, cols]) => <div className="problem-schema" key={name}><strong><Database size={14} />{name}</strong><div>{Object.entries(cols).map(([n, t]) => <span key={n}>{n}<small>{t}</small></span>)}</div></div>)}<h3>Sample data</h3>{Object.entries(problem.sample_data as Record<string, Results>).map(([name, r]) => <details className="sample-table" key={name} open={Object.keys(problem.sample_data).length === 1}><summary>{name}</summary><ResultView result={r} /></details>)}<h3>Expected output</h3><ResultView result={problem.expected_output} /><div className="actions problem-help"><Button variant="outline" size="sm" onClick={() => setHint(!hint)}><CircleHelp size={15} />{hint ? 'Hide hint' : 'Show hint'}</Button><Button variant="ghost" size="sm" disabled={!!busy} onClick={async () => { setBusy('solution'); try { setSolution(await api(`/practice/${selected}/solution`)); } catch (e) { const message = (e as Error).message; setError(/incomplete input/i.test(message) ? 'Your SQL is incomplete. Add the columns after SELECT and the table after FROM, or choose Show hint. (' + message + ')' : message); } finally { setBusy(''); } }}><BookOpen size={15} />Show solution</Button></div>{hint && <div className="notice">{problem.hint}</div>}{solution && <div className="solution"><h3>Reference solution</h3><pre>{solution.sql}</pre><p>{solution.explanation}</p></div>}</section><section className="panel practice-editor"><div className="section-heading"><h2><Code2 size={17} />Your solution</h2><span className="badge violet">MySQL syntax</span></div><p className="practice-instructions">Run query checks the sample data. Submit answer checks all test cases and saves your progress.</p><SqlEditor value={sql} onChange={editSql} readOnly={!!busy} height={360} /><div className="query-actions"><span className="muted" role="status">{draftStatus || 'Practice does not change your database'}</span><div className="actions"><Button variant="outline" disabled={!!busy} onClick={() => run(false)}><Play size={15} />{busy === 'run' ? 'Running…' : 'Run query'}</Button><Button disabled={!!busy} onClick={() => run(true)}><Check size={16} />{busy === 'submit' ? 'Checking…' : 'Submit answer'}</Button></div></div>{verdict && <div className={`verdict ${verdict.status === 'Accepted' ? 'accepted' : ''}`} role="status"><div><Status status={verdict.status} /><strong>{verdict.tests_passed} / {verdict.tests_total} datasets passed</strong></div><p>{verdict.message}</p>{verdict.status === 'Accepted' && nextUnsolved && <Button variant="outline" size="sm" onClick={() => open(nextUnsolved.id)}>Next unsolved question</Button>}</div>}{result?.sample_message && <div className={`sample-feedback ${result.sample_matches ? 'matches' : 'differs'}`} role="status"><strong>{result.sample_matches ? 'Sample result matches' : 'Sample result differs'}</strong><p>{result.sample_message}</p></div>}{result ? <ResultView result={result} /> : !verdict && <Empty icon={<Play size={24} />} title="No results yet">Write a query and choose Run query to compare your result with Expected output.</Empty>}</section></div> : <div className="editor-loading">{error ? <Button variant="outline" onClick={() => open(selected)}>Retry question</Button> : 'Loading challenge…'}</div>}</>;
  const topicCounts = new Map<string, number>();
  bank?.forEach(question => question.topics.forEach(value => topicCounts.set(value, (topicCounts.get(value) || 0) + 1)));
  const firstExercise = bank?.find(q => q.difficulty === 'Easy' && !q.solved && (!topic || q.topics.includes(topic))) || bank?.find(q => q.difficulty === 'Easy' && (!topic || q.topics.includes(topic)));
  const solved = bank?.filter(q => q.solved).length || 0;
  const filtered = bank?.map((q, index) => ({ ...q, position: index + 1 })).filter(q => (!topic || q.topics.includes(topic)) && (filter === 'All' || q.difficulty === filter || filter === 'Solved' && q.solved || filter === 'Daily' && !!q.published_on) && `${q.title} ${q.topics.join(' ')}`.toLowerCase().includes(search.toLowerCase()));
  const pageCount = Math.max(1, Math.ceil((filtered?.length || 0) / 20));
  const currentPage = Math.min(page, pageCount);
  const visible = filtered?.slice((currentPage - 1) * 20, currentPage * 20);
  return <><Heading title="SQL Practice" /><Notice text={bankError} error /><div className="practice-banner"><div><h2>Practice progress</h2></div>{firstExercise && <Button variant="outline" onClick={() => open(firstExercise.id)}>Start an easy exercise</Button>}<div className="practice-total"><strong>{bank ? solved : '—'}<span> / {bank?.length ?? '—'}</span></strong><div className="progress-track"><div style={{ width: `${(bank?.length ? solved / bank.length * 100 : 0)}%` }} /></div></div></div><section className="panel daily-challenge" aria-labelledby="daily-title"><div><h2 id="daily-title">Daily question</h2>{daily ? <><p>{daily.date} · India time</p>{daily.question ? <><h3>{daily.question.title}</h3><p>{daily.question.difficulty}</p></> : <p>All scheduled questions have been released. You can keep practicing previous daily questions.</p>}{daily.next_release_at && <small>Next question: {new Date(daily.next_release_at).toLocaleDateString('en-IN', { timeZone: 'Asia/Kolkata', day: 'numeric', month: 'short' })}, 12:00 AM IST</small>}</> : <p role="status">{dailyError ? 'Daily question could not be loaded.' : 'Loading daily question…'}</p>}<Notice text={dailyError} error /></div><div className="actions">{daily?.question && <Button onClick={() => open(daily.question!.id)}>{bank?.find(q => q.id === daily.question?.id)?.solved ? 'Review daily question' : 'Solve daily question'}</Button>}<Button variant="outline" onClick={() => { reload(); reloadDaily(); }}>Refresh questions</Button></div></section><PracticeFilters difficulty={filter} onDifficulty={setFilter} topic={topic} onTopic={setTopic} search={search} onSearch={setSearch} counts={topicCounts} loading={!bank} /><section ref={bankElement} tabIndex={-1} className="panel challenge-bank" aria-label="Practice challenges"><div className="challenge-table-head"><span>Challenge</span><span>Topics</span><span>Difficulty</span><span>Status</span></div>{visible?.map(q => <button className="challenge-row" key={q.id} onClick={() => open(q.id)}><span className="challenge-title"><span className={q.solved ? 'solved-check' : 'question-number'}>{q.solved ? <CheckCircle2 size={17} /> : String(q.position).padStart(2, '0')}</span><strong>{q.title}{q.published_on && <small className="daily-date">Daily · {q.published_on}</small>}</strong></span><span className="topic-list">{q.topics.slice(0, 2).map(t => <span key={t}>{t}</span>)}</span><span><Status status={q.difficulty} /></span><span className={q.solved ? 'solved-label' : 'muted'}>{q.solved ? 'Solved' : q.attempts ? 'Attempted' : 'To do'}<ChevronRight size={14} /></span></button>)}{filtered && filtered.length > 0 && <div className="bank-pagination"><span role="status">Showing {(currentPage - 1) * 20 + 1}–{Math.min(currentPage * 20, filtered.length)} of {filtered.length}</span><div className="actions"><Button variant="outline" size="sm" disabled={currentPage === 1} onClick={() => changePage(currentPage - 1)}>Previous page</Button><span className="muted" aria-label="Current question page">{currentPage} / {pageCount}</span><Button variant="outline" size="sm" disabled={currentPage === pageCount} onClick={() => changePage(currentPage + 1)}>Next page</Button></div></div>}{filtered && !filtered.length && <Empty title="No matching challenges">Choose another topic, difficulty or search term. <button type="button" className="text-button" onClick={() => { setFilter('All'); setTopic(''); setSearch(''); }}>Reset filters</button></Empty>}{!bank && !bankError && <p className="empty-small">Loading question bank…</p>}</section></>;
}
