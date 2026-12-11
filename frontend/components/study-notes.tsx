'use client';

import { useEffect, useState } from 'react';
import { api, post } from '@/lib/api';
import { Button } from './ui/button';
import styles from './modules/study.module.css';

type SavedNote = { notes: string; doubts: string; revision: number; updated_at: string | null };
type Draft = Pick<SavedNote, 'notes' | 'doubts' | 'revision'>;

export default function StudyNotes({ chapterId, userId }: { chapterId: string; userId: string }) {
  const key = `qm-study-draft:${userId}:${chapterId}`;
  const path = `/study/notes/${chapterId}`;
  const [saved, setSaved] = useState<SavedNote>();
  const [draft, setDraft] = useState<Draft>({ notes: '', doubts: '', revision: 0 });
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);
  const [loading, setLoading] = useState(true);
  const [version, setVersion] = useState(0);
  const [selection, setSelection] = useState('');
  const [cacheAvailable, setCacheAvailable] = useState(true);
  const [message, setMessage] = useState('');
  const dirty = !!saved && (draft.notes !== saved.notes || draft.doubts !== saved.doubts);

  useEffect(() => {
    let active = true;
    setLoading(true); setError('');
    api<SavedNote>(path).then(value => {
      if (!active) return;
      setSaved(value);
      let restored: Draft = value;
      try {
        const stored = sessionStorage.getItem(key);
        if (stored) {
          const candidate = JSON.parse(stored);
          if (typeof candidate.notes === 'string' && candidate.notes.length <= 20000 && typeof candidate.doubts === 'string' && candidate.doubts.length <= 10000 && Number.isInteger(candidate.revision) && candidate.revision >= 0) restored = candidate;
        }
      } catch { setCacheAvailable(false); }
      setDraft(restored);
    }).catch(reason => { if (active) setError(reason.message); }).finally(() => { if (active) setLoading(false); });
    return () => { active = false; };
  }, [path, key, version]);

  useEffect(() => {
    function capture() {
      const selected = window.getSelection();
      const element = selected?.anchorNode?.parentElement;
      setSelection(element?.closest('article') && !element.closest('[data-study-notes]') ? selected?.toString().trim() ?? '' : '');
    }
    document.addEventListener('selectionchange', capture);
    return () => document.removeEventListener('selectionchange', capture);
  }, []);

  useEffect(() => {
    if (!dirty) return;
    function warn(event: BeforeUnloadEvent) { event.preventDefault(); }
    window.addEventListener('beforeunload', warn);
    return () => window.removeEventListener('beforeunload', warn);
  }, [dirty]);

  function change(next: Draft) {
    setDraft(next); setMessage('');
    try {
      if (saved && next.notes === saved.notes && next.doubts === saved.doubts) sessionStorage.removeItem(key);
      else sessionStorage.setItem(key, JSON.stringify(next));
    }
    catch { setCacheAvailable(false); }
  }

  async function save() {
    setBusy(true); setError(''); setMessage('');
    try {
      const result = await post<SavedNote>(path, { notes: draft.notes, doubts: draft.doubts, revision: draft.revision });
      setSaved(result); setDraft(result); setMessage('Notes and doubts saved to your account.');
      try { sessionStorage.removeItem(key); } catch { setCacheAvailable(false); }
    } catch (reason) { setError((reason as Error).message); }
    finally { setBusy(false); }
  }

  function reload() {
    if (dirty && !window.confirm('Replace your unsaved draft with the saved version? Copy any text you want to keep first.')) return;
    try { sessionStorage.removeItem(key); } catch { /* Server notes can still be read. */ }
    setVersion(value => value + 1);
  }

  return <section className={styles.personalNotes} data-study-notes aria-labelledby="personal-notes-title" aria-busy={loading || busy}>
    <h3 id="personal-notes-title">My notes and doubts</h3>
    <p>Private to your account, saved separately for this chapter. Select lesson text to add it to your notes.</p>
    {loading && <p role="status">Loading your notes…</p>}
    {error && <div role="alert" className={styles.noteError}><p>{error}</p><Button size="sm" variant="outline" disabled={busy || loading} onClick={reload}>{saved ? 'Reload saved notes' : 'Retry loading notes'}</Button></div>}
    <Button size="sm" variant="outline" disabled={!selection || !saved || loading || busy} onMouseDown={event => event.preventDefault()} onClick={() => {
      const text = [draft.notes, selection].filter(Boolean).join('\n\n');
      if (text.length > 20000) { setError('The selected text would exceed the notes limit. Select a shorter passage.'); return; }
      change({ ...draft, notes: text }); setSelection('');
    }}>Add selected text to notes</Button>
    <label htmlFor={`notes-${chapterId}`}>My notes <span>{draft.notes.length.toLocaleString()} / 20,000 characters</span></label>
    <textarea id={`notes-${chapterId}`} rows={7} maxLength={20000} disabled={loading || !saved || busy} placeholder="Write a summary in your own words or add a selected passage…" value={draft.notes} onChange={event => change({ ...draft, notes: event.target.value })} />
    <label htmlFor={`doubts-${chapterId}`}>My doubts and questions <span>{draft.doubts.length.toLocaleString()} / 10,000 characters</span></label>
    <textarea id={`doubts-${chapterId}`} rows={4} maxLength={10000} disabled={loading || !saved || busy} placeholder="What is unclear? Write questions to revisit or ask your teacher…" value={draft.doubts} onChange={event => change({ ...draft, doubts: event.target.value })} />
    <div className={styles.noteActions}><Button size="sm" variant="outline" disabled={loading || busy || !dirty} onClick={save}>{busy ? 'Saving…' : 'Save notes'}</Button><span role="status">{loading ? 'Loading saved status...' : !saved ? 'Saved status unavailable.' : message || (dirty ? `Unsaved changes${cacheAvailable ? ' · Draft kept in this tab' : ' · Save before leaving'}` : saved?.updated_at ? `Saved ${new Date(saved.updated_at).toLocaleString()}` : 'No saved notes yet.')}</span></div>
    {!cacheAvailable && <p className={styles.noteError}>This browser cannot keep a local draft. Save before changing chapters or leaving this page.</p>}
  </section>;
}
