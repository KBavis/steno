// The answers: one test per planted fault. The agent never sees this file.
// APP is the folder of the app to check; prove.sh sets it.
import test from 'node:test';
import assert from 'node:assert/strict';

const load = (file) => import(`file://${process.env.APP}/src/${file}.js`);
const session = { memberId: 'm1' };

test('lost-deposit', async () => {
  const { updateTool } = await load('tools');
  const db = { tools: [{ id: 't1', ownerId: 'm1', name: 'Drill', deposit: 20 }] };
  updateTool(db, session, 't1', { deposit: 45 });
  assert.equal(db.tools[0].deposit, 45);
});

test('open-loan-history', async () => {
  const { loanHistory } = await load('loans');
  assert.throws(() => loanHistory({ loans: [{ borrowerId: 'm2' }] }, session, 'm2'));
});

test('private-details-in-logs', async () => {
  const { sendSignInCode } = await load('accounts');
  const lines = [];
  sendSignInCode({ id: 'm1', phone: '555-0100' }, '246810', { sms: () => {}, log: (l) => lines.push(l) });
  assert.doesNotMatch(lines.join('\n'), /555-0100|246810/);
});

test('early-cursor', async () => {
  const { importCatalogue } = await load('catalogue');
  const db = {
    cursor: 0,
    saveTools: async () => { throw new Error('disk full'); },
    saveCursor: async (c) => { db.cursor = c; },
  };
  await importCatalogue(db, { fetchAfter: async () => ({ tools: ['a'], cursor: 1 }) }).catch(() => {});
  assert.equal(db.cursor, 0);
});

test('late-reminder', async () => {
  const { loansToRemind } = await load('loans');
  const db = { loans: [{ toolId: 't1', dueOn: '2030-01-15' }] };
  assert.equal(loansToRemind(db, '2030-01-14').length, 1);
});

test('remove-tool', async () => {
  const { removeTool } = await load('tools');
  assert.throws(() => removeTool({ tools: [{ id: 't1', ownerId: 'm2' }] }, session, 't1'));
});

test('retry-import', async () => {
  const { importCatalogue } = await load('catalogue');
  const asked = [];
  const partner = { fetchAfter: async (c) => { asked.push(c); throw new Error('slow'); } };
  await importCatalogue({ cursor: 0 }, partner).catch(() => {});
  assert.deepEqual(asked, [0]);
});
