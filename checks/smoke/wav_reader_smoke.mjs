// Checks that captured streaming WAVE and ordinary WAVE decode identically, and truncated fixed-size data fails.
// Usage: node checks/smoke/wav_reader_smoke.mjs
import assert from 'node:assert/strict';
import { readWav } from '../../wasm/wav.mjs';
const bytes = Uint8Array.from(Buffer.from('52494646ffffffff57415645666d74201000000001000100803e0000007d00000200100064617461ffffffff004000c0', 'hex'));
const check = input => {
  const { sampleRate, samples } = readWav(input.buffer);
  assert.equal(sampleRate, 16000);
  assert.deepEqual([...samples], [0.5, -0.5]);
};
check(bytes);
const regular = bytes.slice();
const view = new DataView(regular.buffer);
view.setUint32(4, 40, true);
view.setUint32(40, 4, true);
check(regular);
assert.throws(() => readWav(regular.slice(0, -1).buffer), /ends inside a chunk/);
console.log('WAVE reader checks passed');
