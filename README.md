# Advantage AI Solutions — Public Service API

Live: **[advantage-ai-solutions-api.vercel.app](https://advantage-ai-solutions-api.vercel.app)** · Docs: [`/docs`](https://advantage-ai-solutions-api.vercel.app/docs)

A small FastAPI service that answers visitor questions about [Advantage AI Solutions](https://advantageaisolutions.pro). Each answer comes with source links. Answers come from a reviewed knowledge file (`src/knowledge.json`) through keyword retrieval. No generative model sits on the public path, so the service can't make up prices, guarantees or bookings.

## Endpoints

| Method | Path | What it does |
| --- | --- | --- |
| `POST` | `/chat` | Returns a source-linked answer to a question (3–1,000 characters) |
| `GET` | `/services` | Returns the exact knowledge the answers come from |
| `GET` | `/health` | Returns live status and the date the knowledge was reviewed |
| `GET` | `/` | Demo page for the assistant |

## Design choices

- **Grounded by default.** Retrieval ranks topics by keyword overlap. Scope and pricing questions always surface the published limits first. Unsupported questions get pointed to a Systems Evaluation instead of a guess.
- **Defensive HTTP.** Request bodies are size-capped, CORS is limited to the company domain, and responses carry strict security headers (CSP, `X-Frame-Options`, no-store caching).
- **Gated preview (`/preview/*`).** These routes need a bearer token and are switched off in production. They cover:
  - an optional OpenAI-grounded rewrite of the retrieved answer
  - consent-based lead qualification with a HubSpot sandbox write
  - a Calendly webhook, checked with an HMAC signature, that sends a Resend email notification

## Run locally

```bash
cd src
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
uvicorn main:app --reload
```

Open `http://127.0.0.1:8000`. The public endpoints need no configuration. The preview routes read the variables listed in `.env.example`.

## Deploy

Deployed on Vercel with `src/` as the project root (`framework: fastapi`).

Built by [Ricardo Chong](https://github.com/Rickycastro1940).
