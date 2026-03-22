# 🏦 Armenian Bank Voice AI Support Agent

Հայկական բանկերի ձայնային AI օգնական՝ կառուցված LiveKit open-source framework-ի վրա։

---

## 🏗️ Architecture & Design Decisions

### Pipeline

```
User Voice
    │
    ▼
[LiveKit Room]  ◄──── WebRTC (Cloudflare Tunnel / ngrok)
    │
    ▼
[Silero VAD]        ← Voice Activity Detection
    │
    ▼
[Deepgram STT]      ← Speech-to-Text (nova-2-general, en-US)
    │
    ▼
[BankLLM / Gemini]  ← Custom LLM plugin (gemini-2.5-flash-lite)
    │
    ▼
[Deepgram TTS]      ← Text-to-Speech (aura-asteria-en)
    │
    ▼
User hears answer
```

### Component Decisions

| Component | Choice | Why |
|-----------|--------|-----|
| **Framework** | LiveKit Agents 1.5 (open-source) | Required by task; handles WebRTC, audio pipeline, VAD orchestration |
| **VAD** | Silero VAD | Best open-source VAD, accurate, runs locally |
| **STT** | Deepgram `nova-2-general` | Low latency, reliable, multilingual support |
| **LLM** | Google Gemini `gemini-2.5-flash-lite` | Fast, free tier available, large context window |
| **TTS** | Deepgram `aura-asteria-en` | Low latency streaming TTS |
| **Retrieval** | Full-context injection (no vector DB) | All scraped data fits in context; simpler, no retrieval misses |
| **Scraping** | BeautifulSoup + requests + fallback data | Lightweight; fallback ensures agent works even if sites block scraping |

### Why Full-Context Instead of RAG?

The scraped bank data from 3 banks × 3 categories fits well within Gemini's context window. Injecting everything directly into the system prompt means:
- No embedding model needed
- No vector DB to maintain  
- No retrieval misses
- Easier to debug and iterate

### Scalability

To add a new bank, add 3 lines to `BANK_SOURCES` in `Scraper.py`:
```python
("NewBank", "credit",  "https://newbank.am/hy/loans"),
("NewBank", "deposit", "https://newbank.am/hy/deposits"),
("NewBank", "branch",  "https://newbank.am/hy/branches"),
```

---

## 🚀 Setup Instructions

### Prerequisites

- Python 3.10+
- Docker
- API keys for **Deepgram** and **Google Gemini**

### Step 1 — Clone & Install

```bash
git clone https://github.com/YOUR_USERNAME/armenian-bank-agent.git
cd armenian-bank-agent

python -m venv venv
source venv/bin/activate   # Windows: venv\Scripts\activate

pip install -r Requirements.txt
```

### Step 2 — Run LiveKit Server (Docker)

```bash
sudo docker run --rm \
  -p 7880:7880 \
  -p 7881:7881 \
  -p 7882:7882/udp \
  -e LIVEKIT_KEYS="devkey: secret1234567890abcdef1234" \
  livekit/livekit-server \
  --dev \
  --bind 0.0.0.0
```

### Step 3 — Configure Environment Variables

```bash
cp env.example .env
```

Edit `.env`:
```env
LIVEKIT_URL=ws://localhost:7880
LIVEKIT_API_KEY=devkey
LIVEKIT_API_SECRET=secret1234567890abcdef1234

GEMINI_API_KEY=your_gemini_api_key
DEEPGRAM_API_KEY=your_deepgram_api_key
```

Get your keys:
- Gemini: https://aistudio.google.com/app/apikey (free tier)
- Deepgram: https://console.deepgram.com (free $200 credit)

### Step 4 — Expose LiveKit via Cloudflare Tunnel

```bash
# Download cloudflared
wget https://github.com/cloudflare/cloudflared/releases/latest/download/cloudflared-linux-amd64 -O cloudflared
chmod +x cloudflared

# Start tunnel
./cloudflared tunnel --url http://localhost:7880
# Note the URL: https://xxxx.trycloudflare.com
```

### Step 5 — Run the Agent

```bash
LIVEKIT_URL=ws://localhost:7880 \
LIVEKIT_API_KEY=devkey \
LIVEKIT_API_SECRET=secret1234567890abcdef1234 \
python Agent.py dev
```

### Step 6 — Connect a Client

1. Go to https://agents-playground.livekit.io
2. Click **Manual** tab
3. Generate a token:
```bash
python -c "
from livekit.api import AccessToken, VideoGrants
token = AccessToken(api_key='devkey', api_secret='secret1234567890abcdef1234') \
    .with_identity('user') \
    .with_grants(VideoGrants(room_join=True, room='test-room')) \
    .to_jwt()
print('TOKEN:', token)
"
```
4. Enter:
   - **URL**: `wss://xxxx.trycloudflare.com`
   - **Token**: copied token
5. Click **Connect** and speak in English

---

## 📁 Project Structure

```
armenian-bank-agent/
├── Agent.py          # Main LiveKit agent entrypoint
├── Bank_LLM.py       # Custom LLM plugin (Google Gemini)
├── Scraper.py        # Bank website scraper with fallback data
├── Requirements.txt  # Python dependencies
├── env.example       # Environment variable template
└── README.md         # This file
```

---

## 🛡️ Guardrails

The agent strictly refuses to answer questions outside of:
- ✅ Վarkeqner (Credits / Loans)
- ✅ Avandner (Deposits)
- ✅ Mashnachyugher (Branch locations)

---

## 💰 Estimated API Costs

| Service | Usage | Est. Cost |
|---------|-------|-----------|
| Deepgram STT | ~100 min | ~$0.45 |
| Deepgram TTS | ~50K chars | ~$0.50 |
| Gemini 2.5 Flash Lite | ~200 requests | ~$0.05 |
| **Total** | | **~$1.00** |
