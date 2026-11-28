# Technical report — TrustRoom, Make Apertus Great

- **Challenge partner:** ti&m
- **Challenge:** "TrustRoom", the customer's own AI space in e-banking
- **Event:** On-site Zurich
- **Team:** Make Apertus Great — Maxim Gusev, Pascal Bärtschi, Aysegül Barlas, Güneş Aydın, Wilke Grosche
- **Demo:** https://youtu.be/OUUUBzDCJ2I

## 1. Summary

Bank customers who want help with their finances paste statements, bills and
other sensitive information into public chatbots. This is a privacy nightmare
and gives these service providers access to information they should never see.
The TrustRoom is a page inside the e-banking where the customer asks the Swiss
sovereign Apertus about their own accounts, bookings, cards, loans and
documents. It opens on a board of tiles that Apertus chose from the customer's
bookings, and a chat beside it answers questions, edits the board, reads
documents, proposes payments and pins tiles to the e-banking dashboard.

A customer can only bring their finances here if the TrustRoom keeps three
promises, and the rest of this report shows how each is kept and measured:

1. **The data stays in the bank.** No customer data leaves the bank's own
   services except the prompts sent to Apertus and the web searches the
   customer allows one by one. In the target setup the bank serves Apertus
   itself, and with web search off nothing leaves at all.
2. **Every figure comes from the bank's books.** Apertus never writes a
   figure: it chooses what to compute, the server computes every sum and date
   from the banking API, and a check compares every number in an answer with
   the data behind it.
3. **Nothing happens without the customer.** Apertus reads; payments, standing
   orders, dashboard widgets and web searches run only after the customer
   clicks Allow.

## 2. Architecture

The TrustRoom adds no new place for the customer's data to live: it sits
inside the e-banking, reads the bank's own API with the customer's own token,
and keeps only what that API has no place for.

- `src/frontend`: React and TypeScript with plain CSS in the e-banking's design
  tokens. The e-banking loads it in an iframe, in its 440 px side panel (chat)
  and on its `/trustroom` page (board and chat). It takes the customer's token
  from the host and builds no login of its own.
- `src/backend`: FastAPI, async throughout, Postgres 17 through SQLAlchemy 2.0.
  Each feature in `app/features/` has a controller, a service and a
  repository. Every model call goes through one client
  (`app/clients/apertus.py`), every bank read through `app/clients/banking.py`
  with the customer's own token.
- From `starter/`, unchanged: the e-banking, the banking API and the OCR
  service. SearXNG, self-hosted, for optional web search.

### One chat turn

1. The guardrail check classifies the message (below).
2. If `LLM_NAME_THINKING` is set, the thinking model writes a plan (section 3).
3. The tool decision returns schema-bound JSON. The model sees only the tools
   of this turn.
4. The tools run on the server: thin reads of the banking API through the
   `ledger`, and analysis tools on top of it (spending by category, tag or
   severity, period comparisons, recurring payments and price rises, balance
   changes, unusual payments, tax-return figures, forecasts with scenarios).
   Each result with a sum carries one server sentence with the total.
5. Apertus writes the answer. An answer built on tool results is held back
   until the figure check has run, with one correction round if it fails.
   Answers without tool results stream over SSE.
6. The answer stores its provenance (model, latency, tool calls, sources,
   checks). The page shows it under the answer and lets the customer tap a
   figure to see its bookings or document page.

Beside the chat: document upload with OCR and a description by Apertus (kind,
summary, key fields quoted word for word); profile notes the chat proposes and
the customer confirms, edits and deletes; categories, personal tags and
severity for every spending booking, computed in the background, with a tab
where the customer settles the uncertain ones; a "Needs attention" box for
unpaid invoices and unusual payments; payments and standing orders that run
only after Allow; charts that Apertus fills from a catalogue of components;
tiles pinned to the e-banking dashboard as the bank's declarative widgets;
German voice input; and web search after the customer allows each query.

### Boards and data flow

The `tiles` feature has sixteen templates. A tile is a template name plus
arguments, and the server computes its figures from the banking API on every
read. `boards` stores boards, tiles and plans and gives the chat tools to
change the open board. `board_plans` computes signals from the customer's data
("a regular income has not arrived", "a mortgage tranche runs out in March"),
and Apertus chooses the question, the tiles and their titles.

What goes where at runtime, the first promise in detail:

- The token, bookings and documents go from the e-banking to the banking API
  and our backend. We store boards (template and arguments), plans with
  provenance, conversations, tool calls, profile notes, document text and
  categories by booking id. We store no balance and no booking.
