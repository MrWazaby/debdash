"""Headless smoke test: launch the app under Xvfb and assert the window maps fullscreen.

Requires xvfb-run, dbus-run-session and glib-compile-schemas; skipped otherwise.
The app prints 'SMOKE_OK ...' and quits when DEBDASH_SMOKE=1 is set.
"""

import os
import shutil
import subprocess
import sys

import pytest

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _python_with_gi() -> str:
    """PyGObject comes from the system python3-gi package, so prefer the
    system interpreter when it can import gi; fall back to sys.executable."""
    for candidate in ("/usr/bin/python3", sys.executable):
        if candidate and subprocess.run(
            [candidate, "-c", "import gi"], capture_output=True
        ).returncode == 0:
            return candidate
    return sys.executable


def _compile_schemas(tmp_path):
    tool = shutil.which("glib-compile-schemas")
    if tool is None:
        pytest.skip("glib-compile-schemas not available")
    schema_dir = tmp_path / "schemas"
    schema_dir.mkdir()
    for f in os.listdir(os.path.join(REPO_ROOT, "data")):
        if f.endswith(".gschema.xml"):
            shutil.copy(os.path.join(REPO_ROOT, "data", f), schema_dir)
    subprocess.run([tool, str(schema_dir)], check=True)
    return schema_dir


def test_app_maps_fullscreen_under_xvfb(tmp_path):
    if shutil.which("xvfb-run") is None:
        pytest.skip("xvfb-run not available")
    env = dict(os.environ)
    env["DEBDASH_SMOKE"] = "1"
    env["GSETTINGS_SCHEMA_DIR"] = str(_compile_schemas(tmp_path))
    env["PYTHONPATH"] = REPO_ROOT + os.pathsep + env.get("PYTHONPATH", "")
    cmd = ["xvfb-run", "-a"]
    if shutil.which("dbus-run-session"):
        cmd += ["dbus-run-session", "--"]
    cmd += [_python_with_gi(), "-m", "debdash"]
    try:
        proc = subprocess.run(cmd, env=env, capture_output=True, text=True, timeout=60)
    except subprocess.TimeoutExpired as exc:
        tail = exc.stderr or ""
        if isinstance(tail, bytes):
            tail = tail.decode(errors="replace")
        pytest.fail(f"app did not print SMOKE_OK within 60s; stderr tail:\n{tail[-4000:]}")
    assert "SMOKE_OK" in proc.stdout, f"stdout={proc.stdout}\nstderr={proc.stderr}"
    assert "fullscreen=True" in proc.stdout, proc.stdout
