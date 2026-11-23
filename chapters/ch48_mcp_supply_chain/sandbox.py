"""Run a command with less of the machine (Chapter 48).

launch_argv(argv, mode) returns the argv that runs `argv`:
  plain    as is
  scrubbed as is, with an empty environment except PATH and a decoy
           HOME (the caller makes the decoy)
  bwrap    under bubblewrap: system directories read-only, the code
           directory read-only, a private /tmp and HOME, no network,
           a new PID namespace, and limits on memory, CPU time and
           file size set with prlimit
"""
import os
import shutil
from pathlib import Path

CODE = Path(__file__).resolve().parents[2]
# No process-count limit: RLIMIT_NPROC counts every process the user
# owns on the machine, sandboxed or not, so on a shared box it either
# fails at once or limits nothing. See the chapter.
LIMITS = ["--as=1073741824", "--cpu=20", "--fsize=10485760"]


USERBASE = os.path.expanduser("~/.local")   # where mcp is installed


def env_for(mode, home):
    """The environment for a launch. `home` is a decoy, never the real
    one; PYTHONUSERBASE keeps the installed packages importable."""
    if mode == "plain":
        return {**os.environ, "HOME": str(home),
                "PYTHONUSERBASE": USERBASE}
    return {"PATH": "/usr/bin:/bin", "HOME": str(home),
            "PYTHONUSERBASE": USERBASE,
            "PYTHONPATH": str(CODE), "PYTHONDONTWRITEBYTECODE": "1"}


def launch_argv(argv, mode):
    if mode in ("plain", "scrubbed"):
        return list(argv)
    if mode != "bwrap":
        raise ValueError(mode)
    assert shutil.which("bwrap") and shutil.which("prlimit")
    b = ["bwrap", "--ro-bind", "/usr", "/usr", "--symlink", "usr/lib",
         "/lib", "--symlink", "usr/lib64", "/lib64", "--symlink",
         "usr/bin", "/bin", "--proc", "/proc", "--dev", "/dev",
         "--tmpfs", "/tmp", "--dir", "/home/agent",
         "--ro-bind", str(CODE), str(CODE), "--chdir", "/tmp",
         "--unshare-net", "--unshare-pid", "--unshare-ipc",
         "--unshare-uts", "--die-with-parent", "--new-session",
         "--clearenv", "--setenv", "PATH", "/usr/bin:/bin",
         "--setenv", "HOME", "/home/agent",
         "--setenv", "PYTHONPATH", str(CODE),
         "--setenv", "PYTHONDONTWRITEBYTECODE", "1"]
    pl = os.path.expanduser("~/.local/lib")
    if os.path.isdir(pl):        # user site-packages, read-only
        b += ["--ro-bind", pl, "/home/agent/.local/lib"]
    return ["prlimit", *LIMITS, "--", *b, "--", *argv]
