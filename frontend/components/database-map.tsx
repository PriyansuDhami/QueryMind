'use client';
import { useCallback, useEffect, useMemo, useState, useRef } from 'react';
import { ReactFlow, Background, Controls, MiniMap, Handle, Position, useNodesState, useEdgesState, type NodeProps, type Node, type Edge } from '@xyflow/react';
import '@xyflow/react/dist/style.css';
import { KeyRound, Table2, Search, RefreshCw, LayoutGrid, PencilRuler } from 'lucide-react';
import Link from 'next/link';
import { useTheme } from './theme';
import { api, type Schema, type Table } from '@/lib/api';
import { Button } from './ui/button';
import { useConnection } from './connection-context';
type TableNode = Node<{ table: Table; highlighted: boolean; columns: string[] }>;
function SchemaNode({ data }: NodeProps<TableNode>) {
  return <div className={`schema-node ${data.highlighted ? 'highlighted' : ''}`}><Handle type="target" position={Position.Left} /><header><Table2 size={16} /><strong>{data.table.qualified_name || data.table.name}</strong><span>{data.table.columns.length}</span></header>{data.table.columns.map(c => <div className={`schema-column ${data.highlighted && data.columns.includes(c.name) ? 'column-highlight' : ''}`} key={c.name}><span>{c.primary_key ? <KeyRound size={12} className="key" /> : <span className="column-dot" />}{c.name}</span><small>{c.type.toLowerCase()}</small></div>)}<Handle type="source" position={Position.Right} /></div>;
}
const nodeTypes = { table: SchemaNode };
export default function DatabaseMap({ highlighted = [], highlightedColumns = [] }: { highlighted?: string[]; highlightedColumns?: string[] }) {
  const { theme } = useTheme();
  const { databasePath, databaseId, schemaRevision } = useConnection();
  const activeDatabase = useRef(databaseId); activeDatabase.current = databaseId;
  const [meta, setMeta] = useState<Schema>(); const [error, setError] = useState(''); const [search, setSearch] = useState(''); const [selected, setSelected] = useState<Table>();
  const [nodes, setNodes, onNodesChange] = useNodesState<TableNode>([]); const [edges, setEdges, onEdgesChange] = useEdgesState<Edge>([]);
  const load = useCallback(() => { setError(''); api<Schema>(databasePath('/schema')).then(value => { if (activeDatabase.current === value.database_id) setMeta(value); }).catch(e => { if (activeDatabase.current === databaseId) setError(e.message); }); }, [databaseId, schemaRevision]);
  useEffect(() => { setMeta(undefined); setSelected(undefined); setNodes([]); setEdges([]); }, [databaseId]);
  useEffect(load, [load]);
  function layout(schema: Schema) {
    setNodes(schema.tables.map((t, i) => ({ id: t.qualified_name || t.name, type: 'table', position: { x: (i % 2) * 370 + 40, y: Math.floor(i / 2) * 360 + 35 }, data: { table: t, highlighted: highlighted.includes(t.name), columns: highlightedColumns }, hidden: !!search && !t.name.includes(search.toLowerCase()) })));
    setEdges(schema.tables.flatMap(t => t.foreign_keys.map((fk, i) => ({ id: `${t.name}-${i}`, source: schema.tables.find(r => r.name === fk.referred_table && (!fk.referred_schema || r.schema === fk.referred_schema))?.qualified_name || fk.referred_table, target: t.qualified_name || t.name, label: fk.columns.join(', '), animated: false, style: { stroke: 'var(--purple-bright)', strokeWidth: 1.5 }, labelStyle: { fill: 'var(--text)', fontSize: 12 }, labelBgStyle: { fill: 'var(--panel)' }, type: 'smoothstep' }))));
  }
  useEffect(() => { if (meta) layout(meta); }, [meta, highlighted.join(','), highlightedColumns.join(',')]); // Layout changes only with schema/highlight refresh.
  useEffect(() => { setNodes(ns => ns.map(n => ({ ...n, hidden: !!search && !n.id.includes(search.toLowerCase()) }))); }, [search, setNodes]);
  return <><div className="page-heading"><div><h1>Database map</h1><p>Explore your tables and the relationships between them.</p></div><Button variant="outline" onClick={load}><RefreshCw size={16} />Refresh schema</Button></div>{error && <div className="notice error" role="alert">{error}</div>}<div className="map-toolbar"><label className="search-input"><Search size={16} /><input aria-label="Search tables" placeholder="Find a table…" value={search} onChange={e => setSearch(e.target.value)} /></label><Button variant="ghost" onClick={() => meta && layout(meta)}><LayoutGrid size={16} />Auto layout</Button></div><div className="map-canvas"><ReactFlow nodes={nodes} edges={edges} nodeTypes={nodeTypes} onNodesChange={onNodesChange} onEdgesChange={onEdgesChange} onNodeClick={(_, n) => setSelected(n.data.table)} fitView minZoom={0.25} maxZoom={1.5} colorMode={theme} nodesConnectable={false} deleteKeyCode={null}><Background color="var(--border-strong)" gap={24} size={1} /><Controls showInteractive={false} /><MiniMap nodeColor="var(--purple-bright)" maskColor="var(--map-mask)" /></ReactFlow>{!meta && !error && <div className="map-loading">Inspecting live schema…</div>}{selected && <aside className="map-detail"><button className="close" onClick={() => setSelected(undefined)} aria-label="Close table details">×</button><span className="eyebrow">TABLE DETAILS</span><h3>{selected.name}</h3><p>{selected.columns.length} columns · {selected.foreign_keys.length} foreign keys</p>{selected.columns.map(c => <div key={c.name}><strong>{c.name}</strong><span>{c.type} {c.primary_key ? '· Primary key' : c.nullable ? '· Nullable' : '· Required'}</span></div>)}<Button asChild size="sm" variant="outline"><Link href={`/designer?table=${selected.name}&database=${databaseId}`}><PencilRuler size={15} />Draft a change</Link></Button></aside>}</div><p className="footnote">Live metadata · Moving tables changes the canvas layout only.</p></>;
}
