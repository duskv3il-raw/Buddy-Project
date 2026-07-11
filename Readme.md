This project aims to create a buddy for any media you watch in Chrome, including YouTube lectures, movies, and other streams from any tab.

The current prototype already includes:
1. A small CLI transcription flow that accepts an audio file, runs Whisper, and stores the transcript in persistent context.
2. A simple context memory layer that remembers the watched portion and can answer questions against it.
3. A browser extension shell that can be extended to capture tab audio and pipe it to the local CLI.

Run the CLI locally with:
- python -m buddy_cli.transcribe sample.wav
- python -m buddy_cli.transcribe --query "What happened in the scene?"
- python -m buddy_cli.transcribe --interactive

Next steps for the full experience:
- connect the Chrome extension to capture live tab audio
- stream the audio chunks to the Python service for real-time transcription
- add a richer retrieval layer and an LLM-backed chat experience