'use client';
import { useCallback, useEffect, useState, useRef } from 'react';
import { ReactFlow, Background, Controls, Handle, Position, useNodesState, useEdgesState, type NodeProps, type Node, type Edge } from '@xyflow/react';
import '@xyflow/react/dist/style.css';
import { KeyRound, Table2, Search, RefreshCw, LayoutGrid, PencilRuler } from 'lucide-react';
import Link from 'next/link';
import { useTheme } from './theme';
import { api, type Schema, type Table } from '@/lib/api';
import { Button } from './ui/button';
import { Empty, Heading, Notice } from './shared';
import { useConnection } from './connection-context';

type TableNode = Node<{ table: Table; highlighted: boolean; columns: string[] }>;
function SchemaNode({ data }: NodeProps<TableNode>) {
  return <div className={`schema-node ${data.highlighted ? 'highlighted' : ''}`}><Handle type="target" position={Position.Left} /><header><Table2 size={16} /><strong>{data.table.qualified_name || data.table.name}</strong><span>{data.table.columns.length}</span></header>{data.table.columns.map(c => <div className={`schema-column ${data.highlighted && data.columns.includes(c.name) ? 'column-highlight' : ''}`} key={c.name}><span>{c.primary_key ? <KeyRound size={12} className="key" /> : <span className="column-dot" />}{c.name}</span><small>{c.type.toLowerCase()}</small></div>)}<Handle type="source" position={Position.Right} /></div>;
}
const nodeTypes = { table: SchemaNode };
const tableId = (table: Table) => table.qualified_name || table.name;

