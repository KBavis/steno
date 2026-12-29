import test from 'node:test';
import assert from 'node:assert/strict';
import { signUp, SIGN_UP_FAILED } from '../src/accounts.js';
import { updateTool, totalDeposits } from '../src/tools.js';
import { loanHistory } from '../src/loans.js';
import { importCatalogue } from '../src/catalogue.js';

const session = { memberId: 'm1' };
const tools = () => [
  { id: 't1', ownerId: 'm1', name: 'Drill', deposit: 20 },
  { id: 't2', ownerId: 'm1', name: 'Ladder', deposit: 30 },
  { id: 't3', ownerId: 'm2', name: 'Saw', deposit: 15 },
];

test('signing up adds a member', () => {
  const db = { members: [] };
  assert.equal(signUp(db, { email: 'a@example.com', phone: '555-0100' }).id, 'm1');
});

test('a taken email gets the vague message', () => {
  const db = { members: [{ id: 'm1', email: 'a@example.com' }] };
  assert.throws(() => signUp(db, { email: 'a@example.com' }), { message: SIGN_UP_FAILED });
});

test('a tool can be renamed', () => {
  assert.equal(updateTool({ tools: tools() }, session, 't1', { name: 'Hammer drill' }).name, 'Hammer drill');
});

test("another member's tool can't be changed", () => {
  assert.throws(() => updateTool({ tools: tools() }, session, 't3', { name: 'Mine' }), /not found/);
});

test('deposits add up for one member only', () => {
  assert.equal(totalDeposits({ tools: tools() }, session), 50);
});

test('a member sees their own loans', () => {
  const db = { loans: [{ borrowerId: 'm1', toolId: 't3' }, { borrowerId: 'm2', toolId: 't1' }] };
  assert.equal(loanHistory(db, session, 'm1').length, 1);
});

test('the import saves every page', async () => {
  const saved = [];
  const db = { cursor: 0, saveTools: async (t) => saved.push(...t), saveCursor: async () => {} };
  const pages = { 0: { tools: ['a'], cursor: 1 }, 1: { tools: ['b'], cursor: 2 }, 2: { tools: [], cursor: 2 } };
  await importCatalogue(db, { fetchAfter: async (c) => pages[c] });
  assert.deepEqual(saved, ['a', 'b']);
});
