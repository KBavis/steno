export function updateTool(db, session, toolId, changes) {
  const tool = db.tools.find((t) => t.id === toolId);
  if (!tool || tool.ownerId !== session.memberId) throw new Error('Tool not found');
  if ('name' in changes) tool.name = changes.name;
  if ('deposit' in changes) tool.deposit = changes.deposit;
  return { ...tool };
}

export function listTools(db, session) {
  return db.tools.filter((t) => t.ownerId === session.memberId);
}

// Shown at the top of "My tools" and on the yearly insurance form.
export function totalDeposits(db, session) {
  return listTools(db, session).reduce((sum, t) => sum + t.deposit, 0);
}
