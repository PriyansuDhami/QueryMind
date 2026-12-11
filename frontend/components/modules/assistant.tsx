'use client';
import { useEffect, useRef, useState, type FormEvent } from 'react';
import { Code2, Network, Play, ShieldCheck, Copy, CircleHelp, RefreshCw, Plus } from 'lucide-react';
import { useRouter } from 'next/navigation';
import Link from 'next/link';
import { api, post, APIError, type Query, type Results } from '@/lib/api';
import { Notice, Heading } from '../shared';
import { Button } from '../ui/button';
import SqlEditor from '../sql-editor';
import ResultView from '../results';
import SchemaBrowser from '../schema-browser';
import { useConnection } from '../connection-context';
import styles from './assistant.module.css';

type Proposal = { query_id: string; database_id: string; sql: string; operation: string; explanation: string; warnings: string[]; steps: string[]; approval_token: string; confirmation: string; expires_at: string; destructive: boolean };
type Message = { id: string; role: string; content: string; sql?: string };
type ChatResponse = { conversation_id: string; database_id: string; kind: string; message: string; sql: string; assumptions: string[]; warnings: string[]; messages: Message[]; preview?: Proposal };
const initialSql = `-- Write SQL for the selected database.
SELECT 1;`;

export default function Assistant() {
  const { databaseId, connection, databasePath, selectDatabase, refreshSchema } = useConnection();
  const [mode, setMode] = useState('editor'); const [question, setQuestion] = useState(''); const [sql, setSql] = useState(initialSql);
  const [messages, setMessages] = useState<Message[]>([]); const [conversationId, setConversationId] = useState<string>(); const [conversations, setConversations] = useState<{ id: string; title: string }[]>([]);
  const [proposal, setProposal] = useState<Proposal>(); const [record, setRecord] = useState<Pick<Query, 'id'> & Partial<Query>>(); const [result, setResult] = useState<Results>();
  const [busy, setBusy] = useState(''); const [notice, setNotice] = useState(''); const [error, setError] = useState(''); const [explanation, setExplanation] = useState(''); const [plan, setPlan] = useState<Results>();
  const [approve, setApprove] = useState(false); const [confirmation, setConfirmation] = useState('');
  const activeDatabase = useRef(databaseId); activeDatabase.current = databaseId;
  const loadedHistory = useRef(''); const dialogTrigger = useRef<HTMLElement | null>(null); const router = useRouter(); const transcript = useRef<HTMLDivElement>(null);

  useEffect(() => {
    setMessages([]); setConversationId(undefined); setProposal(undefined); setRecord(undefined); setResult(undefined); setSql(initialSql); setApprove(false); setExplanation(''); setPlan(undefined); setQuestion(''); setError(''); setNotice(''); setConversations([]);
    api<{ id: string; title: string }[]>(`/conversations?database_id=${encodeURIComponent(databaseId)}`).then(rows => { if (activeDatabase.current === databaseId) setConversations(rows); }).catch(e => setError(e.message));
    const id = new URLSearchParams(window.location.search).get('query');
    if (id && loadedHistory.current !== id) api<Query[]>('/history').then(rows => {
      const q = rows.find(row => row.id === id); if (!q) return;
      if (q.database_id !== databaseId) { selectDatabase(q.database_id); return; }
      loadedHistory.current = id; setRecord(q); setSql(q.sql); setMode('editor');
    }).catch(e => setError(e.message));
  }, [databaseId]);
  useEffect(() => { transcript.current?.scrollTo({ top: transcript.current.scrollHeight }); }, [messages]);
  useEffect(() => {
    if (!approve) return;
    const previous = dialogTrigger.current;
    const keydown = (event: KeyboardEvent) => {
      if (event.key === 'Escape') setApprove(false);
      if (event.key !== 'Tab') return;
      const elements = Array.from(document.querySelectorAll<HTMLElement>('[role=dialog] button:not(:disabled), [role=dialog] input'));
      const first = elements[0], last = elements[elements.length - 1];
      if (event.shiftKey && document.activeElement === first) { event.preventDefault(); last?.focus(); }
      else if (!event.shiftKey && document.activeElement === last) { event.preventDefault(); first?.focus(); }
    };
    document.addEventListener('keydown', keydown);
    return () => { document.removeEventListener('keydown', keydown); if (previous && document.contains(previous)) previous.focus(); };
  }, [approve]);

  async function work(kind: string, task: () => Promise<void>) {
    setBusy(kind); setError(''); setNotice('');
    try { await task(); } catch (e) { setError((e as Error).message); if (e instanceof APIError && e.detail?.query_id) setRecord({ id: e.detail.query_id, database_id: databaseId }); } finally { setBusy(''); }
  }
  async function send(message = question) {
    if (!message.trim()) return;
    const selected = databaseId;
    await work('chat', async () => {
      const response = await post<ChatResponse>('/assistant/chat', { message, database_id: selected, conversation_id: conversationId, sql: sql === initialSql ? '' : sql, query_id: record?.id });
      if (activeDatabase.current !== selected) return;
      setConversationId(response.conversation_id); setMessages(response.messages); setQuestion(''); setProposal(response.preview); setApprove(false); setConfirmation('');
      if (response.sql) { setSql(response.sql); setResult(undefined); setRecord(undefined); }
      if (mode === 'editor' || response.kind === 'explanation') setExplanation(response.message);
      if (response.kind === 'clarification') setMode('chat');
      if (response.preview) setRecord({ id: response.preview.query_id, sql: response.sql, database_id: selected });
      setNotice(response.warnings?.join(' ') || (response.kind === 'optimization' ? 'Optimization suggestion only. No performance improvement has been measured.' : ''));
      setConversations(await api(`/conversations?database_id=${encodeURIComponent(selected)}`));
    });
  }
  function review() {
    dialogTrigger.current = document.activeElement as HTMLElement;
    work('preview', async () => {
      const selected = databaseId;
      const preview = await post<Proposal>('/operations/preview', { sql, database_id: selected, question: question || 'SQL workspace query' });
      if (activeDatabase.current !== selected) return;
      setProposal(preview); setSql(preview.sql); setConfirmation(''); setApprove(true); setRecord({ id: preview.query_id, sql: preview.sql, database_id: selected });
    });
  }
  function execute() {
    if (!proposal) return;
    const selected = databaseId;
    setApprove(false);
    work('execute', async () => {
      const r = await post<Results>('/operations/execute', { approval_token: proposal.approval_token, approved: true, confirmation });
      if (activeDatabase.current !== selected) return;
      setResult(r); setProposal(undefined); setPlan(undefined);
      setRecord((await api<Query[]>(databasePath('/history'))).find(q => q.id === r.query_id));
      if (r.schema_changed) refreshSchema();
      setNotice(r.warning || (r.operation === 'SELECT' ? 'Query completed using the read-only connection.' : `${r.operation} completed on ${connection?.name}. ${r.schema_changed ? 'The live schema has been refreshed.' : `${r.affected_rows ?? 0} rows affected.`}`));
    });
  }
  async function restore(id: string) {
    if (!id) { setConversationId(undefined); setMessages([]); setProposal(undefined); setRecord(undefined); setSql(initialSql); setResult(undefined); setPlan(undefined); setExplanation(''); setQuestion(''); setApprove(false); setConfirmation(''); return; }
    await work('restore', async () => {
      const response = await api<{ id: string; database_id: string; messages: Message[] }>(`/conversations/${id}`);
      if (response.database_id !== activeDatabase.current) return;
      setConversationId(id); setMessages(response.messages); setProposal(undefined); setResult(undefined); setRecord(undefined);
      const previous = response.messages.filter(m => m.sql).at(-1); setSql(previous?.sql || initialSql);
    });
  }
  return <>
    <Heading title="SQL Workspace" action={<span className="badge violet">{connection?.dialect || 'SQL'} · Preview & approve</span>}>Write and run queries on {connection?.name || 'the selected database'}.</Heading>
    <div className={styles.toolbar}>
      <div className="tabs" aria-label="Assistant mode">{[['editor', 'SQL editor'], ['chat', 'Query helper'], ['explorer', 'Database explorer']].map(([key, label]) => <button type="button" key={key} className={mode === key ? 'active' : ''} aria-pressed={mode === key} onClick={() => setMode(key)}>{label}</button>)}</div>
      <span className={styles.permissions}>{!connection ? 'Loading permissions…' : connection.permissions.some(p => p !== 'SELECT') ? 'Changes require approval' : 'Read-only connection'}</span>
    </div>
    <Notice text={error} error /><Notice text={notice} />{connection && !connection.permissions.some(p => p !== 'SELECT') && <p className={styles.readOnlyHelp}>This connection is read-only. You can query it but cannot change its tables or data. To create tables, <Link href="/settings">create a personal database in Settings</Link>.</p>}{mode === 'editor' && !record && !result && <div className={styles.firstQuery}><strong>First query?</strong><p><code>SELECT 1;</code> returns the number 1 to check your connection. Choose <strong>Review &amp; run</strong>, then approve to see the result. You can also describe a query in <strong>Query helper</strong>.</p></div>}
    {mode === 'explorer' ? <SchemaBrowser expanded /> : <div className={`assistant-grid ${styles.workspace}`}><div>
      {mode === 'chat' && <section className={`panel ${styles.chat}`}>
        <div className={styles.chatHeading}><h2>Conversation</h2><div className="actions"><select aria-label="Conversation history" value={conversationId || ''} onChange={e => restore(e.target.value)} disabled={!!busy}><option value="">New conversation</option>{conversations.map(c => <option key={c.id} value={c.id}>{c.title}</option>)}</select><Button variant="ghost" size="sm" disabled={!!busy} onClick={() => restore('')}><Plus size={14} />New</Button></div></div>
        <div className={styles.transcript} ref={transcript} role="log" aria-label="Database conversation" aria-live="polite">
          {!messages.length && <p className={styles.chatEmpty}>Describe a query or database change. If required information is missing, the assistant will ask a question. SQL is never executed from chat.</p>}
          {messages.map(message => <article key={message.id} className={message.role === 'user' ? styles.userMessage : styles.assistantMessage}><strong>{message.role === 'user' ? 'You' : 'QueryMind'}</strong><p>{message.content}</p>{message.sql && <pre>{message.sql}</pre>}</article>)}
          {busy === 'chat' && <p role="status" className={styles.chatEmpty}>Inspecting live schema and generating a response…</p>}
        </div>
        <form className={styles.composer} onSubmit={(event: FormEvent) => { event.preventDefault(); send(); }}><label>Instruction<textarea aria-label="Database question" value={question} onChange={e => setQuestion(e.target.value)} maxLength={4000} required placeholder="Create a students table with name, class, roll number and section." /></label><div className={styles.composerFooter}><span>Follow-ups stay within this connection.</span><Button disabled={!!busy || !question.trim()}>{busy === 'chat' ? 'Generating…' : 'Send instruction'}</Button></div></form>
      </section>}
      <section className="panel query-panel"><div className="section-heading"><h2><Code2 size={18} />SQL workspace</h2><Button variant="ghost" size="sm" onClick={() => work('copy', async () => { await navigator.clipboard.writeText(sql); setNotice('SQL copied.'); })}><Copy size={14} />Copy</Button></div>
        <SqlEditor value={sql} dialect={connection?.dialect} onChange={value => { setSql(value); setProposal(undefined); setResult(undefined); setExplanation(''); setPlan(undefined); }} height={mode === 'editor' ? 360 : 240} />
        {proposal && <div className={styles.impact}><strong>{proposal.operation} preview</strong><p>{proposal.explanation}</p>{proposal.warnings.map((warning, i) => <p key={i} className={styles.warning}>{warning}</p>)}</div>}
        <div className="query-actions"><div className="actions"><Button size="sm" variant="outline" disabled={!!busy} onClick={() => record?.sql === sql ? work('explain', async () => { const r = await post<{ explanation: string }>(`/queries/${record.id}/explain`); setExplanation(r.explanation); }) : send('Explain this SQL query in plain English. Do not execute it.')}><CircleHelp size={15} />Explain SQL</Button><Button size="sm" variant="outline" disabled={!!busy} onClick={() => work('highlight', async () => { const response = await post('/queries/highlight', { sql, database_id: databaseId }); sessionStorage.setItem('qm-highlight', JSON.stringify(response)); router.push('/map'); })}><Network size={15} />Highlight schema</Button></div><Button disabled={!!busy || !sql.trim()} onClick={review}><Play size={15} />{busy === 'preview' ? 'Validating…' : busy === 'execute' ? 'Running…' : 'Review & run'}</Button></div>
        <details className={styles.moreTools}><summary>More query tools</summary><div className={styles.developerActions}><Button variant="ghost" size="sm" disabled={!!busy} onClick={() => send('Debug and fix the current SQL using the actual diagnostic if present. Explain the correction; do not execute.')}>Debug SQL</Button><Button variant="ghost" size="sm" disabled={!!busy} onClick={() => send('Suggest an optimization for the current SQL. Clearly state that it has not been benchmarked.')}>Optimize SQL</Button><Button variant="ghost" size="sm" disabled={!!busy} onClick={() => work('plan', async () => { const r = await post<Results & { explanation: string }>('/assistant/plan', { database_id: databaseId, sql }); setPlan(r); setExplanation(r.explanation); })}>Execution plan</Button></div></details>
      </section>
      {explanation && <section className="panel explanation"><h3>SQL explanation</h3><p>{explanation}</p></section>}{plan && <section className="panel result-panel"><ResultView result={plan} /></section>}
      {result && <section className="panel result-panel">{result.columns.length ? <ResultView result={result} /> : <div className={styles.impact}><strong>{result.operation} completed</strong><p>{result.affected_rows ?? 0} rows affected. {result.schema_changed && 'Schema refreshed.'}</p></div>}<div className="result-footer">{result.operation === 'SELECT' && <Button variant="outline" size="sm" disabled={!!busy || record?.verified} onClick={() => work('verify', async () => { setRecord(await post<Query>(`/queries/${result.query_id}/verify`)); setNotice('Saved. The query helper can use this successful query as an example.'); })}><ShieldCheck size={15} />{record?.verified ? 'Saved' : 'Save for query helper'}</Button>}</div></section>}
    </div><aside className="assistant-aside"><SchemaBrowser /><section className="panel guidance"><h3>Execution permissions</h3><p>Every proposal is checked against live metadata and connection permissions. Changes need a separate approval; destructive operations require an exact confirmation.</p><p>Switching databases starts a separate conversation context.</p></section></aside></div>}
    {approve && proposal && <div className="modal-backdrop"><section className="modal" role="dialog" aria-modal="true" aria-labelledby="approve-title"><h2 id="approve-title">{proposal.operation === 'SELECT' ? 'Run this query?' : 'Apply this ' + proposal.operation + ' change?'}</h2><p>Connection: <strong>{connection?.name}</strong></p><p>{proposal.operation === 'SELECT' ? 'This query reads data. It does not change your database.' : proposal.explanation}</p><pre>{proposal.steps.join(';\n')}</pre>{proposal.warnings.map((warning, i) => <p className={styles.warning} key={i}>{warning}</p>)}{proposal.confirmation && <label className={styles.confirmation}>Type <strong>{proposal.confirmation}</strong> to confirm<input autoComplete="off" aria-label="Destructive operation confirmation" value={confirmation} onChange={e => setConfirmation(e.target.value)} /></label>}<div className="actions"><Button variant="outline" autoFocus onClick={() => setApprove(false)}>Cancel</Button><Button disabled={!!proposal.confirmation && confirmation !== proposal.confirmation} onClick={execute}><Play size={15} />Approve & execute</Button></div></section></div>}
  </>;
}
