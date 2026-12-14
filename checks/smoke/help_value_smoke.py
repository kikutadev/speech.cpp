"""Check that help-like option values are not mistaken for help flags.
Usage: python3 checks/smoke/help_value_smoke.py <speech> [<asr.gguf> <audio.wav>]
Without a model, check argument parsing and help dispatch alone.
"""
import json
from pathlib import Path
import tempfile
import os
import subprocess
import sys

if len(sys.argv) not in (2, 4):
    raise SystemExit("usage: help_value_smoke.py <speech> [<asr.gguf> <audio.wav>]")
speech = str(Path(sys.argv[1]).resolve())
model, audio = sys.argv[2:] if len(sys.argv) == 4 else (None, None)
env = dict(os.environ, SPEECH_NO_UPDATE_CHECK="1", NO_COLOR="1")


def run(*args):
    return subprocess.run([speech, *args], capture_output=True, text=True, env=env, timeout=30)


def expect(args, status, diagnostic=None, help_command=None):
    result = run(*args)
    assert result.returncode == status, (args, result.returncode, result.stderr)
    if help_command is not None:
        assert result.stdout.startswith("usage: speech " + help_command + " "), (args, result.stdout)
        assert not result.stderr, (args, result.stderr)
    else:
        assert not result.stdout.startswith("usage:"), (args, result.stdout)
        if diagnostic is not None:
            assert diagnostic in result.stderr, (args, result.stderr)
    print("PASS", repr(args))
    return result


# Use a guaranteed absent local path, never a catalog name or a downloaded model.
with tempfile.TemporaryDirectory() as tmp:
    missing = str(Path(tmp) / "absent.gguf")
    for value in ("--help", "-h"):
        expect(("asr", value), 0, help_command="asr")
        expect(("asr", missing, "--prompt", value, "--help"), 0, help_command="asr")
        expect(("enhance", missing, "-o", value, "input.wav"), 1, "cannot open")
        expect(("enhance", "-o", value, "--help"), 0, help_command="enhance")
        expect(("serve", "--asr.prompt", value, "--invalid-round6"), 2, "has no flag --invalid-round6")
        expect(("serve", "--asr.prompt=" + value, "--invalid-round6"), 2, "has no flag --invalid-round6")
        expect(("asr", "--prompt", value, "--invalid-round6"), 2, "has no flag --invalid-round6")
        expect(("asr", "--prompt=" + value, "--invalid-round6"), 2, "has no flag --invalid-round6")
        expect(("asr", "--timestamps", value), 0, help_command="asr")
        expect(("asr", "--timestamps=false", value), 0, help_command="asr")
        expect(("asr", "--prompt", "--", value), 0, help_command="asr")
        expect(("asr", "--", value), 2, "the model is missing")
        expect(("info", "--", value), 2, "neither a model file")
        expect(("asr", "--invalid-round6", value), 0, help_command="asr")
        expect(("asr", "--threads", value), 2, "the model is missing")
    expect(("asr", "--invalid-round6"), 2, "has no flag --invalid-round6")
    expect(("asr", "--prompt"), 2, "needs a value")
    expect(("asr", "--timestamps=maybe"), 2)
    expect(("asr", "--prompt=--help", "--prompt=other"), 2, "given twice")
    expect(("info", missing, "--json"), 1, "cannot open")
    expect(("invalid-round6", "--help"), 2, "no subcommand")
    expect(("enhance", missing, "-o", "--help", "--", "input.wav"), 1, "cannot open")

if model is not None:
    for value in ("--help", "-h"):
        base = ("asr", model, "--device", "cpu", "--language", "en", "--format", "json")
        attached = run(*base, "--prompt=" + value, audio)
        separate = run(*base, "--prompt", value, audio)
        reordered = run(*base, audio, "--prompt", value)
        assert attached.returncode == separate.returncode == reordered.returncode == 0
        assert separate.stdout == attached.stdout == reordered.stdout, (value, separate.stdout[:100], attached.stdout)
        assert json.loads(separate.stdout)["stop"] == "complete"
        print("PASS", value, "prompt forms and argument order agree")
        expect(("asr", model, "--device", value, audio), 1)

print("ok: help flags and literal values are distinct")
