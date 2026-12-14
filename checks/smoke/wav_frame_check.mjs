// Checks native and browser WAVE readers with synthetic 16-bit stereo PCM.
// Usage: node checks/smoke/wav_frame_check.mjs <wav-frame-check executable>

import assert from 'node:assert/strict';
import { spawnSync } from 'node:child_process';
import { mkdtempSync, rmSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { readWav } from '../../wasm/wav.mjs';

function stereoWav(extraBytes) {
  const dataSize = 4 + extraBytes;
  const file = Buffer.alloc(44 + dataSize + (dataSize & 1));
  file.write('RIFF', 0);
  file.writeUInt32LE(file.length - 8, 4);
  file.write('WAVEfmt ', 8);
  file.writeUInt32LE(16, 16);
  file.writeUInt16LE(1, 20);
  file.writeUInt16LE(2, 22);
  file.writeUInt32LE(16000, 24);
  file.writeUInt32LE(64000, 28);
  file.writeUInt16LE(4, 32);
  file.writeUInt16LE(16, 34);
  file.write('data', 36);
  file.writeUInt32LE(dataSize, 40);
  file.writeInt16LE(16384, 44);
  return file;
}

assert.equal(process.argv.length, 3, 'give the path to wav-frame-check');
const folder = mkdtempSync(join(tmpdir(), 'speech-wav-frame-'));
try {
  const cases = ['valid.wav', 'partial-sample.wav', 'partial-frame.wav'];
  const paths = cases.map(name => join(folder, name));
  const files = cases.map((_, extraBytes) => stereoWav(extraBytes));
  files.forEach((file, i) => writeFileSync(paths[i], file));
  const native = spawnSync(process.argv[2], paths, { stdio: 'inherit' });
  if (native.error) throw native.error;

  const read = (i) => readWav(Uint8Array.from(files[i]).buffer, cases[i]);
  const { sampleRate, samples } = read(0);
  assert.equal(sampleRate, 16000);
  assert.deepEqual([...samples], [0.25]);
  let status = native.status === 0 ? 0 : 1;
  for (let i = 1; i < cases.length; ++i) {
    try {
      assert.throws(() => read(i), /incomplete audio frame/);
    } catch (error) {
      console.error(`browser: ${cases[i]}: ${error.message}`);
      status = 1;
    }
  }
  if (!status) console.log('browser: decoded complete frame and rejected both partial frames');
  process.exitCode = status;
} finally {
  rmSync(folder, { recursive: true });
}
