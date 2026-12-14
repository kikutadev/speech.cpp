"""Check RTTM recording IDs before any model is loaded: python3 checks/smoke/rttm_ids_smoke.py build/bin/speech."""
import pathlib
import subprocess
import sys
import tempfile
import wave

binary = pathlib.Path(sys.argv[1]).resolve()
with tempfile.TemporaryDirectory() as tmp:
    root = pathlib.Path(tmp)
    paths = [root / name for name in ('a/voice.wav', 'b/voice.wav', 'b/other.wav', 'b/voice.WAV', 'b/a recording.wav')]
    for path in paths:
        path.parent.mkdir(exist_ok=True)
        with wave.open(str(path), 'wb') as wav:
            wav.setparams((1, 2, 16000, 0, 'NONE', 'not compressed'))
            wav.writeframes(b'\0\0' * 160)
    model = str(root / 'missing.gguf')
    def run(fmt, files):
        return subprocess.run([str(binary), 'diarize', model, '--format', fmt, *map(str, files)], capture_output=True, text=True)
    for fmt, files, reject in [('rttm', paths[:2], True), ('rttm', [paths[0], paths[3]], True), ('rttm', [paths[0], paths[0]], True), ('rttm', [paths[0], paths[2]], False), ('text', paths[:2], False), ('json', paths[:2], False), ('rttm', [paths[4]], True)]:
        result = run(fmt, files)
        print(fmt, [p.name for p in files], result.returncode, result.stderr.strip()[:250])
        assert not result.stdout
        assert result.returncode == (2 if reject else 1), result.stderr
        if reject and files != [paths[4]]:
            assert 'voice' in result.stderr and 'duplicate' in result.stderr.lower(), result.stderr