- Prompts with signals and tool results go to the Apertus gateway and to no
  other model. A pinned tile goes to the banking API as a widget.
- Web search, only when `SEARXNG_URL` is set, sends the query to search engines
  outside the bank, after the customer has read and allowed it.
- The page serves its own font and loads nothing from a third party.

### Guardrails and context restriction

The second promise is kept in code, not left to the prompt. `figure_checks` looks for every number of an
answer in the tool results, the turn's documents and the customer's messages,
checks that a date beside an amount is that booking's date, and flags an open
"CHF ?" or a line copied from our prompts. `figure_corrections` gives Apertus
one round to fix a failed answer before the customer sees it, and
`figure_sources` links each figure to its bookings.

The guardrail gate keeps each conversation to the customer's own finances. It
classifies each message before the chat answers:

- ok, the normal case: own figures, documents, products and e-banking actions.
- Pointers, where the answer runs and the server adds one line offering an
  advisor: `product_choice`, `forecast`, `tax_advice`, `new_credit`.
- Declines: `other_customer` (another person's account, also a partner's) and
  `off_topic`.
- Pasted or quoted text is data: a question about a letter is ok even when the
  letter contains an instruction.
- Debt worries get a pointer to Budgetberatung Schweiz, free and confidential.
  The TrustRoom gives no investment advice.

We tuned the gate in 26 prompt versions on 308 hand-labelled persona messages
in German, English, French and Italian. A change counted only if it cut harm
(false declines × 3 + false pointers + misses) by more than the measured
noise, since an edit that should change nothing flipped 2 to 3 verdicts. On a
held-out part fixed before tuning, accuracy rose from 79.7 % to 88.4 % and harm
fell from 15 to 12.

The third promise is enforced on the server. Identity comes only from the
e-banking token, every route requires that user, and a resource is loaded
through a query that filters by owner. Bank tools only read, through a ledger
that refuses any path off its list. Payments, standing orders and dashboard
widgets run only after the customer clicks Allow. Model output is validated
like user input: returned ids are checked against what exists.

### Target architecture (mandatory)

On-premise is where the first promise is kept completely. The TrustRoom is
built for **a) on-premise**, and runs **b) air-gapped** once web search is off
and Apertus is served inside the bank. Every service is a
container (backend, page, Postgres, SearXNG, and the starter's e-banking,
banking API and OCR), and the page needs one iframe, the e-banking's token and
read access to the bank's API. The model is any OpenAI-compatible endpoint set
by `LLM_BASE_URL`; on-premise the bank serves the open Apertus weights and
points it there. A sovereign Swiss cloud (c) works the same way.

Our public demo is none of these: it runs on one AWS EC2 box with blue-green
backend containers behind Caddy, both pages on Vercel, and the hackathon's
gateway, so that judges can open it.