export default function DatabaseMap({ highlighted = [], highlightedColumns = [] }: { highlighted?: string[]; highlightedColumns?: string[] }) {
  const { theme } = useTheme();
  const { databasePath, databaseId, connection, connections, selectDatabase, schemaRevision } = useConnection();
  // The first connection is the installation's teaching dataset, not a user database.
  const userConnections = connections.slice(1);
  const isUserDatabase = userConnections.some(item => item.id === databaseId);
  const [meta, setMeta] = useState<Schema>();
  const [error, setError] = useState('');
  const [search, setSearch] = useState('');
  const [selected, setSelected] = useState<Table>();
  const [view, setView] = useState<'tables' | 'diagram'>();
  const [mobile, setMobile] = useState(false);
  const request = useRef<AbortController | null>(null);
  const [nodes, setNodes, onNodesChange] = useNodesState<TableNode>([]);
  const [edges, setEdges, onEdgesChange] = useEdgesState<Edge>([]);
  const current = meta?.database_id === databaseId && isUserDatabase ? meta : undefined;
  const tableView = view ? view === 'tables' : mobile;
  useEffect(() => {
    const media = window.matchMedia('(max-width: 760px)');
    const sync = () => setMobile(media.matches);
    sync(); media.addEventListener('change', sync);
    return () => media.removeEventListener('change', sync);
  }, []);
  const load = useCallback(() => {
    request.current?.abort();
    setError(''); setMeta(undefined); setSelected(undefined);
    if (!isUserDatabase) return;
    const controller = new AbortController(); request.current = controller;
    api<Schema>(databasePath('/schema'), { signal: controller.signal }).then(value => {
      if (!controller.signal.aborted && value.database_id === databaseId) setMeta(value);
    }).catch(e => { if (!controller.signal.aborted) setError(e.message); });
  }, [databaseId, schemaRevision, isUserDatabase]);
  useEffect(() => { setSearch(''); load(); return () => request.current?.abort(); }, [load]);
  function layout(schema: Schema) {
    setNodes(schema.tables.map((table, index) => ({ id: tableId(table), type: 'table', hidden: !tableId(table).toLowerCase().includes(search.toLowerCase()), position: { x: (index % 2) * 370 + 40, y: Math.floor(index / 2) * 360 + 35 }, data: { table, highlighted: highlighted.includes(table.name), columns: highlightedColumns } })));
    setEdges(schema.tables.flatMap(table => table.foreign_keys.flatMap((fk, index) => {
      const target = schema.tables.find(other => other.name === fk.referred_table && (!fk.referred_schema || other.schema === fk.referred_schema));
      return target ? [{ id: `${tableId(table)}-${index}`, source: tableId(target), target: tableId(table), label: fk.columns.join(', '), style: { stroke: 'var(--purple-bright)', strokeWidth: 1.5 }, labelStyle: { fill: 'var(--text)', fontSize: 12 }, labelBgStyle: { fill: 'var(--panel)' }, type: 'smoothstep' }] : [];
    })));
  }
  useEffect(() => { if (current) layout(current); }, [current, highlighted.join(','), highlightedColumns.join(',')]);
  useEffect(() => { setNodes(items => items.map(node => ({ ...node, hidden: !node.id.toLowerCase().includes(search.toLowerCase()) }))); }, [search, current, setNodes]);
  const filtered = current?.tables.filter(table => tableId(table).toLowerCase().includes(search.toLowerCase())) || [];
  return <>
    <Heading title="Database map">{isUserDatabase ? connection?.name : 'Explore your database tables.'}</Heading>
    {!isUserDatabase ? <section className="panel map-empty"><Empty title="Choose your database">Add or select your own database to see its tables.</Empty>{userConnections.length > 0 && <label>Database<select aria-label="Map database" value="" onChange={event => selectDatabase(event.target.value)}><option value="" disabled>Select a database</option>{userConnections.map(item => <option key={item.id} value={item.id}>{item.name}</option>)}</select></label>}<Button asChild variant="outline"><Link href="/settings">Add a database</Link></Button></section> : <>
      <Notice text={error} error />
      <div className="map-toolbar">
        <label className="search-input"><Search size={16} /><input aria-label="Search tables" placeholder="Find a table" value={search} onChange={event => setSearch(event.target.value)} /></label>
        <div className="tabs" aria-label="Schema view"><button aria-pressed={tableView} className={tableView ? 'active' : ''} onClick={() => setView('tables')}>Tables</button><button aria-pressed={!tableView} className={!tableView ? 'active' : ''} onClick={() => setView('diagram')}>Diagram</button></div>
        <Button variant="ghost" onClick={load}><RefreshCw size={16} />Refresh schema</Button>
      </div>
      {!current ? <section className="panel"><Empty title={error ? 'Schema unavailable' : 'Loading tables…'}>{error ? <Button variant="outline" onClick={load}>Retry</Button> : 'Reading your database.'}</Empty></section> : !current.tables.length ? <section className="panel"><Empty title="No tables yet"><Button asChild variant="outline"><Link href="/designer">Design a table</Link></Button></Empty></section> : !filtered.length ? <Empty title="No matching tables">Try another table name.</Empty> : tableView ? <div className="map-table-list">{filtered.map(table => <details key={tableId(table)} className="panel map-table-card"><summary><Table2 size={18} /><strong>{tableId(table)}</strong><span>{table.columns.length} columns</span></summary><div className="map-table-columns">{table.columns.map(column => <div key={column.name}><span>{column.primary_key && <KeyRound size={13} aria-label="Primary key" />}{column.name}</span><code>{column.type.toLowerCase()}</code></div>)}{table.foreign_keys.filter(fk => current.tables.some(other => other.name === fk.referred_table && (!fk.referred_schema || other.schema === fk.referred_schema))).map((fk, index) => <p key={index}>{fk.columns.join(', ')} → {fk.referred_table}.{fk.referred_columns.join(', ')}</p>)}<Button asChild variant="ghost"><Link href={`/designer?table=${encodeURIComponent(table.name)}&database=${databaseId}`}>Draft a change</Link></Button></div></details>)}</div> : <>
        <div className="map-diagram-actions"><Button variant="ghost" onClick={() => layout(current)}><LayoutGrid size={16} />Auto layout</Button></div>
        <div className="map-canvas"><ReactFlow nodes={nodes} edges={edges} nodeTypes={nodeTypes} onNodesChange={onNodesChange} onEdgesChange={onEdgesChange} onNodeClick={(_, node) => setSelected(node.data.table)} fitView minZoom={0.25} maxZoom={1.5} colorMode={theme} nodesConnectable={false} deleteKeyCode={null}><Background color="var(--border-strong)" gap={24} size={1} /><Controls showInteractive={false} /></ReactFlow>{selected && <aside className="map-detail"><button className="close" onClick={() => setSelected(undefined)} aria-label="Close table details">×</button><h3>{selected.name}</h3>{selected.columns.map(column => <div key={column.name}><strong>{column.name}</strong><span>{column.type}{column.primary_key ? ' · Primary key' : ''}</span></div>)}<Button asChild size="sm" variant="outline"><Link href={`/designer?table=${encodeURIComponent(selected.name)}&database=${databaseId}`}><PencilRuler size={15} />Draft a change</Link></Button></aside>}</div>
      </>}
    </>}
  </>;
}
