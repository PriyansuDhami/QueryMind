'use client';

import { useEffect, useRef, useState } from 'react';
import { NotebookPen, X } from 'lucide-react';
import { api, post } from '@/lib/api';
import { Button } from './ui/button';
import styles from './modules/study.module.css';

type SavedNote = { notes: string; doubts: string; revision: number; updated_at: string | null };
type Draft = Pick<SavedNote, 'notes' | 'revision'>;

export default function StudyNotes({ chapterId, userId }: { chapterId: string; userId: string }) {
  const [open, setOpen] = useState(false);
  const trigger = useRef<HTMLButtonElement>(null);
  const editor = useRef<HTMLTextAreaElement>(null);
  const panelId = `personal-notes-${chapterId}`;
  const key = `qm-study-draft:${userId}:${chapterId}`;
  const path = `/study/notes/${chapterId}`;
  const [saved, setSaved] = useState<SavedNote>();
  const [draft, setDraft] = useState<Draft>({ notes: '', revision: 0 });
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);
  const [loading, setLoading] = useState(true);
  const [version, setVersion] = useState(0);
  const [selection, setSelection] = useState('');
  const [cacheAvailable, setCacheAvailable] = useState(true);
  const [message, setMessage] = useState('');
  const dirty = !!saved && (draft.notes !== saved.notes);

  useEffect(() => {
    if (!open) return;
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
          if (typeof candidate.notes === 'string' && candidate.notes.length <= 20000 && Number.isInteger(candidate.revision) && candidate.revision >= 0) restored = candidate;
        }
      } catch { setCacheAvailable(false); }
      setDraft(restored);
    }).catch(reason => { if (active) setError(reason.message); }).finally(() => { if (active) setLoading(false); });
    return () => { active = false; };
  }, [path, key, version, open]);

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

  useEffect(() => {
    if (open && saved && !loading) editor.current?.focus();
  }, [open, saved, loading]);

  function close() { setOpen(false); trigger.current?.focus(); }

  function change(next: Draft) {
    setDraft(next); setMessage('');
    try {
      if (saved && next.notes === saved.notes) sessionStorage.removeItem(key);
      else sessionStorage.setItem(key, JSON.stringify(next));
    }
    catch { setCacheAvailable(false); }
  }

  async function save() {
    setBusy(true); setError(''); setMessage('');
    try {
      const result = await post<SavedNote>(path, { notes: draft.notes, doubts: saved?.doubts ?? '', revision: draft.revision });
      setSaved(result); setDraft(result); setMessage('Notes saved to your account.');
      try { sessionStorage.removeItem(key); } catch { setCacheAvailable(false); }
    } catch (reason) { setError((reason as Error).message); }
    finally { setBusy(false); }
  }

  function reload() {
    if (dirty && !window.confirm('Replace your unsaved draft with the saved version? Copy any text you want to keep first.')) return;
    try { sessionStorage.removeItem(key); } catch { /* Server notes can still be read. */ }
    setVersion(value => value + 1);
  }

  return <div className={styles.notesControl} data-study-notes>
    <button type="button" ref={trigger} className={styles.notesToggle} title="Notes" aria-label={open ? 'Close notes' : 'Open notes'} aria-expanded={open} aria-controls={panelId} onClick={() => open ? close() : setOpen(true)}><NotebookPen size={18} aria-hidden="true" /></button>
    <section hidden={!open} id={panelId} className={styles.personalNotes} aria-labelledby={`${panelId}-title`} aria-busy={loading || busy} onKeyDown={event => { if (event.key === 'Escape') { event.stopPropagation(); close(); } }}>
    <div className={styles.notesHeading}><h3 id={`${panelId}-title`}>My notes</h3><button type="button" className={styles.notesToggle} aria-label="Hide notes" onClick={close}><X size={16} aria-hidden="true" /></button></div>
    <p>Private notes for this chapter.</p>
    {loading && <p role="status">Loading your notes…</p>}
    {error && <div role="alert" className={styles.noteError}><p>{error}</p><Button size="sm" variant="outline" disabled={busy || loading} onClick={reload}>{saved ? 'Reload saved notes' : 'Retry loading notes'}</Button></div>}
    <Button size="sm" variant="outline" disabled={!selection || !saved || loading || busy} onMouseDown={event => event.preventDefault()} onClick={() => {
      const text = [draft.notes, selection].filter(Boolean).join('\n\n');
      if (text.length > 20000) { setError('The selected text would exceed the notes limit. Select a shorter passage.'); return; }
      change({ ...draft, notes: text }); setSelection('');
    }}>Add selected text to notes</Button>
    <label htmlFor={`notes-${chapterId}`}>My notes <span>{draft.notes.length.toLocaleString()} / 20,000 characters</span></label>
    <textarea ref={editor} id={`notes-${chapterId}`} rows={7} maxLength={20000} disabled={loading || !saved || busy} placeholder="Write a summary in your own words or add a selected passage…" value={draft.notes} onChange={event => change({ ...draft, notes: event.target.value })} />
    <div className={styles.noteActions}><Button size="sm" variant="outline" disabled={loading || busy || !dirty} onClick={save}>{busy ? 'Saving…' : 'Save notes'}</Button><span role="status">{loading ? 'Loading saved status...' : !saved ? 'Saved status unavailable.' : message || (dirty ? `Unsaved changes${cacheAvailable ? ' · Draft kept in this tab' : ' · Save before leaving'}` : saved?.updated_at ? `Saved ${new Date(saved.updated_at).toLocaleString()}` : 'No saved notes yet.')}</span></div>
    {!cacheAvailable && <p className={styles.noteError}>This browser cannot keep a local draft. Save before changing chapters or leaving this page.</p>}
  </section></div>;
}
