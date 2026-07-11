from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import tempfile
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Lock

from .context import ContextStore

try:
    import whisper  # type: ignore
except ImportError:  # pragma: no cover
    whisper = None


class CaptureStore:
    def __init__(self, output_path: str | Path, context_store: ContextStore | None = None) -> None:
        self.output_path = Path(output_path)
        self.output_path.parent.mkdir(parents=True, exist_ok=True)
        self.output_path.write_bytes(b"")
        self._lock = Lock()
        self.context_store = context_store or ContextStore(storage_path="context.json")

    def write_chunk(self, data: bytes) -> None:
        with self._lock:
            with self.output_path.open("ab") as handle:
                handle.write(data)

    def reset(self) -> None:
        with self._lock:
            self.output_path.write_bytes(b"")

    def transcribe_to_context(self) -> None:
        if whisper is None:
            return

        if not self.output_path.exists() or self.output_path.stat().st_size == 0:
            return

        with tempfile.TemporaryDirectory() as tmp_dir:
            source_path = Path(tmp_dir) / "captured.webm"
            source_path.write_bytes(self.output_path.read_bytes())

            audio_path = source_path
            ffmpeg_path = shutil.which("ffmpeg")
            if ffmpeg_path:
                wav_path = source_path.with_suffix(".wav")
                try:
                    subprocess.run(
                        [ffmpeg_path, "-y", "-i", str(source_path), "-vn", "-ac", "1", "-ar", "16000", str(wav_path)],
                        check=True,
                        capture_output=True,
                    )
                    audio_path = wav_path
                except (subprocess.CalledProcessError, FileNotFoundError):
                    audio_path = source_path

            try:
                model = whisper.load_model("tiny")
                result = model.transcribe(str(audio_path))
                text = result.get("text", "").strip()
                if text:
                    self.context_store.add_chunk(text)
            except (FileNotFoundError, OSError):
                pass

            self.reset()


class AudioCaptureHandler(BaseHTTPRequestHandler):
    server_version = "BuddyAudio/1.0"

    def _send_json(self, status_code: int, payload: bytes, extra_headers: dict[str, str] | None = None) -> None:
        try:
            self.send_response(status_code)
            self.send_header("Content-Type", "application/json")
            self.send_header("Access-Control-Allow-Origin", "*")
            self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
            self.send_header("Access-Control-Allow-Headers", "Content-Type")
            if extra_headers:
                for key, value in extra_headers.items():
                    self.send_header(key, value)
            self.end_headers()
            self.wfile.write(payload)
        except (BrokenPipeError, ConnectionResetError, OSError):
            pass

    def do_OPTIONS(self) -> None:  # noqa: N802
        self.send_response(204)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.end_headers()

    def do_GET(self) -> None:  # noqa: N802
        if self.path == "/health":
            payload = json.dumps({"status": "ok"}).encode("utf-8")
            self._send_json(200, payload)
        else:
            self.send_error(404)

    def do_POST(self) -> None:  # noqa: N802
        if self.path == "/audio":
            length = int(self.headers.get("Content-Length", "0"))
            data = self.rfile.read(length)
            self.server.capture_store.write_chunk(data)
            self._send_json(200, b'{"status":"received"}')
        elif self.path == "/reset":
            self.server.capture_store.reset()
            self._send_json(200, b'{}')
        elif self.path == "/transcribe":
            self.server.capture_store.transcribe_to_context()
            self._send_json(200, b'{"status":"transcribed"}')
        else:
            self.send_error(404)

    def log_message(self, format: str, *args: object) -> None:  # noqa: A003
        return


class BuddyAudioServer(ThreadingHTTPServer):
    def __init__(self, server_address: tuple[str, int], handler_class: type[BaseHTTPRequestHandler], capture_store: CaptureStore) -> None:
        super().__init__(server_address, handler_class)
        self.capture_store = capture_store


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Receive audio chunks from the Chrome extension")
    parser.add_argument("--host", default="0.0.0.0")
    parser.add_argument("--port", default=8766, type=int)
    parser.add_argument("--output", default="captured_audio.webm")
    return parser


def run_server(host: str = "0.0.0.0", port: int = 8766, output_path: str | Path = "captured_audio.webm", context_file: str | Path = "context.json") -> None:
    capture_store = CaptureStore(output_path, context_store=ContextStore(storage_path=context_file))
    server = BuddyAudioServer((host, port), AudioCaptureHandler, capture_store)
    print(f"Listening for extension audio on http://{host}:{port}")
    server.serve_forever()


def main() -> None:
    parser = build_parser()
    parser.add_argument("--context-file", default="context.json")
    args = parser.parse_args()
    run_server(host=args.host, port=args.port, output_path=args.output, context_file=args.context_file)


if __name__ == "__main__":
    main()
