"""Check that a failed stdout write is not reported as successful (POSIX).
Usage: python3 checks/smoke/stdout_write_smoke.py SPEECH [VAD_MODEL AUDIO]
"""
import os
from pathlib import Path
import signal
import subprocess
import sys
import tempfile

if os.name != "posix":
    raise SystemExit("stdout write failure smoke requires POSIX file size limits")
import resource

if len(sys.argv) not in (2, 4):
    raise SystemExit(__doc__)
speech = str(Path(sys.argv[1]).resolve())
env = dict(os.environ, SPEECH_NO_UPDATE_CHECK="1", NO_COLOR="1")
commands = [("--help",), ("asr", "--help"), ("--version",)]
if len(sys.argv) == 4:
    model, audio = (str(Path(p).resolve()) for p in sys.argv[2:])
    commands.append(("vad", model, "--device", "cpu", "--format", "json", audio))

def constrain_stdout():
    signal.signal(signal.SIGXFSZ, signal.SIG_IGN)
    resource.setrlimit(resource.RLIMIT_FSIZE, (8, 8))

with tempfile.TemporaryDirectory() as tmp:
    out = Path(tmp) / "stdout.txt"
    for args in commands:
        normal = subprocess.run([speech, *args], capture_output=True, env=env, timeout=60)
        assert normal.returncode == 0 and len(normal.stdout) > 8, (args, normal.stderr)
        with out.open("wb") as f:
            failed = subprocess.run([speech, *args], stdout=f, stderr=subprocess.PIPE,
                                    preexec_fn=constrain_stdout, env=env, timeout=60)
        assert out.stat().st_size == 8, (args, out.stat().st_size)
        assert failed.returncode == 1, (args, failed.returncode, failed.stderr)
        assert b"cannot write stdout" in failed.stderr, (args, failed.stderr)
        print("PASS", args[0], len(normal.stdout), "bytes; limited output rejected")
