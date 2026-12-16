export class APIError extends Error { constructor(message: string, public detail: any, public status: number) { super(message); } }
export async function api<T = any>(path: string, options: RequestInit = {}): Promise<T> {
  const controller = new AbortController();
  // Bound initial reads without automatically repeating mutations or approvals.
  const timeout = !options.signal && (!options.method || options.method === 'GET') ? setTimeout(() => controller.abort(), 75000) : undefined;
  let response: Response;
  try {
    response = await fetch(`/api${path}`, { ...options, signal: options.signal || controller.signal, credentials: 'same-origin', headers: { 'Content-Type': 'application/json', 'X-QueryMind-Request': '1', ...options.headers } });
  } catch (error) {
    if (controller.signal.aborted) throw new APIError('Connection timed out. Please try again.', null, 0);
    throw error;
  } finally { if (timeout) clearTimeout(timeout); }
  const data = await response.json().catch(() => undefined);
  if (data === undefined) throw new APIError('The server returned an unexpected response. Please try again.', null, response.status);
  if (!response.ok) {
    const detail = typeof data?.detail === 'string' ? data.detail : Array.isArray(data?.detail) ? data.detail.map((x: { msg: string }) => x.msg).join('; ') : data?.detail?.message ? data.detail.message + (data.detail.database_error ? '\n' + data.detail.database_error : '') : 'Request failed. Please try again.';
    throw new APIError(detail, data?.detail, response.status);
  }
  return data as T;
}
export const post = <T = any>(path: string, data?: unknown) => api<T>(path, { method: 'POST', body: data === undefined ? undefined : JSON.stringify(data) });
export type Column = { name: string; type: string; nullable: boolean; primary_key: boolean; default?: string | null };
export type Table = { name: string; schema?: string | null; qualified_name?: string; kind?: string; indexes?: { name: string; columns: string[]; unique: boolean }[]; columns: Column[]; foreign_keys: { columns: string[]; referred_table: string; referred_columns: string[]; referred_schema?: string | null }[] };
export type Schema = { name: string; dialect: string; tables: Table[]; fingerprint: string; database_id: string };
export type Query = { id: string; database_id: string; question: string; sql: string; status: string; verified: boolean; created_at: string; feedback?: string; operation?: string; error?: string; conversation_id?: string };
export type Results = { columns: string[]; rows: unknown[][]; duration_ms?: number; row_count?: number; query_id?: string; operation?: string; affected_rows?: number; schema_changed?: boolean; warning?: string; sample_matches?: boolean; sample_message?: string };

export type User = { id: string; name: string; email: string };

export type DashboardData = {
  queries: number;
  solved: number;
  question_count: number;
  recent: Query[];
  connection: { connected: boolean; name: string; tables: number; dialect: string };
};
