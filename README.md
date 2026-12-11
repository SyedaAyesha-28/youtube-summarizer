# YouTube Video Summarizer & Q&A

A local Python app that fetches a video's English captions, summarizes them, and answers questions about the transcript. It uses **Qwen 2.5 7B through Ollama on your computer**. IBM watsonx and IBM credentials are not used.

## Requirements

- Python 3.10 or newer
- Ollama installed and running: https://ollama.com/download
- About 8 GB of system memory as a practical minimum for the 7B model; more helps. Ollama may use a supported GPU or run on CPU.
- Internet access to download the model and fetch YouTube captions

The model download is about 4.7 GB and stays on your computer.

## Start on Windows

1. Install Ollama and open it.
2. In PowerShell, download the model once: ollama pull qwen2.5:7b
3. In this project folder, create a Python environment and install dependencies:
   - py -m venv .venv
   - .\.venv\Scripts\Activate.ps1
   - pip install -r requirements.txt
4. Start the app: python app.py

Gradio prints a local address and a public gradio.live share link. The link lasts up to one week. Keep your computer, Ollama, and the Python app running while people use it. Anyone with the link can access the app while it is live.

## Notes

- English captions must be available for the video. Some videos may block caption access.
- Responses may be slow on CPU, especially for long videos.
- Change the local Ollama model with the OLLAMA_MODEL environment variable after downloading a different model.
- Do not commit model files or secrets. .gitignore excludes local environments and common model files.