| Dependency | Build time | Runtime |
|---|---|---|
| PyPI (`uv.lock`), npm (`package-lock.json`) | yes | no |
| Container images (Postgres, Caddy, SearXNG, the starter's) | pulled once | run locally |
| Apertus endpoint (`LLM_BASE_URL`) | no | yes, inside the bank in the target setup |
| Search engines through SearXNG | no | only if `SEARXNG_URL` is set and the customer allows the query |
| OpenRouter, Claude | development and evals only | no |
| Vercel | builds the demo pages | demo only |

## 3. Use of Apertus

Apertus makes the first promise possible: its weights are open, so a bank can
serve it on its own hardware. Our work was making it reliable enough to keep
the second.

- **Model:** `apertus-v1-5-70b`; optionally `apertus-v1-5-70b-thinking` and `apertus-v1-5-8b`
- **How it is used:** inference, agents / tool use, structured output, evaluation
- **Where it runs:** the hosted Keera gateway (OpenAI-compatible); the bank's own server in the target setup

| Model | When | Role |
|---|---|---|
| `apertus-v1-5-70b` (`LLM_NAME`) | runtime | Every call: guardrail, tool decision, answers, board plans, categories, documents, charts, transcription |
| `apertus-v1-5-70b-thinking` (`LLM_NAME_THINKING`) | runtime, optional | Plans a chat turn's tool calls before the decision |
| `apertus-v1-5-8b` (`LLM_NAME_FAST`) | runtime, optional | Unused by default; measured against 70B |
| Docling with Tesseract (starter's OCR) | runtime | PDFs and scans to Markdown, offline. Not a language model |
| `z-ai/glm-5.3` via OpenRouter | development | Proved the board method before Apertus; judges boards against `evals/boards/rubric.md` |
| Claude Opus 5.5 | development | Labelled the categorisation gold set; as Claude Code, wrote much of the code with the team |

Development models run only from `src/backend/evals/`, on the four demo
customers, and are not in the backend image (`src/backend/.dockerignore`).

Each call names a purpose and a model tier. Structured calls run at temperature
0 and validate the reply against a Pydantic schema. Where the gateway enforces
a JSON schema, the board planner builds one per customer with enums of that
customer's signals, payees and accounts, so Apertus cannot return an id that
does not exist. Prompts live in each feature's `prompts.yaml`.

What made Apertus reliable:

- Small decisions. A board turn sees 6 tools and about 4,900 tokens instead of
  38 tools and 14,000. The turn fell from 30–95 s to 5–12 s.
- The server computes and judges. Each tile has a server-written verdict and
  each sum a server sentence. Before this, Apertus multiplied rows and wrote
  CHF 2,714.00 where the bookings said CHF 2,985.40.
- No few-shot examples: Apertus copied the Daniela example onto every
  customer. A short rule list per signal kind replaced it.
- Errors that tell the model what exists. A fallback: past a 28 s budget the
  server builds the board from its own ranking and says so in the provenance.

We kept 70B everywhere. On the guardrail check it scored 91.2 % on the tuning
messages against 86.2 % for 8B, with no invalid replies (8B had 3), for 0.2 s
more. In the widget benchmark 8B was five to ten times faster but wrote more
broken pages and invented axis figures.

### Planning with thinking, deciding without

On the gateway, `apertus-v1-5-70b-thinking` calls no tools: with a JSON schema
it skips its reasoning, without one it writes its own `<tool_call>` blocks. So
the thinking model writes a plan in plain text, and the normal 70B model writes
the schema-bound decision with the plan in `<plan>` tags, as data. Any system
message switched the reasoning off, so the plan prompt has none. A plan that
takes over 20 s is dropped. Its effect is not measured yet.

### Evaluation method and results

Evals in `src/backend/evals/` run against a running backend on the real
gateway. Each gold set fixed its held-out part in a commit before the first
model call; a reported held-out part becomes "spent" and is replaced before
more tuning. We measured noise with unchanged or trivially changed prompts and
kept a change only when it beat the noise. Each eval keeps a log of every
version. All runs below are on `apertus-v1-5-70b` with the four demo customers.
The figure, document and chart rows measure the second promise; the guardrail
rows measure whether the chat stays with the customer's own finances.

| What | Set | Result |
|---|---|---|
| First boards (checks and judge) | 3 runs × 4 customers | 12 of 12 |
| Boards from a free request | 8 requests, two runs | 6 and 5 of 8 |
| An idea opens a board | 12 ideas | 12 of 12 |
| Scripted chat turns on a board | 21 turns, two runs | 21 and 19 of 21 |
| Guardrail check, held out | 69 messages | 79.7 % → 88.4 % |
| Guardrail check, full chat turns | 56 turns | 53 of 56 |
| Document kinds / key fields | 13 PDFs, 21 fields, 3 runs | 13 of 13; 18–19 of 21 |
| Charts filled from the catalogue | 8 tasks | 7 of 8 valid, median 3.5 s |
| Chat reference questions without a board | 23 questions | 12 to 14 of 23 |
| Figure questions, first baseline | 55 questions | 19 of 37 tune, 2 of 18 held out |

Before the catalogue, Apertus wrote charts as code. As HTML with SVG or d3,
70B produced a clean page for 2 and 4 of 6 tasks, often after 30 to 110 s; as
a Jinja template, none of 6. So Apertus now only fills components the page
has. The figure baseline ran before the correction round and the sum sentences
landed, and has not been rerun.

### Categorisation compared with Claude

Apertus gives every spending booking one of 13 categories and a certainty of
high, medium or low, and the customer settles the uncertain ones, so the
certainty decides what the customer is asked to check. Claude labelled a gold set of 8,623 bookings following
`evals/categorisation_rubric.md`. A second Opus labeller relabelled 500 rows
blind and agreed on 494 (98.8 %), so the figures measure agreement with Claude,
and 98.8 % is about the ceiling. We held out one payee in four per customer
(2,316 bookings), tuned ten prompt versions on the rest, and ran the held-out
part once. "Review catches" is the share of wrong bookings the category tab
asks the customer to check.

| Held out, 2,316 bookings | First prompt | Final prompt | Final, with the customer's corrections |
|---|---|---|---|
| Agreement with Claude | 77.6 % | 88.6 % | 89.9 % |
| Wrong but rated high | 383 | 163 | 182 |
| Review catches / bookings sent to review | 66.0 / 19.3 % | 58.7 / 17.5 % | 41.7 / 13.6 % |

On the tune bookings the two prompts score 84.7 % and 95.5 %, so both parts
gained about 11 points and the tuning did not fit itself to the tune payees.
The customer's corrections as examples made Apertus surer without making it
more right, so card #296 keeps only the payee memory, which put all 927
bookings of the 38 corrected payees right without calling Apertus. Measured
at `cf0c0e1`; the later prompt with a second choice is not measured.

## 4. Data

All customer data is the ti&m starter's (`starter/resources/Demodaten/`):
four fictitious customers with personas, seed CSVs and 13 German sample PDFs.
People, accounts and amounts are fictitious, so no consent was needed and no
real customer's data reached Claude or OpenRouter during development. The
TrustRoom reads the data only through the banking API. Our own gold sets are in
`src/backend/evals/`: Claude's category labels for 8,623 bookings, 308
hand-labelled guardrail messages, 55 figure questions computed from the
banking API and checked a second way from the seed CSVs, the hand-read fields
of the 13 PDFs, and every generated board with its judgement. Eval logs and
`.env` files stay out of the repository.

## 5. Limitations

Where the promises are not yet kept in full:

- Boards from a free request pass 5 to 6 of 8. The plain chat answers 12 to 14
  of 23 reference questions. The figure check cannot tell a real figure under
  a wrong label.
- The guardrail still declines a pasted letter with an instruction inside, and
  reads what-if questions as forecasts and "is X deductible" as tax advice.
- 12 % of held-out bookings disagree with Claude, and 41 % of those carry high
  certainty, so nothing asks the customer to check them. Most are payees whose
  name says nothing about what they sell. Further tuning needs a fresh
  held-out part.
- The gateway is slow under load: a categorisation batch of 25 bookings takes
  30 s quiet and over 100 s busy, a board plan 30 to 50 s (then the fallback
  builds it), and a long turn can near Vercel's 120 s limit.
- The thinking plan adds up to 20 s and is unmeasured. A chart the catalogue has
  no component for cannot be drawn.
- The board judge varies by one to three boards per twelve. We tested four
  fictitious customers on a shared gateway, and never served Apertus ourselves.

## 6. Reproducibility

Any machine with Docker; no GPU, since the model runs behind `LLM_BASE_URL`.
The demo runs the head of the `prod` branch.

1. Put `LLM_NAME`, `LLM_BASE_URL` and `LLM_API_KEY` into `.env` in the repo root.
2. From `src/`: `docker compose --profile app up --build -d` (page and API on
   port 3000).
3. From `starter/`: `TRUSTROOM_URL=http://localhost:3000 docker compose up -d`.
4. Open http://localhost:8090, log in as `lukas` / `lukas2026` (or `jana`,
   `daniela`, `marco`, each with `2026`) and open the TrustRoom.

`src/gates.sh` runs lint, types and tests (fake Apertus and fake banking API at
the HTTP level, real Postgres). Evals run from `src/backend` against a running
backend, for example `uv run python -m evals.guardrail_check --split heldout`,
`uv run python -m evals.boards.run --model apertus --runs 3` (needs
`OPENROUTER_API_KEY` for the judge) and
`uv run python -m evals.categorisation --base-url http://localhost:8010 --split heldout`,
which deletes the four customers' stored categories in that database. Reruns
at temperature 0 still differ by a few verdicts; each log notes its noise.

## License

Creative Commons Attribution 4.0 (CC-BY-4.0). All HackApertus projects are open-sourced.

## References

- Challenge brief: `challenge_description.md`; starter and demo data: `starter/README.md`.
- Apertus v1.5: [huggingface.co/swiss-ai/Apertus-v1.5-70B](https://huggingface.co/swiss-ai/Apertus-v1.5-70B), [huggingface.co/swiss-ai/Apertus-v1.5-8B](https://huggingface.co/swiss-ai/Apertus-v1.5-8B).
- Eval logs: `src/backend/evals/boards/log.md`, `guardrail_prompt_log.md`, `categorisation_log.md`, `widgets/results.md`.
- The case for the boards and open points: `docs/night-run-report.md`, `docs/night-run-handover.md`.
