import QueryMind from '@/components/querymind';
import { notFound } from 'next/navigation';
export default async function Page({ params }: { params: Promise<{ module: string }> }) { const { module } = await params; if (!['assistant', 'map', 'designer', 'practice', 'history', 'settings'].includes(module)) notFound(); return <QueryMind module={module} />; }
