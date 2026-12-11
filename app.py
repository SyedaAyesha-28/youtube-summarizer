import os
import re
from typing import Optional

import gradio as gr
import requests
from youtube_transcript_api import YouTubeTranscriptApi


OLLAMA_URL = os.getenv("OLLAMA_URL", "http://localhost:11434")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "qwen2.5:7b")


def extract_video_id(url: str) -> Optional[str]:
    """Accept standard, short, embed, and Shorts YouTube URLs."""
    match = re.search(
        r"(?:youtube\.com/(?:watch\?.*?v=|embed/|shorts/)|youtu\.be/)([A-Za-z0-9_-]{11})",
        (url or "").strip(),
    )
    return match.group(1) if match else None


def fetch_transcript(url: str) -> str:
    video_id = extract_video_id(url)
    if not video_id:
        raise ValueError("Enter a valid YouTube video URL.")

    api = YouTubeTranscriptApi()
    transcript = api.fetch(video_id, languages=["en"])
    lines = []
    for item in transcript:
        text = getattr(item, "text", "").replace("\n", " ").strip()
        if text:
            start = int(getattr(item, "start", 0))
            timestamp = f"{start // 60:02d}:{start % 60:02d}"
            lines.append(f"[{timestamp}] {text}")
    if not lines:
        raise ValueError("No English captions were found for this video.")
    return "\n".join(lines)


def ask_local_model(prompt: str, max_tokens: int = 700) -> str:
    """Call the local Ollama service; no remote model API or credentials."""
    try:
        response = requests.post(
            f"{OLLAMA_URL.rstrip('/')}/api/generate",
            json={
                "model": OLLAMA_MODEL,
                "prompt": prompt,
                "stream": False,
                "options": {"num_ctx": 8192, "num_predict": max_tokens, "temperature": 0.2},
            },
            timeout=600,
        )
        if response.status_code == 404:
            raise RuntimeError(
                f"Ollama could not find {OLLAMA_MODEL}. In a terminal, run: ollama pull {OLLAMA_MODEL}"
            )
        response.raise_for_status()
        result = response.json().get("response", "").strip()
        if not result:
            raise RuntimeError("The local model returned an empty response. Try again.")
        return result
    except requests.ConnectionError as exc:
        raise RuntimeError(
            "Ollama is not running. Start Ollama, then restart this app."
        ) from exc
    except requests.Timeout as exc:
        raise RuntimeError("The local model took too long to respond. Try a shorter transcript or question.") from exc


def split_transcript(transcript: str, max_chars: int = 9000) -> list[str]:
    """Split near sentence boundaries to keep prompts within the model context."""
    chunks = []
    remaining = transcript.strip()
    while len(remaining) > max_chars:
        boundary = remaining.rfind("\n", 0, max_chars)
        if boundary < max_chars // 2:
            boundary = remaining.rfind(". ", 0, max_chars)
        if boundary < max_chars // 2:
            boundary = max_chars
        else:
            boundary += 1
        chunks.append(remaining[:boundary].strip())
        remaining = remaining[boundary:].strip()
    if remaining:
        chunks.append(remaining)
    return chunks


def summarize(transcript: str) -> str:
    if not transcript:
        raise ValueError("Load a video's English transcript first.")
    chunks = split_transcript(transcript)
    partial_summaries = []
    for i, chunk in enumerate(chunks, start=1):
        partial_summaries.append(
            ask_local_model(
                "Summarize the following YouTube transcript section in clear, factual bullet points. "
                "Keep names, numbers, and key conclusions. Do not invent details.\n\n"
                f"TRANSCRIPT SECTION {i}/{len(chunks)}:\n{chunk}",
                max_tokens=350,
            )
        )
    if len(partial_summaries) == 1:
        return partial_summaries[0]
    combined = "\n\n".join(partial_summaries)
    return ask_local_model(
        "Combine these section summaries into one concise, coherent summary of the whole video. "
        "Remove repetition and preserve the important points. Do not add facts.\n\n"
        f"SECTION SUMMARIES:\n{combined}",
        max_tokens=700,
    )


def relevant_context(transcript: str, question: str, limit: int = 5) -> str:
    chunks = split_transcript(transcript, max_chars=2200)
    terms = set(re.findall(r"[a-zA-Z0-9]{3,}", question.lower()))
    scored = []
    for order, chunk in enumerate(chunks):
        words = set(re.findall(r"[a-zA-Z0-9]{3,}", chunk.lower()))
        score = len(terms & words)
        scored.append((score, -order, chunk))
    selected = sorted(scored, reverse=True)[:limit]
    selected.sort(key=lambda entry: -entry[1])
    return "\n\n".join(chunk for _, _, chunk in selected)


def answer_question(transcript: str, question: str) -> str:
    if not transcript:
        raise ValueError("Load a video's English transcript first.")
    if not (question or "").strip():
        raise ValueError("Type a question about the video.")
    context = relevant_context(transcript, question.strip())
    return ask_local_model(
        "Answer the user's question using only the video transcript context below. "
        "If the context does not contain the answer, say that the transcript does not provide it. "
        "Be direct and cite the nearby timestamp when available.\n\n"
        f"VIDEO CONTEXT:\n{context}\n\nQUESTION: {question.strip()}\nANSWER:",
        max_tokens=500,
    )


def load_video(url: str):
    try:
        transcript = fetch_transcript(url)
        word_count = len(transcript.split())
        return transcript, f"Transcript loaded ({word_count:,} words). You can summarize or ask a question."
    except Exception as exc:
        return "", f"Could not load transcript: {exc}"


def run_summary(transcript: str):
    try:
        return summarize(transcript), ""
    except Exception as exc:
        return "", str(exc)


def run_question(transcript: str, question: str):
    try:
        return answer_question(transcript, question), ""
    except Exception as exc:
        return "", str(exc)


with gr.Blocks(title="YouTube Video Summarizer & Q&A", theme=gr.themes.Soft()) as app:
    gr.Markdown("# YouTube Video Summarizer & Q&A\nRuns Qwen 2.5 7B locally through Ollama.")
    transcript_state = gr.State("")

    with gr.Row():
        video_url = gr.Textbox(
            label="YouTube video URL",
            placeholder="https://www.youtube.com/watch?v=...",
            scale=5,
        )
        load_button = gr.Button("Load captions", variant="primary", scale=1)
    status = gr.Markdown("Paste a video link and load its English captions.")

    with gr.Row():
        summarize_button = gr.Button("Summarize video", variant="primary")
    summary_output = gr.Markdown(label="Summary")

    gr.Markdown("## Ask about the video")
    question_input = gr.Textbox(label="Your question", placeholder="What are the main points?")
    question_button = gr.Button("Get answer")
    answer_output = gr.Markdown(label="Answer")
    action_status = gr.Markdown()

    load_button.click(load_video, inputs=video_url, outputs=[transcript_state, status])
    summarize_button.click(run_summary, inputs=transcript_state, outputs=[summary_output, action_status])
    question_button.click(
        run_question,
        inputs=[transcript_state, question_input],
        outputs=[answer_output, action_status],
    )


if __name__ == "__main__":
    app.queue(default_concurrency_limit=1).launch(share=True)
