import tempfile
import unittest
from pathlib import Path

from buddy_cli.context import ContextStore


class ContextStoreTests(unittest.TestCase):
    def test_context_store_appends_and_retrieves_relevant_text(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            path = Path(tmp_dir) / "context.json"
            store = ContextStore(storage_path=path)

            store.add_chunk("The movie begins with a mystery in the forest.")
            store.add_chunk("The detective investigates the old house.")

            self.assertEqual(
                store.get_context_window(2),
                [
                    "The movie begins with a mystery in the forest.",
                    "The detective investigates the old house.",
                ],
            )

            relevant = store.find_relevant_context("What happens in the house?")
            self.assertIn("old house", relevant.lower())

    def test_context_store_persists_to_disk(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            path = Path(tmp_dir) / "context.json"
            store = ContextStore(storage_path=path)
            store.add_chunk("A quiet scene follows.")

            reloaded = ContextStore(storage_path=path)
            self.assertEqual(reloaded.get_context_window(1), ["A quiet scene follows."])

    def test_context_store_creates_file_on_init(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            path = Path(tmp_dir) / "context.json"
            ContextStore(storage_path=path)
            self.assertTrue(path.exists())


if __name__ == "__main__":
    unittest.main()
