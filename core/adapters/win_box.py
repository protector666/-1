"""Windows 10+ AppContainer launcher. No capabilities, no shell, two private pipes."""
import ctypes as c
from ctypes import wintypes as w
import functools
import msvcrt
import os
from pathlib import Path
import shutil
import subprocess
import sys
import threading
import uuid
import zipfile

from core.registry import ROOT

K = c.WinDLL("kernel32", use_last_error=True)
P, D, Z = c.c_void_p, w.DWORD, c.c_size_t


def api(name, ret, *params):
    fn = getattr(K, name)
    fn.argtypes, fn.restype = params, ret
    return fn


def check(ok):
    if not ok:
        raise c.WinError(c.get_last_error())
    return ok


class Startup(c.Structure):
    _fields_ = [("cb", D), ("reserved", P), ("desktop", P), ("title", P),
                ("coords", D*7), ("flags", D), ("show", w.WORD), ("count", w.WORD),
                ("pad", P), ("stdin", P), ("stdout", P), ("stderr", P), ("attributes", P)]


class Process(c.Structure):
    _fields_ = [("process", P), ("thread", P), ("pid", D), ("tid", D)]


class Limits(c.Structure):
    _fields_ = [("time", c.c_longlong), ("jobtime", c.c_longlong), ("flags", D),
                ("minimum", Z), ("maximum", Z), ("active", D), ("affinity", Z),
                ("priority", D), ("schedule", D), ("io", c.c_ulonglong*6),
                ("memory", Z), ("jobmemory", Z), ("peak", Z), ("jobpeak", Z)]


class Security(c.Structure):
    _fields_ = [("sid", P), ("caps", P), ("count", D), ("reserved", D)]


close = api("CloseHandle", w.BOOL, P)
create_job = api("CreateJobObjectW", P, P, P)
set_job = api("SetInformationJobObject", w.BOOL, P, D, P, D)
init = api("InitializeProcThreadAttributeList", w.BOOL, P, D, D, P)
update = api("UpdateProcThreadAttribute", w.BOOL, P, D, Z, P, Z, P, P)
release = api("DeleteProcThreadAttributeList", None, P)
create = api("CreateProcessW", w.BOOL, w.LPCWSTR, w.LPWSTR, P, P, w.BOOL, D, P,
             w.LPCWSTR, P, P)
free_sid = c.WinDLL("advapi32").FreeSid
free_sid.argtypes, free_sid.restype = (P,), P
profile = c.WinDLL("userenv").CreateAppContainerProfile
profile.argtypes, profile.restype = (w.LPCWSTR, w.LPCWSTR, w.LPCWSTR, P, D, P), c.c_long
remove_profile = c.WinDLL("userenv").DeleteAppContainerProfile
remove_profile.argtypes, remove_profile.restype = (w.LPCWSTR,), c.c_long
_lock = threading.Lock()


@functools.lru_cache(1)
def _runtime():
    """Give packaged apps RX only on a separate interpreter, never on the repository."""
    if c.sizeof(P) != 8 or sys.version_info < (3, 11):
        raise RuntimeError("请使用 Windows 64 位 Python 3.11+")
    base = Path(sys.base_prefix)
    name = f"python{sys.version_info.major}{sys.version_info.minor}"
    root = ROOT / ".cache" / "host-python" / (name+"-"+str(sys.version_info.micro)+"-1")
    if (root/"ready").is_file():
        return root
    target = root.with_name(uuid.uuid4().hex)
    target.mkdir(parents=True)
    for item in ("python.exe", "python3.dll", name+".dll", "vcruntime140.dll",
                 "vcruntime140_1.dll", "DLLs/_decimal.pyd"):
        if (base/item).is_file():
            shutil.copyfile(base/item, target/Path(item).name)
    lib = base/"Lib"
    with zipfile.ZipFile(target/"stdlib.zip", "w") as bundle:
        for folder in ("", "encodings", "json", "collections", "re", "importlib", "urllib"):
            for file in (lib/folder).glob("*.py"):
                bundle.write(file, file.relative_to(lib).as_posix())
    (target/(name+"._pth")).write_text("stdlib.zip\n.\n", encoding="ascii")
    (target/"ready").write_text("1", encoding="ascii")
    subprocess.run([str(Path(os.environ["SystemRoot"])/"System32/icacls.exe"), str(target),
                    "/grant", "*S-1-15-2-1:(OI)(CI)(RX)"], check=True, capture_output=True)
    target.rename(root)
    return root


def runtime():
    with _lock:
        return _runtime()


class WindowsBox:
    def __init__(self, bootstrap):
        self.job = self.handle = self.profile = None
        self.stdin = self.stdout = None
        try:
            self.launch(bootstrap)
        except BaseException:
            self.kill()
            self.wait()
            for io in (self.stdin,self.stdout):
                if io is not None:
                    io.close()
            raise

    def launch(self, bootstrap):
        root = runtime()
        self.job = check(create_job(None, None))
        # kill-on-close, per-process time, memory, one process only
        limits = Limits(time=150_000_000, flags=0x2000 | 0x100 | 8 | 2,
                        memory=192*1024*1024, active=1)
        check(set_job(self.job, 9, c.byref(limits), c.sizeof(limits)))
        security, proc, size = Security(), Process(), Z()
        sid = P()
        name = "BeanArena."+uuid.uuid4().hex
        hr = profile(name, name, name, None, 0, c.byref(sid))
        if hr:
            raise OSError(f"AppContainer 0x{hr & 0xffffffff:08x}")
        self.profile = name
        security.sid = sid
        inp, out = os.pipe()
        self.stdin = os.fdopen(out, "wb",buffering=0)
        src, dst = os.pipe()
        self.stdout = os.fdopen(src, "rb",buffering=0)
        null = os.open(os.devnull, os.O_WRONLY)
        try:
            inherited = (P*3)(*[msvcrt.get_osfhandle(fd) for fd in (inp, dst, null)])
            for h in inherited:
                os.set_handle_inheritable(h, True)
            init(None, 3, 0, c.byref(size))
            table = c.create_string_buffer(size.value)
            check(init(table, 3, 0, c.byref(size)))
            try:
                for key, value in ((0x20002, inherited), (0x20009, security),
                                   (0x2000D, P(self.job))):
                    check(update(table, 0, key, c.byref(value), c.sizeof(value), None, None))
                st = Startup(cb=c.sizeof(Startup), flags=0x100, stdin=inherited[0],
                             stdout=inherited[1], stderr=inherited[2], attributes=c.addressof(table))
                exe = str(root/"python.exe")
                args = [exe, "-u", "-I", "-S", "-B", "-X", "utf8", "-c", bootstrap]
                command = c.create_unicode_buffer(subprocess.list2cmdline(args))
                env = c.create_unicode_buffer("".join(k+"="+os.environ[k]+"\0" for k in
                    ("APPDATA","LOCALAPPDATA","SystemRoot","TEMP","TMP","USERPROFILE","WINDIR")
                    if k in os.environ))
                check(create(exe, command, None, None, True, 0x08080400, env,
                             str(root), c.byref(st), c.byref(proc)))
                self.handle = proc.process
                close(proc.thread)
            finally:
                release(table)
        finally:
            for fd in (inp, dst, null):
                os.close(fd)
            free_sid(sid)

    def kill(self):
        if self.job:
            close(self.job)
            self.job = None

    def wait(self):
        if self.handle:
            api("WaitForSingleObject", D, P, D)(self.handle, 2000)
            close(self.handle)
            self.handle = None

        if self.profile:
            remove_profile(self.profile)
            self.profile = None

