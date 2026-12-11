import type { Metadata } from 'next';
import './globals.css';
export const metadata: Metadata = { title: 'QueryMind · Database workspace', description: 'A database workspace for writing SQL, exploring schemas and practicing queries.' };
export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) { return <html lang="en"><body>{children}</body></html>; }
