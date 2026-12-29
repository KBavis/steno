import test from 'node:test';
import assert from 'node:assert/strict';
import { planLanes } from '../src/lanes.js';

test('a full lane starts a new one', () => {
  const lorry = (id) => ({ id, vehicle: { plate: id, length_cm: 1200 } });
  assert.deepEqual(planLanes([lorry('b1'), lorry('b2')]).map((l) => l.bookings), [['b1'], ['b2']]);
});

test('foot passengers take no space', () => {
  assert.deepEqual(planLanes([{ id: 'b1', vehicle: null }]), []);
});
