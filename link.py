"""The game's AI companion link: one `gu_modder mcp pilot` process, asked one thing at a time."""
import json, os, queue, subprocess, threading, time

GAME = r"C:\Program Files (x86)\Steam\steamapps\common\Galaxy Unwritten"


class LinkError(Exception):
    """The game (or its tool) could not answer; the text says why."""


class Released(LinkError):
    """The seat is no longer ours: the player dismissed or disconnected the companion."""


class PilotLink:
    def __init__(self, tool=os.path.join(GAME, "gu_modder.exe")):
        self.proc = subprocess.Popen([tool, "mcp", "pilot"], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                     stderr=subprocess.DEVNULL, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        self.answers = queue.Queue()
        self.next_id = 0
        threading.Thread(target=self._read, daemon=True).start()
        self._request("initialize", {"protocolVersion": "2025-06-18", "capabilities": {},
                                     "clientInfo": {"name": "the-last-human", "version": "0.1"}})
        self._send({"jsonrpc": "2.0", "method": "notifications/initialized"})

    def _read(self):
        for line in self.proc.stdout:
            try:
                self.answers.put(json.loads(line))
            except ValueError:
                pass
        self.answers.put(None)

    def _send(self, message):
        try:
            self.proc.stdin.write(json.dumps(message).encode() + b"\n")
            self.proc.stdin.flush()
        except OSError:
            raise LinkError("gu_modder has stopped") from None

    def _request(self, method, params, timeout=30):
        self.next_id += 1
        self._send({"jsonrpc": "2.0", "id": self.next_id, "method": method, "params": params})
        end = time.monotonic() + timeout
        while True:
            try:
                answer = self.answers.get(timeout=max(0.01, end - time.monotonic()))
            except queue.Empty:
                raise LinkError("The game did not answer in time") from None
            if answer is None:
                raise LinkError("gu_modder has stopped")
            if answer.get("id") == self.next_id:
                if "error" in answer:
                    raise LinkError(answer["error"].get("message", "gu_modder refused the request"))
                return answer["result"]

    def call(self, tool, **arguments):
        result = self._request("tools/call", {"name": tool, "arguments": arguments})
        text = "".join(c.get("text", "") for c in result.get("content", []))
        try:
            data = json.loads(text)
        except ValueError:
            data = {"error": text}
        if "released" in data and tool != "release_pilot":
            raise Released(str(data["released"])[:300])
        if result.get("isError") or data.get("ok") is False:
            raise LinkError(str(data.get("error") or text)[:300])
        return data

    def close(self):
        if self.proc.poll() is None:
            self.proc.stdin.close()
            try:
                self.proc.wait(5)
            except subprocess.TimeoutExpired:
                self.proc.kill()
