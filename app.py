#!/usr/bin/env python3
"""Gradio UI for the DFIR analyzer with a local model picker."""
import os
os.environ["GRADIO_ANALYTICS_ENABLED"] = "False"  # must be set before importing gradio

import re
from pathlib import Path

import gradio as gr
import requests

from main import OLLAMA_HOST, check_ollama, client

MAX_CHARS = 8000

# Label shown in the UI -> exact Ollama model tag. Edit tags here to change models.
MODELS = {
    "Gemma 4 (E4B)": "gemma4:e4b",
    "Foundation-Sec-8B Reasoning (security)": "axonvertex/Foundation-Sec-8B-Reasoning-Q8_0-GGUF:Q8_0_24K",
    "Qwen3 (8B)": "qwen3:8b",
}
DEFAULT_MODEL = "Gemma 4 (E4B)"

SYSTEM_PROMPT = (
    "You are a DFIR assistant. Analyze the provided artifact, point out "
    "suspicious activity, and cite the specific lines that support each point. "
    "If you are unsure, say so."
)

THINK_DONE = re.compile(r"<think>.*?</think>\s*", re.DOTALL)


def _norm(tag: str) -> str:
    tag = tag.lower()
    return tag if ":" in tag else tag + ":latest"


def installed_models() -> set[str]:
    try:
        r = requests.get(f"{OLLAMA_HOST}/api/tags", timeout=5)
        r.raise_for_status()
        return {_norm(m["name"]) for m in r.json().get("models", [])}
    except requests.RequestException:
        return set()


def model_status(label: str) -> str:
    tag = MODELS[label]
    if _norm(tag) in installed_models():
        return f"✅ `{tag}` is installed."
    return f"⚠️ `{tag}` is not installed. Run: `ollama pull {tag}`"


def clean_reasoning(raw: str) -> str:
    """Hide <think>...</think> blocks that some models (e.g. Qwen3) emit."""
    text = THINK_DONE.sub("", raw)
    if "<think>" in text:  # block still open while streaming
        text = text.split("<think>")[0] + "*(model is reasoning...)*"
    return text


def analyze(model_label, file_path, question):
    tag = MODELS[model_label]

    if not check_ollama():
        yield "Ollama is not reachable. Start it with `ollama serve`."
        return
    if _norm(tag) not in installed_models():
        yield f"Model `{tag}` is not installed. Run:\n\n```\nollama pull {tag}\n```"
        return

    user_content = question or "Summarize any suspicious activity."
    if file_path:
        text = Path(file_path).read_text(errors="replace")[:MAX_CHARS]
        user_content += f"\n\n--- ARTIFACT ---\n{text}"

    header = f"*Model: `{tag}`*\n\n"
    yield header + "*Loading model and analyzing...*"

    try:
        stream = client.chat.completions.create(
            model=tag,
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": user_content},
            ],
            stream=True,
        )
        raw = ""
        for chunk in stream:
            raw += chunk.choices[0].delta.content or ""
            yield header + clean_reasoning(raw)
    except Exception as e:
        yield header + f"Analysis stopped: {e}"


with gr.Blocks(title="DFIR Analyzer") as demo:
    gr.Markdown("# DFIR Analyzer\nLocal analysis with Ollama. Verify all findings.")
    model_dd = gr.Dropdown(choices=list(MODELS), value=DEFAULT_MODEL, label="Model")
    status = gr.Markdown()
    file_in = gr.File(label="Log / artifact (text)", type="filepath")
    question = gr.Textbox(label="Question (optional)", lines=2)
    run = gr.Button("Analyze", variant="primary")
    result = gr.Markdown()

    model_dd.change(model_status, inputs=model_dd, outputs=status)
    demo.load(model_status, inputs=model_dd, outputs=status)
    run.click(analyze, inputs=[model_dd, file_in, question], outputs=result)

if __name__ == "__main__":
    demo.launch(server_name="127.0.0.1", server_port=7860)