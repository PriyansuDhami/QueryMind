'use client';
import { useEffect } from 'react';
import Link from 'next/link';
import { Database, RefreshCw } from 'lucide-react';
import type { Schema } from '@/lib/api';
import { useLoad, Notice } from './shared';
import { useConnection } from './connection-context';
import { Button } from './ui/button';

export default function SchemaBrowser({ expanded = false }: { expanded?: boolean }) {
  const { databasePath, schemaRevision } = useConnection();
  const { data, error, reload } = useLoad<Schema & { schemas?: string[] }>(databasePath('/schema'));
  useEffect(() => { if (schemaRevision) reload(); }, [schemaRevision]);
  return <section className={`panel schema-summary ${expanded ? 'schema-browser-expanded' : ''}`}><div className="section-heading"><h2><Database size={17} />Connected schema</h2><Button variant="ghost" size="sm" onClick={reload} aria-label="Refresh schema browser"><RefreshCw size={14} /></Button></div><Notice text={error} error /><p>{data?.name || 'Inspecting live schema…'}{data?.schemas?.length ? ` · ${data.schemas.join(', ')}` : ''}</p>{data && !data.tables.length && <p>No tables or views in this connection. Create a table in the SQL editor, then approve the preview.</p>}{data?.tables.map(table => <details key={table.qualified_name || table.name} open={expanded || undefined}><summary><Database size={14} />{table.qualified_name || table.name}<small>{table.kind === 'view' ? 'view' : table.columns.length}</small></summary>{table.columns.map(column => <div key={column.name}><span>{column.primary_key ? 'PK · ' : ''}{column.name}</span><small>{column.type.toLowerCase()}{column.nullable ? '' : ' · required'}</small></div>)}{table.foreign_keys.map((fk, index) => <p className="schema-relationship" key={index}>{fk.columns.join(', ')} references {fk.referred_schema ? fk.referred_schema + '.' : ''}{fk.referred_table} ({fk.referred_columns.join(', ')})</p>)}{table.indexes?.map(index => <p className="schema-relationship" key={index.name}>{index.unique ? 'Unique index' : 'Index'}: {index.name} ({index.columns.join(', ')})</p>)}</details>)}<Link href="/map" className="schema-map-link">Open database map</Link></section>;
}
