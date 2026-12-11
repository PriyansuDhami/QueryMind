// Practice uses synthetic data. Drafts stay in this browser tab, scoped to the signed-in user.
const key = (userId: string, questionId: number) => `qm-practice:${userId}:${questionId}`;

export function readPracticeDraft(userId: string, questionId: number): string | undefined {
  try { return sessionStorage.getItem(key(userId, questionId)) ?? undefined; }
  catch { return undefined; }
}

export function savePracticeDraft(userId: string, questionId: number, sql: string): boolean {
  try {
    if (sql.length > 20000) return false;
    sessionStorage.setItem(key(userId, questionId), sql);
    return true;
  } catch { return false; }
}
