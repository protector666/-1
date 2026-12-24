"""One bounded JSON-lines response per request. Only run reviewed executables."""
import json
import os
import queue
import subprocess
import sys
import threading


class BotProcess:
    def __init__(self, folder, meta, timeout=0.050):
        self.folder = folder
        self.cmd = [sys.executable if part == "{python}" else part for part in meta["command"]]
        self.timeout = timeout
        self.process = None
        self.consecutive = 0

    def _spawn(self):
        env = {k:v for k,v in os.environ.items() if k.upper() in
               {"PATH","SYSTEMROOT","WINDIR","TEMP","TMP","LANG","LC_ALL","LD_LIBRARY_PATH"}}
        env.update(PYTHONUNBUFFERED="1", PYTHONIOENCODING="utf-8", PYTHONHASHSEED="0")
        return subprocess.Popen(self.cmd, cwd=self.folder, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                stderr=subprocess.DEVNULL, env=env, bufsize=0)

    def _start(self):
        proc = self._spawn()
        self.process = proc
        self.requests, self.responses = queue.Queue(), queue.Queue()
        self.start_error = None
        def exchange(requests, responses):
            try:
                if getattr(self, "initial", None):
                    proc.stdin.write(self.initial)
                    proc.stdin.flush()
                while True:
                    # Buffered reader provides bounded line reads without a syscall for each byte.
                    line = reader.readline(4097)
                    if not line:
                        raise EOFError
                    if len(line) > 4096 or not line.endswith(b"\n"):
                        raise ValueError
                    responses.put(line)
                    data = requests.get()
                    if data is None:
                        return
                    proc.stdin.write(data)
            except (OSError, EOFError, ValueError):
                responses.put(None)
            finally:
                reader.close()
        import io
        reader = io.BufferedReader(proc.stdout)
        self.thread = threading.Thread(target=exchange, args=(self.requests,self.responses), daemon=True)
        self.thread.start()
        line = self.responses.get(timeout=5)
        if line and line.startswith(b"CHECK "):
            self.start_error = line[6:300].decode("utf8","replace").strip()
        if line is None or self.start_error or json.loads(line) != {"ready":1}:
            raise ValueError("bad_handshake")

    def close(self):
        if self.process is None:
            return
        self.requests.put(None)
        self.process.kill()
        self.process.wait()
        self.thread.join(timeout=1)
        self.process.stdin.close()
        self.process = None

    def decide(self, observation):
        error = None
        try:
            if self.process is None:
                self._start()
            self.requests.put(json.dumps(observation, separators=(",", ":")).encode() + b"\n")
            line = self.responses.get(timeout=self.timeout)
            if line is None:
                raise EOFError
            try:
                action = json.loads(line)
            except (ValueError, UnicodeError, RecursionError):
                action = None
                error = "invalid_json"
            self.consecutive = 0
            return action if error is None else {"type":"STAY"}, error
        except queue.Empty:
            self.consecutive += 1
            error = "timeout_limit" if self.consecutive >= 3 else "timeout"
        except (OSError, EOFError, ValueError, UnicodeError, RecursionError):
            self.consecutive = 0
            error = "process_error"
        self.close()
        return {"type":"STAY"}, error
