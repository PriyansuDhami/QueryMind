'use client';
import { useEffect, useRef, useState, type FormEvent } from 'react';
import dynamic from 'next/dynamic';
import Link from 'next/link';
import { ThemeToggle } from './theme';
import { useRouter } from 'next/navigation';
import { BookOpen, LayoutDashboard, Network, PencilRuler, GraduationCap, History, Settings2, PanelLeftClose, PanelLeftOpen, Database, ChevronRight, Plus, Code2, Layers3, Menu, X, Loader2 } from 'lucide-react';
import { api, post, APIError, type DashboardData, type User } from '@/lib/api';
import { Button } from './ui/button';
const DatabaseMap = dynamic(() => import('./database-map'), { ssr: false, loading: () => <div className="editor-loading">Loading database map…</div> });
const Study = dynamic(() => import('./modules/study'), { loading: () => <div className="editor-loading">Loading study notes…</div> });
const navigation = [
  { key: 'dashboard', label: 'Dashboard', icon: LayoutDashboard }, { key: 'assistant', label: 'SQL Workspace', icon: Code2 }, { key: 'map', label: 'Database Map', icon: Network }, { key: 'designer', label: 'Table Designer', icon: PencilRuler }, { key: 'practice', label: 'Practice Mode', icon: GraduationCap }, { key: 'study', label: 'Study Notes', icon: BookOpen }, { key: 'history', label: 'Query History', icon: History }, { key: 'settings', label: 'Settings', icon: Settings2 },
];
const href = (key: string) => key === 'dashboard' ? '/' : `/${key}`;
import { useLoad, Notice } from './shared';
import Dashboard from './modules/dashboard';
import Assistant from './modules/assistant';
import Designer from './modules/designer';
import Practice from './modules/practice';
import QueryHistory from './modules/history';
import Settings from './modules/settings';
import { ConnectionProvider, DatabaseSelector, useConnection } from './connection-context';
export default function QueryMind({ module }: { module: string }) {
  const [user, setUser] = useState<User | null>(); const [collapsed, setCollapsed] = useState(false); const [mobile, setMobile] = useState(false); const [authError, setAuthError] = useState('');
  const [highlight, setHighlight] = useState<{ tables: string[]; columns: string[] }>({ tables: [], columns: [] });
  const menuTrigger = useRef<HTMLButtonElement>(null);
  const menu = useRef<HTMLElement>(null);
  useEffect(() => {
    if (!mobile) return;
    const previous = document.body.style.overflow;
    document.body.style.overflow = 'hidden';
    menu.current?.querySelector<HTMLButtonElement>('.mobile-close')?.focus();
    const onKey = (event: KeyboardEvent) => {
      if (event.key === 'Escape') { event.preventDefault(); setMobile(false); }
      if (event.key !== 'Tab') return;
      const items = Array.from(menu.current?.querySelectorAll<HTMLElement>('a, button') || []).filter(item => item.getClientRects().length > 0);
      const first = items[0], last = items.at(-1);
      if (event.shiftKey && document.activeElement === first) { event.preventDefault(); last?.focus(); }
      if (!event.shiftKey && document.activeElement === last) { event.preventDefault(); first?.focus(); }
    };
    document.addEventListener('keydown', onKey);
    return () => { document.body.style.overflow = previous; document.removeEventListener('keydown', onKey); menuTrigger.current?.focus(); };
  }, [mobile]);
  const router = useRouter();
  const [authVersion, setAuthVersion] = useState(0);
  useEffect(() => {
    let active = true;
    setAuthError('');
    api<User>('/auth/me').then(value => { if (active) setUser(value); }).catch(error => {
      if (!active) return;
      if (error instanceof APIError && error.status === 401) setUser(null);
      else setAuthError(error.message);
    });
    const stored = sessionStorage.getItem('qm-highlight');
    if (stored) { setHighlight(JSON.parse(stored)); sessionStorage.removeItem('qm-highlight'); }
    return () => { active = false; };
  }, [module, authVersion]);
  async function logout() { try { await post('/auth/logout'); setUser(null); router.push('/'); } catch (e) { setAuthError((e as Error).message); } }
  if (user === undefined) return <div className="boot"><div className="brand-mark"><Layers3 /></div>{authError ? <><Notice text={authError} error /><Button onClick={() => setAuthVersion(value => value + 1)}>Retry session check</Button></> : <p>Opening your workspace…</p>}</div>;
  if (!user) return <Auth onAuth={setUser} />;
  return <ConnectionProvider userId={user.id}>
    <div className={`app-shell ${collapsed ? 'collapsed' : ''} ${mobile ? 'mobile-open' : ''}`}>
      <a href="#main" className="skip-link">Skip to content</a>
      <button className="sidebar-backdrop" aria-label="Dismiss navigation" onClick={() => setMobile(false)} />
      <aside className="sidebar" ref={menu} aria-label="Workspace navigation">
        <button className="icon-button mobile-close" aria-label="Close navigation" onClick={() => setMobile(false)}><X size={20} /></button>
        <Link href="/" className="brand"><span className="brand-mark"><Layers3 size={22} /></span><span>Query<span className="brand-light">Mind</span></span></Link>
        <span className="nav-label">WORKSPACE</span>
        <nav aria-label="Main navigation">{navigation.map((n) => <Link key={n.key} href={href(n.key)} aria-current={module === n.key ? 'page' : undefined} title={collapsed ? n.label : undefined} className={`${module === n.key ? 'active' : ''} ${n.key === 'history' ? 'nav-divider' : ''}`} onClick={() => setMobile(false)}><n.icon size={19} /><span>{n.label}</span></Link>)}</nav>
        <div className="sidebar-bottom"><ConnectionIndicator /><button className="profile" onClick={() => router.push('/settings')}><span className="avatar">{user.name.slice(0, 1).toUpperCase()}</span><span><strong>{user.name}</strong><small>Personal account</small></span><Settings2 size={16} /></button></div>
      </aside>
      <div className="main-shell">
        <header className="topbar"><div className="actions"><button className="icon-button desktop-toggle" aria-label={collapsed ? 'Expand sidebar' : 'Collapse sidebar'} onClick={() => setCollapsed(!collapsed)}>{collapsed ? <PanelLeftOpen size={19} /> : <PanelLeftClose size={19} />}</button><button ref={menuTrigger} className="icon-button mobile-toggle" aria-label="Open navigation" aria-expanded={mobile} onClick={() => setMobile(true)}><Menu size={20} /></button><span className="breadcrumb"><span className="breadcrumb-root">Workspace <ChevronRight size={13} /></span><strong>{navigation.find(n => n.key === module)?.label}</strong></span></div><div className="topbar-right"><ThemeToggle /><DatabaseSelector /><Button asChild variant="outline" size="sm"><Link href="/assistant" className="new-query" aria-label="New query"><Plus size={15} /><span>New query</span></Link></Button></div></header>
        <main id="main"><Notice text={authError} error />{module === 'dashboard' && <Dashboard user={user} />}{module === 'assistant' && <Assistant />}{module === 'map' && <DatabaseMap highlighted={highlight.tables} highlightedColumns={highlight.columns} />}{module === 'designer' && <Designer />}{module === 'practice' && <Practice key={user.id} userId={user.id} />}{module === 'study' && <Study key={user.id} userId={user.id} />}{module === 'history' && <QueryHistory />}{module === 'settings' && <Settings user={user} logout={logout} />}</main>
      </div>
      <nav className="mobile-nav" aria-label="Quick navigation">{[
        { key: 'dashboard', label: 'Home', icon: LayoutDashboard }, { key: 'assistant', label: 'SQL', icon: Code2 },
        { key: 'practice', label: 'Practice', icon: GraduationCap }, { key: 'study', label: 'Study', icon: BookOpen },
      ].map(item => <Link key={item.key} href={href(item.key)} aria-current={module === item.key ? 'page' : undefined} onClick={() => setMobile(false)}><item.icon size={20} /><span>{item.label}</span></Link>)}</nav>
    </div>
  </ConnectionProvider>;
}

