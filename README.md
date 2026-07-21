# WooSupport Copilot

An AI-powered triage tool for WooCommerce support tickets. Paste in a raw customer message, get back a classification, a diagnostic checklist, and a draft reply — all grounded in a curated WooCommerce knowledge base instead of the model just guessing.

![Python](https://img.shields.io/badge/python-3.10+-blue)
![React](https://img.shields.io/badge/react-18-61dafb)
![License](https://img.shields.io/badge/license-MIT-lightgrey)

## Why I built this

I went through a bunch of WooCommerce support forum threads — the real ones, where people are writing in at 2am because their checkout is broken and they're losing sales. A few things stood out pretty quickly:

- Most tickets cluster into a handful of categories — Stripe/PayPal errors, checkout page issues, shipping config gaps, missing order emails, and stuff breaking after a theme or plugin update.
- Agents end up asking the same diagnostic questions over and over ("what's your PHP version," "cleared your cache?") but have to dig them up or retype them every time.
- Tone matters just as much as being correct. Someone whose store just went down doesn't want a doc link thrown at them — they want to feel like someone's actually looking at their problem first.

So this tool takes a raw message, pulls the most relevant context from a small hand-curated knowledge base (15 common issue types, each with symptoms, diagnostics, and doc links), and has an LLM turn that into three things:

1. **Classification** — category, subcategory, severity, confidence
2. **Diagnostics** — a step-by-step checklist tailored to what the customer actually described
3. **Draft response** — a warm first reply that's ready to send or tweak

The knowledge base isn't scraped from anywhere — I wrote it based on real forum threads and WooCommerce docs, structured the way a support agent actually thinks through a problem: what's the customer describing → what do I check first → what's the likely fix.

## Screenshots

![alt text](image.png)
![alt text](image-1.png)
![alt text](image-2.png)

## Architecture

```
┌─────────────────┐     ┌─────────────────────┐     ┌────────────────────┐
│  React Frontend │────▶│   FastAPI Backend    │────▶│   LLM Provider     │
│  (Vite)         │     │                      │     │   Ollama (local)  │
└─────────────────┘     │  ┌────────────────┐  │     │   — or —          │
                         │  │  RAG Engine     │  │     │   Anthropic (cloud)│
                         │  │  (ChromaDB +    │  │     └────────────────────┘
                         │  │  MiniLM-L6)     │  │
                         │  └───────┬────────┘  │
                         │          │           │
                         │  ┌───────▼────────┐  │
                         │  │  WooCommerce    │  │
                         │  │  Knowledge Base │  │
                         │  │  (15 issues,    │  │
                         │  │   curated)      │  │
                         │  └────────────────┘  │
                         └──────────────────────┘
```

- Retrieval runs on `all-MiniLM-L6-v2` embeddings + ChromaDB — the KB gets embedded once on first run, then it's just cosine similarity search per message.
- Works with either a local Ollama model (free, no API key) or the Anthropic API if you want better output quality and have billing set up.
- The LLM is prompted to return structured JSON (classification / diagnostics / draft) so the frontend can render it as actual UI instead of a wall of text.

## Tech stack

| Layer     | Technology                          |
|-----------|--------------------------------------|
| Frontend  | React 18, Vite                       |
| Backend   | Python, FastAPI                      |
| RAG       | ChromaDB, sentence-transformers      |
| LLM       | Ollama (local) or Anthropic (cloud)  |
| Embedding | all-MiniLM-L6-v2                     |

## Quick start

### Prerequisites

- Python 3.10+
- Node.js 18+
- [Ollama](https://ollama.com) installed (for local inference) — or an Anthropic API key if you'd rather use Claude

### 1. Clone and set up the backend

```bash
git clone https://github.com/stryverr/woo-support-copilot.git
cd woo-support-copilot

# optional but recommended
python -m venv venv
source venv/bin/activate      # Windows: venv\Scripts\activate

pip install -r requirements.txt
cp .env.example .env
```

> If you're on Windows with an NVIDIA GPU and hit a `torch` DLL error later on, grab the CPU-only build instead — see Troubleshooting below.

### 2. Pull an Ollama model

```bash
ollama pull llama3.1:8b
```

If you're on a laptop with a smaller GPU (6GB VRAM or less), `llama3.1:8b` will spill part of the model onto CPU and run noticeably slower. `llama3.2:3b` fits fully on GPU and is a lot snappier, at a small cost to output quality:

```bash
ollama pull llama3.2:3b
```
(then set `OLLAMA_MODEL=llama3.2:3b` in `.env`)

### 3. Start the backend

```bash
python server.py
```
Runs at `http://localhost:8000`. The knowledge base gets embedded into ChromaDB automatically the first time it starts.

### 4. Start the frontend

```bash
cd frontend
npm install
npm run dev
```
Opens at `http://localhost:5173`.

### 5. Try it

Paste in a message, or click one of the sample ones, and hit **Analyze Message**. It'll classify the issue, give you a diagnostic path, and draft a reply.

## Using Anthropic instead of Ollama

If you've got an API key with billing set up, switch to Claude for better output:

```bash
LLM_PROVIDER=anthropic
ANTHROPIC_API_KEY=sk-ant-your-key-here
ANTHROPIC_MODEL=claude-sonnet-4-6
```

The health badge in the top-right of the UI shows which provider and model are currently active.

## Sample test messages

`sample_messages.json` has 10 curated messages with expected classification/severity, covering the most common scenarios:

| # | Scenario                            | Expected Category        | Severity |
|---|--------------------------------------|---------------------------|----------|
| 1 | Stripe payment failures              | Payment Gateway           | Critical |
| 2 | Empty shop page                      | Product Management        | High     |
| 3 | Order emails not sending             | Email Notifications       | High     |
| 4 | White screen after theme update      | Theme / Plugin Conflict   | High     |
| 5 | UK shipping not showing              | Shipping                  | High     |
| 6 | Variable product dropdown missing    | Product Management        | Medium   |
| 7 | Coupon code invalid                  | Checkout                  | Medium   |
| 8 | Slow store performance               | Performance                | Medium   |
| 9 | SSL "not secure" warning             | Security / SSL             | High     |
| 10| REST API authentication failure      | REST API / Integration    | Medium   |

## Knowledge base

`knowledge/woocommerce_kb.json` covers 15 issue types across:

Payment Gateway · Checkout · Shipping · Email Notifications · Theme/Plugin Conflict · Product Management · Cart · Performance · Security/SSL · REST API/Integration · Account/Login · Tax Configuration

Each entry has real customer phrasing (how people actually describe the problem, not textbook language), a diagnostic path with exact WooCommerce admin menu paths, and links to official docs.

## Troubleshooting (Windows)

A few things that tripped me up while building this — leaving them here in case they save someone else the same afternoon:

**`ollama` not recognized in the terminal after installing**
PATH doesn't update in terminals that were already open. Close it and open a fresh one (or fully restart VS Code if you're using its built-in terminal).

**"Not enough space on disk" while pulling a model**
Ollama stores models on `C:` by default. Point it somewhere else:
```powershell
[Environment]::SetEnvironmentVariable("OLLAMA_MODELS", "D:\OllamaModels", "User")
```
then open a new terminal and pull again.

**`torch` throws `WinError 127` / can't find `c10_cuda.dll`**
A CUDA build of PyTorch got installed but doesn't match your driver setup. This project only needs `sentence-transformers` for embeddings, so the CPU build is fine:
```powershell
pip uninstall torch torchvision torchaudio -y
pip install torch --index-url https://download.pytorch.org/whl/cpu --no-cache-dir
```
If it still happens after reinstalling, the old CUDA `.dll` files are probably still sitting in `site-packages/torch/lib` — delete the whole `torch` folder and reinstall clean.

**Frontend errors with `ECONNREFUSED ::1:8000` even though the backend's running**
Windows resolving `localhost` to IPv6 (`::1`) while the backend only listens on IPv4. Fix it in `frontend/vite.config.js` — swap `localhost` for `127.0.0.1` in the proxy config:
```js
proxy: {
  "/api": "http://127.0.0.1:8000",
  "/health": "http://127.0.0.1:8000",
},
```

**Requests randomly 500 or take forever**
Usually a low-VRAM GPU situation — `ollama ps` will show the model split across CPU/GPU. Under extra load (screen recording, running on battery, other apps competing for GPU) it can push past the client timeout. Keep the laptop plugged in, close anything GPU-heavy while testing, or drop down to `llama3.2:3b` if it keeps happening.

## Ideas for later

- Eval script that runs `sample_messages.json` through the pipeline and checks predicted vs. expected category/severity
- Stream the response instead of waiting for the full JSON blob
- Thumbs up/down on drafts to start tracking real accuracy over time

## License

MIT