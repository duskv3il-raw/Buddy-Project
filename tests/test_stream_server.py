import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from buddy_cli.stream_server import CaptureStore


class CaptureStoreTests(unittest.TestCase):
    def test_capture_store_writes_and_resets(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            path = Path(tmp_dir) / "capture.webm"
            store = CaptureStore(path)

            store.write_chunk(b"abc")
            store.write_chunk(b"def")

            self.assertEqual(path.read_bytes(), b"abcdef")

            store.reset()
            self.assertEqual(path.read_bytes(), b"")

    def test_transcribe_to_context_handles_missing_ffmpeg(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            path = Path(tmp_dir) / "capture.webm"
            path.write_bytes(b"fake audio")
            store = CaptureStore(path)

            class StubModel:
                def transcribe(self, *_args, **_kwargs):
                    raise FileNotFoundError("ffmpeg")

            with patch("buddy_cli.stream_server.whisper") as whisper_module:
                whisper_module.load_model.return_value = StubModel()
                store.transcribe_to_context()

            self.assertEqual(path.read_bytes(), b"")


if __name__ == "__main__":
    unittest.main()
