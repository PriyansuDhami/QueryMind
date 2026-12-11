'use client';
import { useState } from 'react';
import Editor, { loader } from '@monaco-editor/react';
loader.config({ paths: { vs: '/monaco/vs' } });
export default function SqlEditor({ value, onChange, readOnly = false, height = 300, dialect = 'MySQL' }: { value: string; onChange?: (value: string) => void; readOnly?: boolean; height?: number; dialect?: string }) {
  const [plain, setPlain] = useState(() => { try { return sessionStorage.getItem('qm-plain-editor') === 'true'; } catch { return false; } });
  return <div className="sql-editor"><div className="editor-label"><span><i /> SQL · {dialect}</span><button onClick={() => { setPlain(!plain); try { sessionStorage.setItem('qm-plain-editor', String(!plain)); } catch {} }}>{plain ? 'Use code editor' : 'Use plain text editor'}</button></div>{plain ? <textarea aria-label="SQL editor" style={{ height }} value={value} onChange={e => onChange?.(e.target.value)} readOnly={readOnly} spellCheck={false} /> : <Editor height={height} language="sql" theme="vs-dark" value={value} onChange={v => onChange?.(v || '')} loading={<div className="editor-loading">Loading SQL editor…</div>} options={{ readOnly, minimap: { enabled: false }, fontSize: 14, fontFamily: 'Consolas, monospace', padding: { top: 20 }, scrollBeyondLastLine: false, automaticLayout: true, wordWrap: 'on', lineNumbersMinChars: 3, tabSize: 2 }} />}</div>;
}
