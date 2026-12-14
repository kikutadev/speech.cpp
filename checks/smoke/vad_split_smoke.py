"""Check VAD split output collisions with a speech recording.
Usage: python3 checks/smoke/vad_split_smoke.py SPEECH MODEL AUDIO [options...]
"""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import wave

speech, model, audio, *options = sys.argv[1:]
speech, model, audio = map(os.path.abspath, (speech, model, audio))
with tempfile.TemporaryDirectory(dir=".") as tmp:
    root = Path(tmp)
    one, two, out = (root / n for n in ("one", "two", "out"))
    for folder in (one, two, out):
        folder.mkdir()
    a = one / "Voice.wav"
    shutil.copyfile(audio, a)
    with wave.open(audio, "rb") as w:
        params = w.getparams()
        pcm = w.readframes(w.getnframes())
    b = two / "voice.wav"
    with wave.open(str(b), "wb") as w:
        w.setparams(params)
        w.writeframes(pcm + bytes(params.framerate * params.sampwidth * params.nchannels))
    def run(*files, code=0):
        p = subprocess.run([speech, "vad", model, "--format", "json", "--split", str(out),
                            *options, *map(str, files)], capture_output=True, text=True,
                           env=dict(os.environ, SPEECH_NO_UPDATE_CHECK="1"), timeout=60)
        print(json.dumps({"inputs": list(map(str, files)), "exit": p.returncode,
                          "stdout": p.stdout, "stderr": p.stderr,
                          "outputs": sorted(x.name for x in out.iterdir())}), flush=True)
        assert p.returncode == code, (p.returncode, p.stderr)
        return [json.loads(line) for line in p.stdout.splitlines()]
    def clear():
        for p in out.iterdir():
            p.unlink()
    first = run(a)
    assert first[0]["regions"]
    original = {p.name: p.read_bytes() for p in out.iterdir()}
    clear()
    probe = out / "CaseProbe"
    probe.touch()
    insensitive = (out / "caseprobe").exists()
    probe.unlink()
    run(a, b, code=2 if insensitive else 0)
    for name, data in original.items():
        assert (out / name).read_bytes() == data
    clear()
    distinct = two / "Other.wav"
    shutil.copyfile(b, distinct)
    rows = run(a, distinct)
    assert len(list(out.iterdir())) == sum(len(r["regions"]) for r in rows)
    clear()
    twin = two / a.name
    if twin.exists():
        twin.unlink()
    shutil.copyfile(audio, twin)
    run(a, twin, code=2)
    assert not list(out.iterdir())
    protected = out / next(iter(original))
    shutil.copyfile(audio, protected)
    kept = protected.read_bytes()
    run(a, protected, code=2)
    assert protected.read_bytes() == kept
    # A pre-existing output that is not an input may still be replaced by an ordinary rerun.
    clear()
    for name in original:
        (out / name).write_bytes(b"old output")
    run(a)
    assert {p.name: p.read_bytes() for p in out.iterdir()} == original
    # The output path must protect an input regardless of the input's position.
    clear()
    protected = out / next(iter(original))
    shutil.copyfile(audio, protected)
    kept = protected.read_bytes()
    run(protected, a, code=2)
    assert protected.read_bytes() == kept
    clear()
    # Compare every output of a multi-region, multi-input run with standalone runs.
    multi = one / "Meeting.wav"
    with wave.open(str(multi), "wb") as w:
        w.setparams(params)
        w.writeframes(pcm + bytes(2 * params.framerate * params.sampwidth * params.nchannels) + pcm)
    multi_alias = two / "meeting.wav"
    shutil.copyfile(multi, multi_alias)
    rows = run(multi)
    assert len(rows[0]["regions"]) >= 2
    multi_original = {p.name: p.read_bytes() for p in out.iterdir()}
    clear()
    run(multi, multi_alias, code=2 if insensitive else 0)
    for name, data in multi_original.items():
        assert (out / name).read_bytes() == data
    assert len(list(out.iterdir())) == len(multi_original) * (1 if insensitive else 2)
    clear()
    other = two / "Separate.wav"
    shutil.copyfile(multi, other)
    run(other)
    other_original = {p.name: p.read_bytes() for p in out.iterdir()}
    clear()
    rows = run(multi, other)
    assert [r["file"] for r in rows] == [str(multi.resolve()), str(other.resolve())] or [r["file"] for r in rows] == [str(multi), str(other)]
    assert {p.name: p.read_bytes() for p in out.iterdir()} == {**multi_original, **other_original}
    print("VAD split regression passed")
