'use client';
import { useState } from 'react';
import { BarChart3, Table2, Download } from 'lucide-react';
import { BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer, CartesianGrid } from 'recharts';
import type { Results } from '@/lib/api';
import { Button } from './ui/button';
export default function ResultView({ result }: { result: Results }) {
  const [chart, setChart] = useState(false);
  const numberIndex = result.columns.findIndex((column, i) => !/(^id$|_id$)/i.test(column) && result.rows.some(r => typeof r[i] === 'number'));
  function download() {
    const cell = (v: unknown) => { let text = v == null ? '' : String(v); if (/^[=+@\-\t\r]/.test(text)) text = "'" + text; return '"' + text.replaceAll('"', '""') + '"'; };
    const csv = [result.columns, ...result.rows].map(r => r.map(cell).join(',')).join('\r\n');
    const url = URL.createObjectURL(new Blob([csv], { type: 'text/csv;charset=utf-8' })); const a = document.createElement('a'); a.href = url; a.download = 'querymind-results.csv'; a.click(); URL.revokeObjectURL(url);
  }
  return <div className="result-view"><div className="result-header"><div><strong>Query results</strong><span className="muted">{result.rows.length} rows {result.duration_ms !== undefined && `· ${result.duration_ms} ms`}</span></div><div className="actions"><Button size="sm" variant="ghost" onClick={() => setChart(false)} aria-label="Table view"><Table2 size={16} /></Button><Button size="sm" variant="ghost" disabled={numberIndex < 0} onClick={() => setChart(true)} aria-label="Chart view"><BarChart3 size={16} /></Button><Button size="sm" variant="ghost" onClick={download}><Download size={15} /> CSV</Button></div></div>{chart ? <div style={{ height: 280, padding: 20 }}><ResponsiveContainer><BarChart data={result.rows.slice(0, 30).map(r => ({ label: String(r[0]), value: r[numberIndex] }))}><CartesianGrid stroke="var(--border-strong)" vertical={false} /><XAxis dataKey="label" stroke="var(--muted)" /><YAxis stroke="var(--muted)" /><Tooltip contentStyle={{ background: 'var(--panel)', color: 'var(--text)', border: '1px solid var(--border-strong)', borderRadius: 8 }} /><Bar dataKey="value" fill="var(--purple-bright)" radius={[4, 4, 0, 0]} /></BarChart></ResponsiveContainer></div> : <div className="table-scroll"><table><thead><tr>{result.columns.map((c, i) => <th key={i}>{c}</th>)}</tr></thead><tbody>{result.rows.map((row, i) => <tr key={i}>{row.map((v, j) => <td key={j}>{v == null ? <span className="null">NULL</span> : String(v)}</td>)}</tr>)}</tbody></table>{!result.rows.length && <p className="empty-small">Query completed with no rows.</p>}</div>}</div>;
}
