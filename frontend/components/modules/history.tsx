'use client';

import { useState } from 'react';

import { History, Search, Code2, RefreshCw, X } from 'lucide-react';

import Link from 'next/link';

import { api, type Query } from '@/lib/api';

import { useLoad, Notice, Empty, Status, Heading, LoadingSurface } from '../shared';

import { Button } from '../ui/button';

import SqlEditor from '../sql-editor';

import { useConnection } from '../connection-context';

export default function QueryHistory() {

  const { databasePath } = useConnection();

  const { data, error, reload } = useLoad<Query[]>(databasePath('/history')); const [search, setSearch] = useState(''); const [selected, setSelected] = useState<Query>(); const [feedback, setFeedback] = useState(''); const [notice, setNotice] = useState(''); const [saveError, setSaveError] = useState('');

  const matching = data?.filter(q => `${q.question} ${q.sql}`.toLowerCase().includes(search.toLowerCase()));

  return <><Heading title="Query history" action={<Button variant="outline" onClick={reload}><RefreshCw size={15} />Refresh</Button>} /><Notice text={error || saveError} error /><Notice text={notice} /><label className="search-input history-search"><Search size={16} /><input aria-label="Search query history" placeholder="Search questions or SQL…" value={search} onChange={e => setSearch(e.target.value)} /></label><section className="panel history-panel">{!data && !error && <LoadingSurface label="Loading query history…" />}{error && <Empty title="History unavailable"><Button variant="outline" size="sm" onClick={reload}>Retry history</Button></Empty>}{matching?.map(q => <div className="history-row" key={q.id}><span className="query-icon"><Code2 size={18} /></span><button className="history-content" onClick={() => { setSelected(q); setFeedback(q.feedback || ''); }}><strong>{q.question}</strong><code>{q.sql}</code>{q.error && <span className="query-error-detail">{q.error}</span>}<small>{q.operation || 'SELECT'} · {new Date(q.created_at).toLocaleString()}{q.verified && ' · Saved'}</small></button><Status status={q.status} /><Button asChild variant="ghost" size="sm"><Link href={`/assistant?query=${q.id}&database=${q.database_id}`}>Open</Link></Button></div>)}{data && data.length > 0 && !matching?.length && <Empty title="No matching queries">Try another search or <button type="button" className="text-button" onClick={() => setSearch('')}>clear the search</button>.</Empty>}{data && !data.length && <Empty icon={<History size={30} />} title="No queries yet">Your generated and executed queries will appear here. <Link href="/assistant">Create your first query.</Link></Empty>}</section>{selected && <section className="panel history-detail"><div className="section-heading"><h2>{selected.question}</h2><button className="icon-button" aria-label="Close query detail" onClick={() => setSelected(undefined)}><X size={18} /></button></div><SqlEditor value={selected.sql} readOnly height={220} /><label>Feedback or notes<textarea value={feedback} maxLength={500} onChange={e => setFeedback(e.target.value)} placeholder="Add a note about this query." /></label><Button size="sm" onClick={async () => { try { setSaveError(''); await api(`/history/${selected.id}`, { method: 'PATCH', body: JSON.stringify({ feedback }) }); setNotice('Feedback saved.'); reload(); } catch (e) { setSaveError((e as Error).message); } }}>Save feedback</Button></section>}</>;

}
