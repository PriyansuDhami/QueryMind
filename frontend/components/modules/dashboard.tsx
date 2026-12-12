'use client';

import type { ReactNode } from 'react';
import { BookOpen, ChevronRight, Code2, Database, GraduationCap, Network, PencilRuler, RefreshCw } from 'lucide-react';
import Link from 'next/link';
import type { DashboardData, User } from '@/lib/api';
import { Empty, Heading, Notice, Status, useLoad } from '../shared';
import { Button } from '../ui/button';
import styles from './dashboard.module.css';
import { useConnection } from '../connection-context';

const tools = [
  { href: '/assistant', title: 'SQL Workspace', description: 'Write, review, and run SQL queries.', icon: Code2 },
  { href: '/map', title: 'Schema Explorer', description: 'Inspect tables, columns, and foreign keys.', icon: Network },
  { href: '/designer', title: 'Table Designer', description: 'Design tables and review migration drafts.', icon: PencilRuler },
  { href: '/practice', title: 'SQL Practice', description: 'Solve exercises and track your progress.', icon: GraduationCap },
  { href: '/study', title: 'Study Notes', description: 'Learn database fundamentals, SQL, and DBMS concepts.', icon: BookOpen },
];

export default function Dashboard({ user }: { user: User }) {
  const { databasePath } = useConnection();
  const { data, error, reload } = useLoad<DashboardData>(databasePath('/dashboard'));
  const loading = !data && !error;
  const connection = data?.connection;
  const connectionStatus = error ? 'Status unavailable' : loading ? 'Checking connection…' : connection?.connected ? 'Connected' : 'Disconnected';
  const connectionClass = connection?.connected ? styles.connected : data ? styles.disconnected : styles.pending;

  return (
    <div className={styles.dashboard}>
      <Heading title="Dashboard" action={<span className={styles.user}><span className={styles.userAvatar} aria-hidden="true">{user.name.slice(0, 1).toUpperCase()}</span><span>Signed in as <strong>{user.name}</strong></span></span>}>
        Manage your database connection, SQL queries, and practice activity.
      </Heading>
      {data && data.queries === 0 && data.solved === 0 && <section className={`panel ${styles.onboarding}`} aria-label="Getting started"><div><h2>New to SQL?</h2><p>Read database basics or start a guided SQL exercise.</p></div><div className={styles.onboardingActions}><Button asChild variant="outline"><Link href="/study">Read database basics</Link></Button><Button asChild variant="outline"><Link href="/practice?start=1">Start learning SQL</Link></Button></div></section>}
      {error && <Notice text={`Unable to load dashboard data. ${error}`} error />}
      <section className={`panel ${styles.connection}`} aria-labelledby="active-database-title" aria-busy={loading}>
        <div className={styles.connectionIdentity}>
          <span className={styles.connectionIcon}><Database size={20} strokeWidth={1.5} aria-hidden="true" /></span>
          <div>
            <h2 id="active-database-title">Active database</h2>
            <p className={styles.databaseName}>{connection?.name ?? (loading ? 'Loading connection…' : 'Connection details unavailable')}</p>
          </div>
        </div>
        <div className={styles.connectionDetails}>
          {connection && connection.dialect !== 'unknown' && <span className={styles.engine}>{connection.dialect.toUpperCase()}</span>}
          <span className={`${styles.connectionStatus} ${connectionClass}`} role="status"><i aria-hidden="true" />{connectionStatus}</span>
        </div>
        <div className={styles.connectionActions}>
          <Button variant="outline" size="sm" disabled={loading} onClick={reload}><RefreshCw size={14} aria-hidden="true" />Refresh</Button>
          <Button asChild variant="outline" size="sm"><Link href="/settings">Connection settings</Link></Button>
        </div>
        {connection && !connection.connected && <p className={styles.connectionWarning}>The database could not be reached. Check connection settings, then refresh. Practice and saved query history remain available.</p>}
      </section>
      <section className={styles.statistics} aria-label="Database statistics" aria-busy={loading}>
        <Statistic label="Tables" value={connection?.connected ? connection.tables : '—'} detail={loading ? 'Loading schema…' : error ? 'Data unavailable' : connection?.connected ? 'In the active database' : 'Database disconnected'} />
        <Statistic label="Queries" value={data?.queries ?? '—'} detail={loading ? 'Loading query count…' : error ? 'Data unavailable' : 'In your query history'} />
        <Statistic label="Practice Progress" value={data ? `${data.solved} / ${data.question_count}` : '—'} detail={loading ? 'Loading progress…' : error ? 'Data unavailable' : 'Challenges solved'}>
          {data && data.question_count > 0 && <progress className={styles.progress} value={data.solved} max={data.question_count} aria-label="Practice challenges solved" />}
        </Statistic>
      </section>
      <section aria-labelledby="workspace-title">
        <div className={styles.sectionHeading}><h2 id="workspace-title">Workspace</h2></div>
        <div className={styles.tools}>
          {tools.map(tool => (
            <Link href={tool.href} className={styles.tool} key={tool.href}>
              <span className={styles.toolIcon}><tool.icon size={19} strokeWidth={1.5} aria-hidden="true" /></span>
              <h3>{tool.title}</h3>
              <p>{tool.description}</p><ChevronRight size={14} strokeWidth={1.5} className={styles.toolArrow} aria-hidden="true" />
            </Link>
          ))}
        </div>
      </section>
      <section className={`panel ${styles.recent}`} aria-labelledby="recent-queries-title" aria-busy={loading}>
        <div className={styles.sectionHeading}>
          <h2 id="recent-queries-title">Recent Queries</h2>
          <Button asChild variant="ghost" size="sm"><Link href="/history">View history</Link></Button>
        </div>
        {loading ? <p className={styles.dataState} role="status">Loading recent queries…</p> : error ? (
          <div className={styles.dataState}><p>Recent queries could not be loaded.</p><Button variant="outline" size="sm" onClick={reload}>Retry</Button></div>
        ) : data?.recent.length ? (
          <div className={styles.tableScroll} role="region" aria-label="Recent queries table" tabIndex={0}>
            <table>
              <caption className={styles.visuallyHidden}>Your most recent generated and executed queries</caption>
              <thead><tr><th scope="col">Query</th><th scope="col">Status</th><th scope="col">Created</th><th scope="col"><span className={styles.visuallyHidden}>Actions</span></th></tr></thead>
              <tbody>{data.recent.map(query => (
                <tr key={query.id}>
                  <td className={styles.queryCell}>
                    <Link href={`/assistant?query=${query.id}`} className={styles.queryTitle}>{query.question}</Link>
                    <code className={styles.sql} title={query.sql}>{query.sql}</code>
                  </td>
                  <td><Status status={query.status} /></td>
                  <td><time dateTime={query.created_at}>{new Date(query.created_at).toLocaleString(undefined, { month: 'short', day: 'numeric', hour: '2-digit', minute: '2-digit' })}</time></td>
                  <td><Button asChild size="sm" variant="ghost"><Link href={`/assistant?query=${query.id}`} aria-label={`Open query: ${query.question}`}>Open</Link></Button></td>
                </tr>
              ))}</tbody>
            </table>
          </div>
        ) : (
          <Empty title="No recent queries">Queries appear here after you generate or execute SQL.<span className={styles.emptyActions}><Button asChild variant="outline" size="sm"><Link href="/assistant">Open SQL Workspace</Link></Button></span></Empty>
        )}
      </section>
    </div>
  );
}

function Statistic({ label, value, detail, children }: { label: string; value: string | number; detail: string; children?: ReactNode }) {
  return <div className={`panel ${styles.statistic}`}><h2>{label}</h2><strong className={styles.statisticValue}>{value}</strong><p>{detail}</p>{children}</div>;
}
