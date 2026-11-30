#!/usr/bin/env python3
"""DFIR tool: connect to a local Ollama model via its OpenAI-compatible API."""
import os
import sys

import requests
from dotenv import load_dotenv
from openai import OpenAI

load_dotenv() 

OLLAMA_HOST = os.getenv("OLLAMA_HOST", "http://localhost:11434")
#MODEL = os.getenv("OLLAMA_MODEL", "llama3.2:latest")
MODEL = os.getenv("OLLAMA_MODEL", "qwen3:8b")

client = OpenAI(api_key="ollama", base_url=f"{OLLAMA_HOST}/v1")  # key is ignored by Ollama


def check_ollama() -> bool:
    """Return True if the Ollama server is reachable."""
    try:
        r = requests.get(OLLAMA_HOST, timeout=5)
        return r.ok  # server replies "Ollama is running"
    except requests.RequestException as e:
        print(f"Cannot reach Ollama at {OLLAMA_HOST}: {e}")
        return False


def ask(prompt: str) -> str:
    response = client.chat.completions.create(
        model=MODEL,
        messages=[{"role": "user", "content": prompt}],
    )
    return response.choices[0].message.content


def main() -> int:
    if not check_ollama():
        print("Start the server with `ollama serve` and try again.")
        return 1
    #print(ask("In one sentence, what is DFIR?"))
    return 0


if __name__ == "__main__":
    sys.exit(main())