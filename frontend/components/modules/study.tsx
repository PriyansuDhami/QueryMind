'use client';

import { useEffect, useRef, useState } from 'react';
import Link from 'next/link';
import { studyChapters, chapterMatches } from '@/lib/study-material';
import { Heading } from '../shared';
import { Button } from '../ui/button';
import styles from './study.module.css';
import StudyNotes from '../study-notes';

function topicFromLocation() {
  const requested = new URLSearchParams(window.location.search).get('topic');
  return studyChapters.find(chapter => chapter.id === requested)?.id ?? studyChapters[0].id;
}

export default function Study({ userId }: { userId: string }) {
  const [topic, setTopic] = useState(studyChapters[0].id);
  const [search, setSearch] = useState('');
  const articleHeading = useRef<HTMLHeadingElement>(null);
  useEffect(() => {
    const restore = () => setTopic(topicFromLocation());
    restore();
    window.addEventListener('popstate', restore);
    return () => window.removeEventListener('popstate', restore);
  }, []);
  const index = studyChapters.findIndex(chapter => chapter.id === topic);
  const chapter = studyChapters[index];
  const matches = studyChapters.filter(item => chapterMatches(item, search));
  const groups = [...new Set(matches.map(item => item.group))];

  function choose(id: string) {
    setTopic(id);
    const url = new URL(window.location.href);
    url.searchParams.set('topic', id);
    window.history.pushState(null, '', url);
    // Focus the changed chapter, including when navigating by keyboard.
    requestAnimationFrame(() => articleHeading.current?.focus());
  }

  return <div className={styles.study}>
    <Heading title="Study Notes" action={<Button asChild variant="outline" size="sm"><Link href="/practice">Open SQL Practice</Link></Button>}>
      Learn databases from the basics. Read in order or find a topic when you need it.
    </Heading>
    <div className={styles.layout}>
      <aside className={styles.contents} aria-label="Study chapters">
        <label htmlFor="study-search">Search notes</label>
        <input id="study-search" type="search" placeholder="Try ACID, keys, or joins" value={search} onChange={event => setSearch(event.target.value)} />
        <p className={styles.count} role="status">{matches.length} of {studyChapters.length} chapters{search.trim() ? ' match your search' : ''}</p>
        {matches.length === 0 ? <div className={styles.noResults}><p>No matching chapters. Try a shorter term.</p><Button variant="outline" size="sm" onClick={() => setSearch('')}>Clear search</Button></div> : <>
          <label className={styles.mobilePicker} htmlFor="study-topic">Choose a chapter
            <select id="study-topic" value={matches.some(item => item.id === topic) ? topic : ''} onChange={event => choose(event.target.value)}>
              <option value="" disabled>Select a matching chapter</option>
              {groups.map(group => <optgroup key={group} label={group}>{matches.filter(item => item.group === group).map(item => <option key={item.id} value={item.id}>{studyChapters.indexOf(item) + 1}. {item.title}</option>)}</optgroup>)}
            </select>
          </label>
          <nav className={styles.chapterNav} aria-label="Chapters">{groups.map(group => <div key={group}><h2>{group}</h2>{matches.filter(item => item.group === group).map(item => <a key={item.id} href={`/study?topic=${item.id}`} aria-current={item.id === topic ? 'page' : undefined} onClick={event => { if (!event.metaKey && !event.ctrlKey && !event.shiftKey && !event.altKey && event.button === 0) { event.preventDefault(); choose(item.id); } }}><span>{String(studyChapters.indexOf(item) + 1).padStart(2, '0')}</span>{item.title}</a>)}</div>)}</nav>
        </>}
      </aside>
      <article className={styles.article} aria-labelledby="study-chapter-title">
        <header><p className={styles.chapterNumber}>{chapter.group} · Chapter {index + 1} of {studyChapters.length}</p><div className={styles.chapterTitle}><h2 id="study-chapter-title" tabIndex={-1} ref={articleHeading}>{chapter.title}</h2><StudyNotes key={chapter.id} chapterId={chapter.id} userId={userId} /></div><p>{chapter.summary}</p></header>
        {index === 0 && <div className={styles.readingTip}>New to databases? Start here, then use Next chapter. The SQL examples use teaching tables; each practice exercise provides its own schema.</div>}
        {chapter.sections.map((section, sectionIndex) => <section key={section.title} aria-labelledby={`study-section-${sectionIndex}`}>
          <h3 id={`study-section-${sectionIndex}`}>{section.title}</h3>
          {section.paragraphs?.map(paragraph => <p key={paragraph}>{paragraph}</p>)}
          {section.bullets && <ul>{section.bullets.map(bullet => <li key={bullet}>{bullet}</li>)}</ul>}
          {section.table && <div className={styles.tableScroll} tabIndex={0} role="region" aria-label={`${section.title} table`}><table><caption>{section.title}</caption><thead><tr>{section.table.headers.map(header => <th key={header} scope="col">{header}</th>)}</tr></thead><tbody>{section.table.rows.map((row, rowIndex) => <tr key={rowIndex}>{row.map((value, columnIndex) => columnIndex === 0 ? <th key={columnIndex} scope="row">{value}</th> : <td key={columnIndex}>{value}</td>)}</tr>)}</tbody></table></div>}
          {section.code && <pre tabIndex={0} aria-label={`${section.title} example`}><code>{section.code}</code></pre>}
        </section>)}
        <section className={styles.revision} aria-labelledby="self-check-title"><h3 id="self-check-title">Check your understanding</h3><p>{chapter.question}</p><details key={chapter.id}><summary>Show answer</summary><p>{chapter.answer}</p></details></section>
        {chapter.sources && <section className={styles.references}><h3>Further reading</h3><ul>{chapter.sources.map(source => <li key={source.url}><a href={source.url} target="_blank" rel="noreferrer">{source.title}<span className={styles.external}> (opens in a new tab)</span></a></li>)}</ul></section>}
        <nav className={styles.pager} aria-label="Chapter navigation">{index > 0 ? <Button variant="outline" onClick={() => choose(studyChapters[index - 1].id)}>Previous chapter</Button> : <span />}{index < studyChapters.length - 1 ? <Button variant="outline" onClick={() => choose(studyChapters[index + 1].id)}>Next chapter</Button> : <Button asChild variant="outline"><Link href="/practice?start=1">Start a practice exercise</Link></Button>}</nav>
      </article>
    </div>
  </div>;
}
