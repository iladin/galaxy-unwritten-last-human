"""The language models: Echo's runs on this computer's processor; the galaxy's is the same one, or any OpenAI-style address."""
import ctypes, json, os, shutil, socket, subprocess, time, urllib.error, urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
MODEL_URL = "https://huggingface.co/unsloth/Qwen3.5-2B-GGUF/resolve/main/Qwen3.5-2B-Q4_K_M.gguf"


def find_server():
    for path in (shutil.which("llama-server"), HERE / "llama.cpp" / "llama-server.exe",
                 Path.home() / ".unsloth/llama.cpp/build/bin/Release/llama-server.exe"):
        if path and Path(path).is_file():
            return str(path)
    return None


def tie_to_us(proc):
    """Windows: the server ends when this program does, however that happens. Keep the result."""
    if os.name != "nt":
        return None
    from ctypes import wintypes as w
    k = ctypes.WinDLL("kernel32")
    k.CreateJobObjectW.restype = w.HANDLE
    k.SetInformationJobObject.argtypes = [w.HANDLE, ctypes.c_int, ctypes.c_void_p, w.DWORD]
    k.AssignProcessToJobObject.argtypes = [w.HANDLE, w.HANDLE]
    limits = (ctypes.c_byte * 144)()
    ctypes.c_uint32.from_buffer(limits, 16).value = 0x2000  # KILL_ON_JOB_CLOSE
    job = k.CreateJobObjectW(None, None)
    k.SetInformationJobObject(job, 9, limits, 144)
    k.AssignProcessToJobObject(job, int(proc._handle))
    return job


def post(url, body, headers=None, timeout=40):
    request = urllib.request.Request(url, json.dumps(body).encode(), {"Content-Type": "application/json", **(headers or {})})
    with urllib.request.urlopen(request, timeout=timeout) as r:
        return json.load(r)


class Local:
    """llama-server on the processor. Each kind of question has a slot of its own, so its fixed text stays ready."""

    def __init__(self, model, threads=6):
        model = (HERE / model).resolve()
        if not model.is_file():  # RED, the wingman project next door, uses the same file
            shared = HERE.parent / "galaxy-unwritten-ai-pilot" / "models" / model.name
            model = shared if shared.is_file() else model
        server = find_server()
        if not server:
            raise RuntimeError("llama-server is missing. Install it with: winget install ggml.llamacpp   then open a new window.")
        if not model.is_file():
            raise RuntimeError(f"Echo's model is missing: {model}\nDownload it (1.3 GB) from {MODEL_URL}\ninto the models folder, or set its place in settings.json.")
        with socket.socket() as s:
            s.bind(("127.0.0.1", 0))
            port = s.getsockname()[1]
        self.url = f"http://127.0.0.1:{port}"
        self.log = open(HERE / "server.log", "w", encoding="utf-8")
        flags = getattr(subprocess, "CREATE_NO_WINDOW", 0) | getattr(subprocess, "BELOW_NORMAL_PRIORITY_CLASS", 0)
        self.proc = subprocess.Popen([server, "-m", str(model), "--host", "127.0.0.1", "--port", str(port), "--device", "none", "-ngl", "0",
                                      "-t", str(threads), "-c", "12288", "-np", "3", "--jinja"], stdout=self.log, stderr=self.log,
                                     env=dict(os.environ, CUDA_VISIBLE_DEVICES="-1"), creationflags=flags)  # the graphics card is the game's
        self.job = tie_to_us(self.proc)
        end = time.monotonic() + 90
        while True:
            if self.proc.poll() is not None or time.monotonic() > end:
                self.close()
                raise RuntimeError("The model did not start; see server.log")
            try:
                urllib.request.urlopen(self.url + "/health", timeout=2).close()
                return
            except (urllib.error.URLError, OSError):
                time.sleep(0.2)

    def ask(self, messages, max_tokens, words=None, slot=0, warm=0.0):
        body = {"messages": messages, "max_tokens": max_tokens, "temperature": warm, "cache_prompt": True, "id_slot": slot,
                "chat_template_kwargs": {"enable_thinking": False}}
        if words:
            body["grammar"] = "root ::= " + " | ".join(f'"{w}"' for w in words)
        return (post(self.url + "/v1/chat/completions", body)["choices"][0]["message"].get("content") or "").strip()

    def close(self):
        if self.proc.poll() is None:
            self.proc.terminate()
            self.proc.wait(10)
        self.log.close()


class Hosted:
    """Any address that speaks the OpenAI chat format. The key is read from an environment variable, never from a file."""

    def __init__(self, url, model, key_variable, extra=None):
        self.url, self.model, self.key = url.rstrip("/"), model, os.environ.get(key_variable, "")
        self.extra = extra or {}
        if not model:
            raise RuntimeError("settings.json: galaxy.model is empty. Name the hosted model, or set galaxy.use to local.")
        if not self.key and "127.0.0.1" not in url and "localhost" not in url:
            raise RuntimeError(f"The environment variable {key_variable} holds no key for {url}")

    def ask(self, messages, max_tokens, words=None, slot=0, warm=0.0):
        body = {"model": self.model, "messages": messages, "max_tokens": max_tokens + (0 if words else 60), "temperature": warm, **self.extra}
        text = (post(self.url + "/chat/completions", body, {"Authorization": f"Bearer {self.key}"} if self.key else None, 20)
                ["choices"][0]["message"].get("content") or "").strip()
        if not text:
            raise ValueError("The hosted model sent an empty answer. If it is one that thinks first, switch that off in galaxy.extra.")
        if words:
            low = text.lower()
            return min((w for w in words if w in low), key=low.index, default=words[1])
        return text

    def close(self):
        pass
