// Unit tests for pitch -> staff position mapping. Run: node core.test.js
const fs = require('fs'), vm = require('vm'), assert = require('assert');
const html = fs.readFileSync(__dirname + '/../index.html', 'utf8');
const src = html.match(/<script id="core">([\s\S]*?)<\/script>/)[1];
const ctx = {}; vm.createContext(ctx); vm.runInContext(src, ctx);
const C = ctx.SRCore;
let n = 0; const t = (name, fn) => { fn(); n++; console.log('ok -', name); };
const pos = (m, clef) => C.staffPosition(m, clef);

t('treble lines E4 G4 B4 D5 F5', () => [64, 67, 71, 74, 77].forEach((m, i) => assert.strictEqual(pos(m, 'treble'), i * 2)));
t('treble spaces F4 A4 C5 E5', () => [65, 69, 72, 76].forEach((m, i) => assert.strictEqual(pos(m, 'treble'), i * 2 + 1)));
t('treble C4 = first ledger below (-2), D4 = -1', () => { assert.strictEqual(pos(60, 'treble'), -2); assert.strictEqual(pos(62, 'treble'), -1); });
t('bass lines G2 B2 D3 F3 A3', () => [43, 47, 50, 53, 57].forEach((m, i) => assert.strictEqual(pos(m, 'bass'), i * 2)));
t('bass C3 = 2nd space (3), B3 = 9, C4 = first ledger above (10)', () => { assert.strictEqual(pos(48, 'bass'), 3); assert.strictEqual(pos(59, 'bass'), 9); assert.strictEqual(pos(60, 'bass'), 10); });
t('ledger lines', () => {
  assert.deepStrictEqual(Array.from(C.ledgerPositions(-2)), [-2]);
  assert.deepStrictEqual(Array.from(C.ledgerPositions(-1)), []);
  assert.deepStrictEqual(Array.from(C.ledgerPositions(10)), [10]);
  assert.deepStrictEqual(Array.from(C.ledgerPositions(9)), []);
  assert.deepStrictEqual(Array.from(C.ledgerPositions(4)), []);
  assert.deepStrictEqual(Array.from(C.ledgerPositions(-4)), [-2, -4]);
});
t('position letters', () => {
  assert.strictEqual(C.positionLetter(0, 'treble'), 'E');
  assert.strictEqual(C.positionLetter(8, 'treble'), 'F');
  assert.strictEqual(C.positionLetter(0, 'bass'), 'G');
  assert.strictEqual(C.positionLetter(8, 'bass'), 'A');
  assert.strictEqual(C.positionLetter(10, 'bass'), 'C');
});
t('note names / midi', () => {
  assert.strictEqual(C.makeNote(60).name, 'C4');
  assert.strictEqual(C.makeNote(61).natural, false);
  assert.strictEqual(C.makeNote(71).letter, 'B');
});
t('pools are one octave + top C, naturals only', () => {
  assert.deepStrictEqual(Array.from(C.naturalPool('right')), [60, 62, 64, 65, 67, 69, 71, 72]);
  assert.deepStrictEqual(Array.from(C.naturalPool('left')), [48, 50, 52, 53, 55, 57, 59, 60]);
});
t('no identical note twice in a row', () => {
  let prev = null;
  for (let k = 0; k < 2000; k++) {
    const seq = C.randomSequence(k % 2 ? 'left' : 'right', 1 + (k % 4), prev);
    seq.forEach(nt => { assert.notStrictEqual(nt.midi, prev); prev = nt.midi; });
  }
});
t('key map', () => {
  const exp = { KeyA: 0, KeyW: 1, KeyS: 2, KeyE: 3, KeyD: 4, KeyF: 5, KeyT: 6, KeyG: 7, KeyY: 8, KeyH: 9, KeyU: 10, KeyJ: 11, KeyK: 12 };
  assert.deepStrictEqual(JSON.parse(JSON.stringify(C.KEY_OFFSETS)), exp);
});
console.log(`\n${n} tests passed`);
