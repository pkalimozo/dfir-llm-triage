# DFAnalyzer

A local, LLM-assisted triage tool for DFIR text artifacts, with a focus on volatile data analysis (process listings, network connections, logon sessions, and similar output). It runs language models **locally through [Ollama](https://ollama.com)** and provides a [Gradio](https://www.gradio.app) web interface, so artifact contents are sent only to your own machine, not to a cloud AI service.

> **Output is a lead, not a finding.** Language models can miss malicious activity, flag benign activity, and state invented details with confidence. Always verify against the original data before reporting or acting on anything.

## Features

- Upload a text artifact and ask a question, or use the default "summarize suspicious activity" prompt.
- Choose between three local models from a dropdown (see [Models](#models)).
- Streamed responses, with the model name shown on every result.
- Checks that Ollama is running and that the selected model is installed, and shows the exact `ollama pull` command if it isn't.
- Hides `<think>...</think>` reasoning blocks emitted by some models.
- Runs fully offline once models are downloaded.

## Where it fits in a DFIR workflow

1. **Collect** volatile data with your established, forensically sound tools and procedures.
2. **Export** the results as text files.
3. **Triage** the text files in DFAnalyzer on a **separate analysis workstation**.
4. **Verify** every lead against the original data.

DFAnalyzer does **not** collect data. Do not install or run it on a live suspect system, because doing so alters volatile state and can overwrite evidence.

Suitable inputs include `ps` / `tasklist` output, `netstat` / `ss` output, `who` / `query user` output, loaded module lists, ARP/DNS caches, and text exports from tools such as Volatility. Binary artifacts (memory images, disk images, `.evtx`, packet captures) must be converted to text first.

## Requirements

- Python 3.10 or newer
- [Ollama](https://ollama.com/download), installed and running
- Enough RAM or VRAM for the model you choose (the models below range from roughly 5 GB to 10 GB on disk)

## Installation

```bash
git clone https://github.com/YOUR-USERNAME/dfanalyzer.git
cd dfanalyzer

# Debian/Ubuntu: make sure venv and pip are available
sudo apt install python3-venv python3-pip

python3 -m venv .venv
source .venv/bin/activate        # Windows (PowerShell): .venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

## Models

Pull the models you want to use:

```bash
ollama pull gemma4:e4b
ollama pull axonvertex/Foundation-Sec-8B-Reasoning-Q8_0-GGUF:Q8_0_24K
ollama pull qwen3:8b
```

| UI label | Ollama tag | Notes |
|---|---|---|
| Gemma 4 (E4B) | `gemma4:e4b` | General-purpose model (about 10 GB). |
| Foundation-Sec-8B Reasoning (security) | `axonvertex/Foundation-Sec-8B-Reasoning-Q8_0-GGUF:Q8_0_24K` | Cybersecurity-focused reasoning model from Cisco's Foundation AI team (about 8.5 GB). This is a **community repackage** hosted on Ollama; compare it against the official `fdtn-ai/Foundation-Sec-8B-Reasoning-Q8_0-GGUF` release on Hugging Face if provenance matters to you. |
| Qwen3 (8B) | `qwen3:8b` | General-purpose reasoning model (about 5 GB). |

The label-to-tag mapping is the `MODELS` dictionary at the top of `app.py`. Edit it to change models or sizes. Reasoning models are slower because they generate a reasoning trace before the answer.

## Configuration (optional)

Create a `.env` file in the project folder (it is git-ignored):

```
OLLAMA_HOST=http://localhost:11434
OLLAMA_MODEL=llama3.2:latest
```

`OLLAMA_HOST` is used by both the CLI and the web app. `OLLAMA_MODEL` is the default model for `main.py`; the web app uses the model picked in the dropdown.

## Usage

**Web interface**

```bash
python app.py
```

Open http://127.0.0.1:7860, choose a model, upload a text artifact, optionally type a question, and click **Analyze**.

Example questions:

- "List processes running from temporary or user-writable directories."
- "Identify network connections to external addresses and the owning processes."
- "Flag any parent-child process relationships that look unusual."

**Command line (health check)**

```bash
python main.py
```

Confirms that the Ollama server is reachable.

## Project structure

```
dfanalyzer/
├── main.py            # Config (.env), Ollama health check, client setup, CLI entry point
├── app.py             # Gradio web interface with model picker
├── requirements.txt   # Python dependencies
├── .gitignore
└── README.md
```

## Security recommendations

- Keep Gradio bound to `127.0.0.1` (the default in `app.py`) unless others need access.
- For team access, use a private network such as Tailscale, or a reverse proxy with TLS, and enable authentication:
  ```python
  demo.launch(server_name="0.0.0.0", server_port=7860, auth=("analyst", "use-a-strong-password"))
  ```
  Read credentials from `.env` instead of hardcoding them, and treat Gradio's basic auth as simple password protection, not full access control.
- **Never** use `share=True` with real case data. It relays traffic through a public third-party link.
- **Never** expose Ollama's port (11434) beyond localhost. It has no authentication.
- Telemetry is disabled in `app.py` (`GRADIO_ANALYTICS_ENABLED=False`).
- Gradio stores uploaded files in a temporary folder. Restrict and clean up that location if evidence is sensitive.
- Work on copies of evidence files, keep your normal chain-of-custody records, and never commit real evidence or case data to this repository.

## Limitations

- **Input is truncated.** Only the first 8,000 characters of a file are sent to the model (`MAX_CHARS` in `app.py`). Anything after that is never analyzed, so a clean-looking summary does not mean the whole file is clean.
- **Models can be wrong and are not deterministic.** The same input can produce different answers on different runs.
- **Text only, one file at a time.** There is no correlation across files and no timeline building.
- **No evidence-handling features.** No hashing, audit log, chain-of-custody tracking, or exportable reports yet.
- **Prompt injection risk.** Artifacts can contain attacker-controlled text (file names, command lines, log messages) that may try to manipulate the model's output.
- **Not a validated forensic instrument.** Treat it as a triage aid. Speed and quality depend on your hardware and the chosen model.

## Roadmap

- Line-aware chunking with overlap and a merge step for large files
- SHA-256 hashing of inputs and a UTC audit log (model, prompt, timestamps)
- Report export (JSON / Markdown)
- Format-aware parsers (netstat, ps, Volatility) and rule-based pre-checks
- Multi-file analysis and timelines

## Demo on Google Colab

For demonstrations with **dummy data only**, the app can run on a Colab GPU runtime with Ollama installed in the notebook and `demo.launch(share=True)`. Colab runs on Google's cloud and `share=True` creates a public link, so do not upload real evidence there.

## Disclaimer

This tool is provided as-is, without warranty, to assist trained analysts. It does not replace analyst judgment or established forensic methods.

## License

Released under the [MIT License](LICENSE). Change "MIT" to match what you chose.

The language models this tool can use are **not** covered by this license. Each model has its own license and terms of use, so review them before using or redistributing them.
