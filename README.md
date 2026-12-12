# YouTube Video Summarizer & Q&A

A local Python app that fetches a video's English captions, summarizes them, and answers questions about the transcript. It uses **Qwen 2.5 7B through Ollama on your computer**. IBM watsonx and IBM credentials are not used.

## What you need

- Python 3.10 or newer
- Ollama installed and running: <https://ollama.com/download>
- About 8 GB of system memory as a practical minimum for the 7B model; more helps. A supported GPU can improve speed, but Ollama may run on CPU too.
- Internet access to download the model and fetch YouTube captions

The model download is several gigabytes (about 4.7 GB for the default Ollama package; exact size can vary). It stays on your computer after download.

## Run from VS Code on Windows

1. Install and start Ollama. The first time, download the model from a VS Code terminal:

   ```powershell
   ollama pull qwen2.5:7b
   ```

2. In VS Code, choose **File → Open Folder** and open the project folder. Then choose **Terminal → New Terminal**.
3. In the integrated terminal, create the Python environment and install the packages:

   ```powershell
   python -m venv .venv
   .\.venv\Scripts\python.exe -m pip install -r requirements.txt
   ```

4. Start the app:

   ```powershell
   .\.venv\Scripts\python.exe app.py
   ```

Gradio prints a local address and a public `gradio.live` share link. Keep Ollama and the VS Code terminal running while the app is in use. The share link is temporary (up to one week, best effort); it stops working if the app or your computer stops.

## Screenshots

The app is running locally in VS Code with a transcript loaded, then showing a generated summary and answer:

![App with a YouTube transcript loaded](app-transcript-loaded.jpg)

![Generated video summary and Q&A answer](app-summary-and-qa.jpg)

## Notes

- Captions must be available in English. Some videos have captions disabled or may not be accessible from your network.
- The 7B model can take time, especially on CPU. A long transcript is summarized in sections.
- To use another Ollama model, download it with `ollama pull MODEL_NAME`, then set `OLLAMA_MODEL` before starting the app. For a different local Ollama address, set `OLLAMA_URL`.
- Keep the public share link private if you do not want others using your computer's model resources.

## GitHub hosting

GitHub stores the source code and setup instructions. It does **not** run this Python app; the `gradio.live` share link is created when you run `app.py` on your computer.