function ConnectionIndicator() {
  const { databasePath } = useConnection();
  const { data, error } = useLoad<DashboardData>(databasePath('/dashboard'));
  return <Link href="/settings" className="connection-indicator"><Database size={17} /><span><strong>{data?.connection.name || 'Database workspace'}</strong><small><i className={data?.connection.connected ? 'connected' : data ? 'disconnected' : ''} />{data ? data.connection.connected ? `${data.connection.dialect.toUpperCase()} · Connected` : 'Connection unavailable' : error ? 'Status unavailable' : 'Checking connection…'}</small></span></Link>;
}

function Auth({ onAuth }: { onAuth: (u: User) => void }) {
  const [register, setRegister] = useState(false); const [busy, setBusy] = useState(false); const [error, setError] = useState('');
  async function submit(e: FormEvent<HTMLFormElement>) { e.preventDefault(); setBusy(true); setError(''); const values = Object.fromEntries(new FormData(e.currentTarget)); try { onAuth(await post<User>(register ? '/auth/register' : '/auth/login', values)); } catch (e) { setError((e as Error).message); } finally { setBusy(false); } }
  return <div className="auth-page"><div className="auth-theme"><ThemeToggle /></div><div className="auth-form-wrap"><form className="auth-form" onSubmit={submit}><Link href="/" className="brand"><span className="brand-mark"><Layers3 size={20} /></span>QueryMind</Link><h2>{register ? 'Create an account' : 'Welcome back'}</h2><p>{register ? 'Create an account to save queries and practice progress.' : 'Sign in to your database workspace.'}</p><Notice text={error} error />{register && <label>Your name<input name="name" required maxLength={80} autoComplete="name" placeholder="Asha Rao" /></label>}<label>Email address<input name="email" type="email" required maxLength={254} autoComplete="email" placeholder="you@example.com" /></label><label>Password<input name="password" type="password" required minLength={12} maxLength={128} autoComplete={register ? 'new-password' : 'current-password'} placeholder="At least 12 characters" /></label><Button disabled={busy} type="submit">{busy && <Loader2 className="spin" size={16} />}{register ? 'Create account' : 'Sign in'}</Button><p className="auth-switch">{register ? 'Already have an account?' : 'New to QueryMind?'} <button type="button" onClick={() => { setRegister(!register); setError(''); }}>{register ? 'Sign in' : 'Create an account'}</button></p></form></div></div>;
}
