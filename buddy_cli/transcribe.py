from __future__ import annotations

import argparse
import os
from typing import List

from .context import ContextStore
from .rag import GeminiRAG

try:
    import whisper  # type: ignore
except ImportError:  # pragma: no cover
    whisper = None


class TranscriptionService:
    def __init__(self, model_name: str = "tiny") -> None:
        self.model_name = model_name
        self.model = None
        if whisper is not None:
            self.model = whisper.load_model(model_name)

    def transcribe_file(self, audio_path: str | os.PathLike[str]) -> List[str]:
        if self.model is None:
            raise RuntimeError("Whisper is not installed. Install openai-whisper to enable transcription.")

        result = self.model.transcribe(str(audio_path))
        text = result.get("text", "").strip()
        if text:
            return [text]

        return [
            segment.get("text", "").strip()
            for segment in result.get("segments", [])
            if segment.get("text", "").strip()
        ]


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Transcribe audio and maintain watch-time context")
    parser.add_argument("audio", nargs="?", help="Path to an audio file to transcribe")
    parser.add_argument("--model", default="tiny", help="Whisper model size to use")
    parser.add_argument("--context-file", default="context.json", help="Path to the JSON context store")
    parser.add_argument("--query", help="Ask a question about the currently stored context")
    parser.add_argument("--interactive", action="store_true", help="Start a simple interactive chat over stored context")
    return parser


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()

    store = ContextStore(storage_path=args.context_file)

    if args.audio:
        service = TranscriptionService(model_name=args.model)
        segments = service.transcribe_file(args.audio)

        for segment in segments:
            store.add_chunk(segment)

        print("Transcription complete")
        print("Recent context:")
        for chunk in store.get_context_window(5):
            print(f"- {chunk}")

    if args.query:
        try:
            rag = GeminiRAG(context_store=store)
            print(rag.ask(args.query))
        except Exception as exc:
            print("Relevant context:")
            print(store.find_relevant_context(args.query))
            print(f"RAG unavailable: {exc}")

    if args.interactive:
        print("Interactive mode. Type 'quit' to exit.")
        while True:
            try:
                user_input = input("You: ").strip()
            except EOFError:
                break

            if user_input.lower() in {"quit", "exit"}:
                break

            print("Buddy:")
            try:
                rag = GeminiRAG(context_store=store)
                print(rag.ask(user_input))
            except Exception as exc:
                print(store.find_relevant_context(user_input))
                print(f"RAG unavailable: {exc}")

    if not args.audio and not args.query and not args.interactive:
        parser.error("Please provide an audio file path, a query, or enable --interactive")


if __name__ == "__main__":
    main()
