# Decode — JD Bias Decoder

Paste a job description. See the bias. Know what you actually qualify for.

Built for underrepresented tech candidates who've been filtered out by language, not ability.

---

## Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                        FRONTEND (Next.js)                       │
│                                                                 │
│  ┌─────────────────────┐        ┌──────────────────────────┐   │
│  │     Input Panel      │        │      Results Panel        │   │
│  │  - JD textarea       │        │  - Radar chart (recharts) │   │
│  │  - Company name      │  ────▶ │  - Overall score 0–100   │   │
│  │  - Demo Mode button  │        │  - "You actually qualify" │   │
│  │  - Submit            │        │  - Egregious signal       │   │
│  └─────────────────────┘        │  - Positive signals       │   │
│                                  └──────────────────────────┘   │
└────────────────────────────┬────────────────────────────────────┘
                             │  POST /api/analyze
                             │  { jd_text, company_name }
                             ▼
┌─────────────────────────────────────────────────────────────────┐
│                       BACKEND (FastAPI)                         │
│                                                                 │
│  ┌──────────────────────────────────────────────────────────┐  │
│  │                    /analyze endpoint                      │  │
│  │                                                           │  │
│  │   Receives JD text → spawns TWO parallel pipelines:      │  │
│  │                                                           │  │
│  │   Pipeline A (Rule-Based)    Pipeline B (Claude API)      │  │
│  │   ┌──────────────────┐      ┌──────────────────────┐     │  │
│  │   │ Keyword matcher  │      │ claude-sonnet-4-...   │     │  │
│  │   │                  │      │                       │     │  │
│  │   │ 5 categories:    │      │ Structured JSON out:  │     │  │
│  │   │ - credential     │      │ - category scores     │     │  │
│  │   │   inflation      │      │ - you_qualify reframe │     │  │
│  │   │ - exclusionary   │      │ - egregious signal    │     │  │
│  │   │   language       │      │ - positive signals    │     │  │
│  │   │ - socioeconomic  │      │ - confidence 0–1      │     │  │
│  │   │   gatekeeping    │      └──────────┬───────────┘     │  │
│  │   │ - gendered lang  │                 │                  │  │
│  │   │ - hidden quals   │                 │                  │  │
│  │   └──────────┬───────┘                 │                  │  │
│  │              │                         │                  │  │
│  │              └────────────┬────────────┘                  │  │
│  │                           ▼                               │  │
│  │                ┌─────────────────────┐                    │  │
│  │                │   Score Merger       │                    │  │
│  │                │                     │                    │  │
│  │                │  rule_weight = 0.40  │                    │  │
│  │                │  llm_weight  = 0.60  │                    │  │
│  │                │                     │                    │  │
│  │                │  Per category:       │                    │  │
│  │                │  merged = rule*0.4 + │                    │  │
│  │                │          llm*0.6     │                    │  │
│  │                │                     │                    │  │
│  │                │  Overall = weighted  │                    │  │
│  │                │  avg of 5 categories │                    │  │
│  │                │  scaled to 0–100     │                    │  │
│  │                └──────────┬──────────┘                    │  │
│  └─────────────────────────┬─┴──────────────────────────────┘  │
└────────────────────────────┼────────────────────────────────────┘
                             │
                             ▼  AnalysisResult JSON
        {
          overall_bias_score: 0–100,
          category_scores: { ..., score, rule_score, llm_score, signals },
          you_actually_qualify: "...",
          most_egregious_signal: "...",
          positive_signals: [...],
          pipeline_weights: { rule_based: 0.4, llm: 0.6 }
        }
```

## Bias Categories

| Category | What it catches |
|---|---|
| **Credential Inflation** | rockstar/ninja language, GPA requirements, top-tier university, employment gap penalization |
| **Exclusionary Language** | aggressive/dominant/relentless framing, high-pressure culture signals |
| **Socioeconomic Gatekeeping** | no visa sponsorship, relocation required, unpaid experience, elite school preference |
| **Gendered Language** | masculine-coded words from research literature (Gaucher et al., 2011) |
| **Hidden Qualifiers** | requirements that are actually nice-to-haves framed as must-haves |

## Stack

- **Frontend**: Next.js 15, Tailwind CSS, Recharts
- **Backend**: FastAPI, Python 3.11+
- **LLM**: Claude API (`claude-sonnet-4-20250514`)
- **Deploy**: Vercel (frontend) + Render (backend)

## Local Development

```bash
# Frontend
npm install
cp .env.local.example .env.local
npm run dev

# Backend
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env    # add ANTHROPIC_API_KEY
uvicorn main:app --reload
```
