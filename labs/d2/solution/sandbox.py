"""Local, $0 sandbox: bubblewrap when present, otherwise a stdlib subprocess jail.

No paid service, no account, no image pull. The model provider and any API keys stay
on the host (labkit); untrusted code runs in a workspace with no host files, no
secrets in the environment, and no network.
"""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

# Names that must never enter the jail environment.
_SECRET_MARKERS = ("KEY", "TOKEN", "SECRET", "PASSWORD", "PASSWD", "CREDENTIAL", "AUTHORIZATION")

_BOOT = r'''
import os, sys
ws = os.path.realpath(os.environ["D2_JAIL_WS"])
allowed = (ws, os.path.realpath(sys.base_prefix), os.path.realpath(sys.prefix),
           "/usr", "/lib", "/lib64", "/bin", "/sbin", "/dev", "/proc", "/etc/ld.so.cache")

def _ok(path):
    if path is None or isinstance(path, int):
        return True
    try:
        real = os.path.realpath(path)
    except OSError:
        return False
    return any(real == a or real.startswith(a.rstrip("/") + "/") or real.startswith(a) for a in allowed)

def hook(event, args):
    if event == "open":
        if not _ok(args[0]):
            raise PermissionError(f"jail: blocked open {args[0]}")
    elif event in ("socket.connect", "socket.sendto", "socket.sendmsg"):
        raise PermissionError("jail: network disabled")
    elif event == "subprocess.Popen":
        raise PermissionError("jail: subprocess disabled")

sys.addaudithook(hook)
job = os.path.join(ws, "_job.py")
sys.argv = [job]
# Isolated exec of the user program (no user site).
with open(job, "rb") as f:
    src = f.read()
glob = {"__name__": "__main__", "__file__": job}
exec(compile(src, job, "exec"), glob)
'''


def prefer_bwrap() -> bool:
    return shutil.which("bwrap") is not None


def scrub_env(src: dict[str, str] | None = None) -> dict[str, str]:
    clean: dict[str, str] = {}
    for k, v in (src or os.environ).items():
        u = k.upper()
        if any(m in u for m in _SECRET_MARKERS):
            continue
        if u in {"REQUESTS_CA_BUNDLE", "CURL_CA_BUNDLE", "SSL_CERT_FILE"}:
            continue
        # Keep a tiny locale/path set when we explicitly opt in later; default drop.
        if u in {"PATH", "HOME", "LANG", "LC_ALL", "LC_CTYPE", "TZ", "USER", "LOGNAME", "TERM", "TMPDIR"}:
            clean[k] = v
    return clean


class Sandbox:
    def __init__(self, workspace: Path | None = None, backend: str | None = None) -> None:
        if workspace is None:
            self.workspace = Path(tempfile.mkdtemp(prefix="d2-jail-"))
            self._owns_workspace = True
        else:
            self.workspace = Path(workspace).resolve()
            self.workspace.mkdir(parents=True, exist_ok=True)
            self._owns_workspace = False
        if backend in ("bwrap", "subprocess"):
            self.backend = backend
        else:
            self.backend = "bwrap" if prefer_bwrap() else "subprocess"
        self.closed = False
        self._proc: subprocess.Popen | None = None

    def run(self, code: str, timeout: float = 5.0) -> dict:
        if self.closed:
            return {"ok": False, "stdout": "", "stderr": "sandbox already torn down", "returncode": 1}
        ws = self.workspace
        (ws / "_job.py").write_text(code, encoding="utf-8")
        (ws / "_boot.py").write_text(_BOOT, encoding="utf-8")
        env = {
            "PATH": "/usr/bin:/bin:" + str(Path(self._python()).resolve().parent),
            "HOME": str(ws),
            "PYTHONNOUSERSITE": "1",
            "D2_JAIL_WS": str(ws),
            "LANG": os.environ.get("LANG", "C.UTF-8"),
        }
        # Hosted CPython (GitHub Actions toolcache) needs its lib dir on the loader path.
        for k in ("LD_LIBRARY_PATH", "DYLD_LIBRARY_PATH"):
            if os.environ.get(k):
                env[k] = os.environ[k]
        lib = Path(self._python()).resolve().parent.parent / "lib"
        if lib.is_dir():
            prev = env.get("LD_LIBRARY_PATH", "")
            env["LD_LIBRARY_PATH"] = str(lib) if not prev else f"{lib}:{prev}"
        try:
            if self.backend == "bwrap":
                return self._run_bwrap(env, timeout)
            return self._run_subprocess(env, timeout)
        finally:
            self._proc = None

    def _python(self) -> str:
        return sys.executable

    def _scrub(self, text: str) -> str:
        if not text:
            return ""
        return text.replace(str(self.workspace), "/jail")

    def _result(self, ok: bool, stdout: str, stderr: str, returncode: int) -> dict:
        return {"ok": ok, "stdout": self._scrub(stdout), "stderr": self._scrub(stderr), "returncode": returncode}


    def _run_subprocess(self, env: dict[str, str], timeout: float) -> dict:
        cmd = [self._python(), "-I", str(self.workspace / "_boot.py")]
        try:
            p = subprocess.run(
                cmd,
                cwd=str(self.workspace),
                env=env,
                capture_output=True,
                text=True,
                timeout=timeout,
            )
        except subprocess.TimeoutExpired:
            return self._result(False, "", "timeout", 124)
        return self._result(p.returncode == 0, p.stdout, p.stderr, p.returncode)

    def _binds(self) -> list[str]:
        out: list[str] = []
        for p in ("/usr", "/lib", "/lib64", "/bin", "/sbin"):
            if os.path.isdir(p):
                out += ["--ro-bind", p, p]
        # Dynamic linker cache helps some libcs resolve sonames.
        if os.path.isfile("/etc/ld.so.cache"):
            out += ["--ro-bind", "/etc/ld.so.cache", "/etc/ld.so.cache"]
        return out

    def _run_bwrap(self, env: dict[str, str], timeout: float) -> dict:
        exe = self._python()
        # The interpreter may live under /usr; also bind its resolved directory if needed.
        binds = self._binds()
        real = os.path.realpath(exe)
        # Bind the whole prefix (bin + lib), not only the directory that holds the binary.
        prefix = str(Path(real).resolve().parent.parent)
        if not any(prefix == b or prefix.startswith(b.rstrip("/") + "/") for b in ("/usr", "/lib", "/bin", "/sbin")):
            if os.path.isdir(prefix):
                binds += ["--ro-bind", prefix, prefix]
        cmd = [
            "bwrap",
            *binds,
            "--dev", "/dev",
            "--proc", "/proc",
            "--tmpfs", "/tmp",
            "--bind", str(self.workspace), str(self.workspace),
            "--chdir", str(self.workspace),
            "--unshare-net",
            "--unshare-pid",
            "--die-with-parent",
            "--clearenv",
        ]
        for k, v in env.items():
            cmd += ["--setenv", k, v]
        cmd += [exe, "-I", str(self.workspace / "_boot.py")]
        try:
            p = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
        except subprocess.TimeoutExpired:
            return self._result(False, "", "timeout", 124)
        return self._result(p.returncode == 0, p.stdout, p.stderr, p.returncode)

    def teardown(self) -> None:
        self.closed = True
        self._proc = None
        if self._owns_workspace and self.workspace.exists():
            shutil.rmtree(self.workspace, ignore_errors=True)
