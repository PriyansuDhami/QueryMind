'use client';
import { createContext, useContext, useEffect, useState, type ReactNode } from 'react';
import { api } from '@/lib/api';

export type DatabaseConnection = { id: string; name: string; dialect: string; permissions: string[]; managed: boolean; schemas: string[]; provisioning: string };
type ConnectionState = { connections: DatabaseConnection[]; connection?: DatabaseConnection; databaseId: string; selectDatabase: (id: string) => void; reloadConnections: () => Promise<void>; schemaRevision: number; refreshSchema: () => void; databasePath: (path: string) => string; error: string };
const Context = createContext<ConnectionState | null>(null);

export function ConnectionProvider({ userId, children }: { userId: string; children: ReactNode }) {
  const [connections, setConnections] = useState<DatabaseConnection[]>([]);
  const [databaseId, setDatabaseId] = useState('');
  const [schemaRevision, setSchemaRevision] = useState(0);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const key = `qm-active-database:${userId}`;
  async function reloadConnections() {
    const values = await api<DatabaseConnection[]>('/connections');
    setConnections(values); setError('');
    setDatabaseId(current => values.some(c => c.id === current) ? current : values.some(c => c.id === localStorage.getItem(key)) ? localStorage.getItem(key)! : values[0]?.id || '');
  }
  useEffect(() => { reloadConnections().catch(e => setError(e.message)).finally(() => setLoading(false)); }, [userId]);
  function selectDatabase(id: string) {
    if (!connections.some(c => c.id === id)) return;
    setDatabaseId(id); localStorage.setItem(key, id); setSchemaRevision(v => v + 1);
  }
  function databasePath(path: string) {
    // Preserve the legacy default route contract; custom connections always carry explicit scope.
    if (!databaseId || databaseId === connections[0]?.id) return path;
    return `${path}${path.includes('?') ? '&' : '?'}database_id=${encodeURIComponent(databaseId)}`;
  }
  if (loading) return <div className="boot"><p>Loading database connections…</p></div>;
  return <Context.Provider value={{ connections, connection: connections.find(c => c.id === databaseId), databaseId, selectDatabase, reloadConnections, schemaRevision, refreshSchema: () => setSchemaRevision(v => v + 1), databasePath, error }}>{children}</Context.Provider>;
}

export function useConnection() {
  const value = useContext(Context);
  if (!value) throw new Error('Database components require ConnectionProvider.');
  return value;
}

export function DatabaseSelector() {
  const { connections, databaseId, selectDatabase, error } = useConnection();
  return <label className="database-selector"><span>Database</span><select aria-label="Active database" value={databaseId} onChange={e => selectDatabase(e.target.value)}>{connections.map(c => <option key={c.id} value={c.id}>{c.name} · {c.dialect}</option>)}</select>{error && <small>{error}</small>}</label>;
}
