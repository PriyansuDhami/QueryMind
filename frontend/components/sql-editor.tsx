'use client';
import dynamic from 'next/dynamic';
const SqlEditor = dynamic(() => import('./editor'), { ssr: false, loading: () => <div className="editor-loading">Loading editor…</div> });
export default SqlEditor;
