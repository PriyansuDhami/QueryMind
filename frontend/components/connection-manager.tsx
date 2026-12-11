'use client';
import { useEffect, useState } from 'react';
import { api, post } from '@/lib/api';
import { Button } from './ui/button';
import { Notice } from './shared';
import { useConnection } from './connection-context';

const operations = ['SELECT', 'CREATE', 'ALTER', 'INSERT', 'UPDATE', 'DELETE', 'DROP', 'TRUNCATE'];
export default function ConnectionManager() {
  const { connections, connection, selectDatabase, reloadConnections, refreshSchema } = useConnection();
  const [name, setName] = useState(''); const [workspaceName, setWorkspaceName] = useState(''); const [permissions, setPermissions] = useState<string[]>([]);
  const [documentTitle, setDocumentTitle] = useState(''); const [documentation, setDocumentation] = useState('');
  const [busy, setBusy] = useState(false); const [error, setError] = useState(''); const [notice, setNotice] = useState('');
  useEffect(() => { setName(connection?.name || ''); setPermissions(connection?.permissions || []); setNotice(''); setError(''); }, [connection?.id]);
  async function work(task: () => Promise<void>) { setBusy(true); setError(''); setNotice(''); try { await task(); } catch (e) { setError((e as Error).message); } finally { setBusy(false); } }
  return <section className="panel settings-panel connection-manager"><h2>Database connections</h2><p>Personal SQLite workspaces allow approved schema and record changes. External databases are provisioned by an administrator with separate credentials and permissions.</p><Notice text={error} error /><Notice text={notice} />
    <form className="workspace-create" onSubmit={e => { e.preventDefault(); work(async () => { const result = await post('/connections', { name: workspaceName }); await reloadConnections(); setWorkspaceName(''); setNotice(`Created ${result.name}. Select it below to begin.`); }); }}>
      <label>New SQLite workspace<input value={workspaceName} onChange={e => setWorkspaceName(e.target.value)} placeholder="University" required maxLength={100} /></label><Button type="submit" disabled={busy}>Create workspace</Button>
    </form>
    <label>Connection<select aria-label="Manage database connection" value={connection?.id || ''} onChange={e => selectDatabase(e.target.value)}>{connections.map(c => <option value={c.id} key={c.id}>{c.name}</option>)}</select></label>
    {connection && <><div className="setting-row"><span>Driver</span><strong>{connection.dialect} · {connection.provisioning}</strong></div><div className="permission-list">{operations.map(operation => <label key={operation}><input type="checkbox" checked={permissions.includes(operation)} disabled={!connection.managed || busy} onChange={e => setPermissions(current => e.target.checked ? [...current, operation] : current.filter(o => o !== operation))} />{operation}</label>)}</div>
      {connection.managed && <label>Display name<input value={name} onChange={e => setName(e.target.value)} maxLength={100} /></label>}
      <div className="actions connection-controls">{connection.managed && <Button variant="outline" disabled={busy || !name || !permissions.length} onClick={() => work(async () => { await api(`/connections/${connection.id}`, { method: 'PATCH', body: JSON.stringify({ name, permissions }) }); await reloadConnections(); refreshSchema(); setNotice('Connection permissions saved. Existing approval tokens must be reviewed again.'); })}>Save permissions</Button>}<Button variant="outline" disabled={busy} onClick={() => work(async () => { const result = await post(`/connections/${connection.id}/test`); setNotice(`Connected to ${connection.name}: ${result.tables} schema objects discovered.`); refreshSchema(); })}>Test connection</Button></div>
      <details className="connection-documentation"><summary>Schema documentation for the assistant</summary><p>Save descriptions or terminology for this connection and schema version. Documentation never overrides live schema or permissions.</p><form onSubmit={e => { e.preventDefault(); work(async () => { const result = await post(`/connections/${connection.id}/documentation`, { title: documentTitle, content: documentation }); setNotice(result.message); }); }}><label>Document title<input required maxLength={150} value={documentTitle} onChange={e => setDocumentTitle(e.target.value)} /></label><label>Schema notes<textarea required maxLength={8000} value={documentation} onChange={e => setDocumentation(e.target.value)} /></label><Button type="submit" variant="outline" disabled={busy}>Save documentation</Button></form></details>
    </>}
  </section>;
}
