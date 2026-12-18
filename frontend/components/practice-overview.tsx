'use client';

import { ArrowUpRight } from 'lucide-react';
import { Button } from './ui/button';
import { Notice, Status } from './shared';
import styles from './practice-catalog.module.css';

export type DailyStatus = {
  date: string; timezone: string;
  question: { id: number; title: string; difficulty: string; topics: string[] } | null;
  next_release_at: string | null;
};

type Props = {
  solved: number; total?: number; onStart?: () => void;
  daily?: DailyStatus; dailyError: string; dailySolved: boolean;
  onDaily: (id: number) => void;
};

export default function PracticeOverview({ solved, total, onStart, daily, dailyError, dailySolved, onDaily }: Props) {
  return <div className={styles.overview}>
    <section className={styles.progress} aria-labelledby="practice-progress-title">
      <h2 id="practice-progress-title">Practice progress</h2>
      <div className={styles.progressValue}><strong>{total === undefined ? '—' : solved}</strong><span>/ {total ?? '—'} solved</span></div>
      <div className="progress-track" {...(total === undefined ? {} : { role: 'progressbar', 'aria-label': 'Solved challenges', 'aria-valuemin': 0, 'aria-valuemax': total || 1, 'aria-valuenow': solved })}><div style={{ width: `${total ? solved / total * 100 : 0}%` }} /></div>
      {onStart && <Button variant="ghost" size="sm" onClick={onStart}>Start an easy exercise <ArrowUpRight size={14} aria-hidden="true" /></Button>}
    </section>
    <section className={styles.daily} aria-labelledby="daily-title">
      <div className={styles.dailyHeading}><h2 id="daily-title">Daily question</h2>{daily && <time dateTime={daily.date}>{new Date(`${daily.date}T12:00:00+05:30`).toLocaleDateString('en-IN', { timeZone: 'Asia/Kolkata', day: 'numeric', month: 'short' })} · IST</time>}</div>
      {daily ? <>
        {daily.question ? <div className={styles.dailyQuestion}><h3>{daily.question.title}</h3><Status status={daily.question.difficulty} /></div> : <p className={styles.dailyEmpty}>All scheduled questions have been released. Previous questions are available in the Daily tab.</p>}
        <div className={styles.dailyFooter}>{daily.next_release_at && <small>Next: {new Date(daily.next_release_at).toLocaleDateString('en-IN', { timeZone: 'Asia/Kolkata', day: 'numeric', month: 'short' })}, 12:00 AM IST</small>}{daily.question && <Button size="sm" onClick={() => onDaily(daily.question!.id)}>{dailySolved ? 'Review daily question' : 'Solve daily question'}<ArrowUpRight size={14} aria-hidden="true" /></Button>}</div>
      </> : <p role="status" className={styles.dailyEmpty}>{dailyError ? 'Daily question could not be loaded.' : 'Loading daily question…'}</p>}
      <Notice text={dailyError} error />
    </section>
  </div>;
}
