'use client';
import { useState, useEffect, type ReactNode } from 'react';
import { CircleHelp, CheckCircle2 } from 'lucide-react';
import { api } from '@/lib/api';
export function useLoad<T>(path: string) {
  const [data, setData] = useState<T>(); const [error, setError] = useState(''); const [version, setVersion] = useState(0);
  useEffect(() => { let active = true; setError(''); setData(undefined); api<T>(path).then(d => { if (active) setData(d); }).catch(e => { if (active) setError(e.message); }); return () => { active = false; }; }, [path, version]);
  return { data, error, reload: () => setVersion(x => x + 1) };
}
export function Notice({ text, error = false }: { text: string; error?: boolean }) { return text ? <div className={`notice ${error ? 'error' : ''}`} role={error ? 'alert' : 'status'}>{error ? <CircleHelp size={17} /> : <CheckCircle2 size={17} />}<span>{text}</span></div> : null; }
export function Empty({ icon, title, children }: { icon?: ReactNode; title: string; children: ReactNode }) { return <div className="empty-state">{icon}<h3>{title}</h3><p>{children}</p></div>; }
export function Status({ status }: { status: string }) { return <span className={`badge ${['executed', 'Accepted', 'Easy'].includes(status) ? 'green' : ['error', 'Wrong Answer', 'Hard', 'Execution Error', 'Syntax Error'].includes(status) ? 'red' : 'violet'}`}>{status === 'executed' ? 'Completed' : status}</span>; }
export function Heading({ eyebrow, title, children, action }: { eyebrow?: string; title: string; children?: ReactNode; action?: ReactNode }) { return <div className="page-heading"><div>{eyebrow && <span className="eyebrow">{eyebrow}</span>}<h1>{title}</h1>{children != null && <p>{children}</p>}</div>{action}</div>; }
