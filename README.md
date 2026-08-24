# Policy Renewal Advisor

A working prototype of a **multi-agent insurance renewal decision system**.
Three agents evaluate a policyholder's renewal in parallel, their verdicts
converge on a decision node, and a **LangGraph conditional edge** routes the
renewal to one of three outcomes — all streamed live to a dark-mode dashboard
over Server-Sent Events.

> Everything runs on **mock data**. No real APIs, no external services, no LLM
> calls — the agents are deterministic rule engines so every run is explainable
> and repeatable.

---

## Stack

| Layer            | Choice                                             |
| ---------------- | -------------------------------------------------- |
| Orchestration    | **LangGraph** (parallel nodes + conditional edges) |
| Backend / API    | **FastAPI** + **SSE** (`sse-starlette`)            |
| Frontend         | **React + Vite + Tailwind** (dark dashboard)       |
| Data             | Seeded in-memory mock policies                      |
| Containerization | **Docker Compose** — `backend` + `frontend`        |

---

## Quick start

### Docker (whole thing, one command)

```bash
docker compose up --build
```

- Dashboard → **http://localhost:5173**
- API docs → **http://localhost:8000/docs**

nginx serves the built frontend and reverse-proxies `/api/*` to the backend
(with buffering disabled so SSE streams in real time).

### Local dev (two terminals)

```bash
# 1) backend
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000

# 2) frontend
cd frontend
npm install
npm run dev   # http://localhost:5173  (Vite proxies /api -> :8000)
```

---

## The agent graph

This is the part that matters. It is a **genuine graph**, not a linear chain:

- **History**, **Market**, and **Compliance** agents run as **three parallel
  nodes** fanned out from `START`.
- They converge on a **decision node** — LangGraph waits for all three (a
  barrier join) before it runs.
- The decision node computes a recommendation + confidence, then a
  **conditional edge** (`add_conditional_edges`) routes to exactly one of three
  terminal nodes.
- Every node appends an entry to a shared `trace` list (reduced with
  `operator.add` so parallel writes don't clobber each other) — this is the
  explainability trail shown in the UI.

```mermaid
graph LR
    START(( START ))
    H[History Agent<br/>claims + payments → trend]
    M[Market Agent<br/>premium vs. market → pricing]
    C[Compliance Agent<br/>regulatory rules → pass/flag]
    D{Decision Node<br/>aggregate + confidence}
    A1([auto_approve])
    A2([recommend_adjustment])
    A3([flag_for_human_review])
    END(( END ))

    START --> H
    START --> M
    START --> C
    H --> D
    M --> D
    C --> D
    D -->|compliance pass · fair · not worsening| A1
    D -->|mispriced premium| A2
    D -->|compliance flag OR worsening risk| A3
    A1 --> END
    A2 --> END
    A3 --> END
```

ASCII view of the same structure:

```
                 ┌───────────────┐
           ┌────>│ History Agent │────┐
           │     └───────────────┘    │
           │     ┌───────────────┐    │        ┌──> auto_approve ──────────┐
  START ───┼────>│ Market Agent  │────┼──> Decision ─(conditional)─┤       ├──> END
           │     └───────────────┘    │  (barrier join)  ├──> recommend_adjustment ──┤
           │     ┌───────────────┐    │        └──> flag_for_human_review ─┘
           └────>│Compliance Ag. │────┘
                 └───────────────┘
```

### Decision logic

| Condition (checked in order) | Outcome                     |
| ---------------------------- | --------------------------- |
| Compliance = `flag`          | `flag_for_human_review`     |
| Risk trend = `worsening`     | `flag_for_human_review`     |
| Premium `underpriced`/`overpriced` | `recommend_adjustment` |
| otherwise                    | `auto_approve`              |

---

## API

| Method | Endpoint                        | Purpose                                              |
| ------ | ------------------------------- | ---------------------------------------------------- |
| `GET`  | `/policies`                     | List mock policies for the selector                  |
| `GET`  | `/renewal/policy/{policy_id}`   | Full detail for one policy                           |
| `POST` | `/renewal/evaluate`             | Run the graph synchronously → final decision + trace |
| `GET`  | `/renewal/stream/{policy_id}`   | **SSE**: per-agent `queued → running → complete`, then the final result |

The SSE stream is driven by LangGraph's own `astream_events`, so the
`running`/`complete` states the dashboard shows reflect **real node execution**,
not a fake timer.

---

## Seed policies (crafted for variety)

| Policy     | Holder        | History    | Market       | Compliance | → Outcome                |
| ---------- | ------------- | ---------- | ------------ | ---------- | ------------------------ |
| `POL-1001` | Amelia Chen   | improving  | fair         | pass       | **auto_approve**         |
| `POL-1002` | Marcus Boone  | stable     | underpriced  | pass       | **recommend_adjustment** |
| `POL-1003` | Priya Nadar   | worsening  | fair         | pass       | **flag_for_human_review**|
| `POL-1004` | Devon Wright  | stable     | fair         | **flag**   | **flag_for_human_review**|
| `POL-1005` | Sofia R.      | improving  | overpriced   | pass       | **recommend_adjustment** |

---

## Project layout

```
insurance-renewal/
├── docker-compose.yml          # backend + frontend, one `up`
├── backend/
│   ├── Dockerfile
│   ├── requirements.txt
│   └── app/
│       ├── main.py             # FastAPI routes + SSE endpoint
│       ├── graph.py            # LangGraph: nodes, parallel + conditional edges
│       ├── agents.py           # History / Market / Compliance rule engines
│       ├── state.py            # shared graph state + trace reducer
│       └── data.py             # seeded mock policies + market-rate table
└── frontend/
    ├── Dockerfile              # multi-stage: vite build → nginx
    ├── nginx.conf              # serves SPA + proxies /api (SSE-safe)
    └── src/
        ├── App.jsx             # dashboard shell + run orchestration
        ├── api.js              # fetch + EventSource wiring
        └── components/         # PolicyCard, AgentStatusPanel, ResultPanel
```

Small on purpose — every file is meant to be explainable end to end.
