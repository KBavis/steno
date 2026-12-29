export const LOAN_DAYS = 14;
export const MAX_LOANS = 3;

// GET /members/:memberId/loans. The memberId comes from the address.
export function loanHistory(db, session, memberId) {
  if (memberId !== session.memberId) throw new Error('Not found');
  return db.loans.filter((l) => l.borrowerId === memberId);
}
