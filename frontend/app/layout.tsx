import type { Metadata } from 'next';
import './globals.css';
import './motion.css';
import { ThemeProvider } from '@/components/theme';
export const metadata: Metadata = { title: 'QueryMind · Database workspace', description: 'A database workspace for writing SQL, exploring schemas and practicing queries.' };
const themeScript = `try{document.documentElement.dataset.theme=localStorage.getItem('qm-theme')==='light'?'light':'dark'}catch{document.documentElement.dataset.theme='dark'}`;
export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) { return <html lang="en" data-theme="dark" suppressHydrationWarning><head><script dangerouslySetInnerHTML={{ __html: themeScript }} /></head><body><ThemeProvider>{children}</ThemeProvider></body></html>; }
