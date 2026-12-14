"""Check enhancement output preflight without loading a model.

Usage: python3 checks/smoke/enhance_destinations_smoke.py <speech>
"""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import wave


def main():
    speech = str(Path(sys.argv[1]).resolve())
    results = []
    with tempfile.TemporaryDirectory() as folder:
        root = Path(folder)
        inputs = root / "inputs"
        inputs.mkdir()
        for i, name in enumerate(("a.wav", "b.wav")):
            with wave.open(str(inputs / name), "wb") as w:
                w.setparams((1, 2, 16000, 0, "NONE", "not compressed"))
                w.writeframes(bytes([i, 0]) * 160)
        a, b = inputs / "a.wav", inputs / "b.wav"
        original = {p: p.read_bytes() for p in (a, b)}
        out = root / "out"
        out.mkdir()
        x, y = out / "a.wav", out / "b.wav"
        model = root / "missing.gguf"

        def check(name, destination, sources, expected):
            before = {p: p.read_bytes() for p in (x, y) if p.exists()}
            cmd = [speech, "enhance", str(model), "-o", str(destination), *map(str, sources)]
            run = subprocess.run(cmd, capture_output=True, text=True,
                                 env={**os.environ, "SPEECH_NO_UPDATE_CHECK": "1"})
            preserved = all(p.read_bytes() == v for p, v in {**original, **before}.items())
            results.append({"case": name, "command": cmd, "expected_exit": expected,
                            "exit": run.returncode, "stderr": run.stderr,
                            "stdout": run.stdout, "preserved": preserved,
                            "pass": run.returncode == expected and preserved and not run.stdout})

        x.write_bytes(b"existing first output")
        os.link(x, y)
        check("hard-linked destinations", out, (a, b), 2)
        y.unlink()
        try:
            y.symlink_to(x)
        except OSError:
            results.append({"case": "symlinked destinations", "skip": "symlinks unavailable"})
        else:
            check("symlinked destinations", out, (a, b), 2)
            y.unlink()
        y.write_bytes(b"existing second output")
        check("distinct destinations", out, (a, b), 1)
        check("output aliases an input", a, (a,), 2)
        check("same input name", out, (a, a), 2)
        x.unlink()
        y.unlink()
        check("new distinct destinations", out, (a, b), 1)

    print(json.dumps(results, indent=2))
    return 0 if all(r.get("pass", True) for r in results) else 1


if __name__ == "__main__":
    sys.exit(main())
