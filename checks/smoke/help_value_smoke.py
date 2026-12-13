"""Check that help-like option values are not mistaken for help flags.
Usage: python3 checks/smoke/help_value_smoke.py <speech> <asr.gguf> <audio.wav>
"""
import json
import os
import subprocess
import sys

speech, model, audio = sys.argv[1:]
env = dict(os.environ, SPEECH_NO_UPDATE_CHECK="1")


def run(*args):
    return subprocess.run([speech, *args], capture_output=True, text=True, env=env, timeout=30)


for value in ("--help", "-h"):
    base = ("asr", model, "--device", "cpu", "--language", "en", "--format", "json")
    attached = run(*base, "--prompt=" + value, audio)
    separate = run(*base, "--prompt", value, audio)
    assert attached.returncode == separate.returncode == 0
    assert separate.stdout == attached.stdout, (value, separate.stdout[:100], attached.stdout)
    assert json.loads(separate.stdout)["stop"] == "complete"
    print(value, "prompt forms agree")
    assert run("asr", value).stdout.startswith("usage: speech asr ")
    assert run("asr", model, "--prompt", value, "--help").stdout.startswith("usage: speech asr ")
    # A path option takes its next argument even if it looks like help.
    attached = run("info", "missing.gguf", "--json")
    assert attached.returncode == 1
    r = run("asr", model, "--device", value, audio)
    assert r.returncode != 0 and not r.stdout.startswith("usage:"), r.stdout
    assert run("info", "--", value).returncode != 0
print("ok: help flags and literal values are distinct")
