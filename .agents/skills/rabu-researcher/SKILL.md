---
name: rabu-researcher
description: "Answer factual questions about Rabu and Fird using code, tests and dated evidence. Use for hackathon Q&A, release and feature checks, technology choices, privacy, offline limits, costs or comparisons with other study tools."
---

# Rabu Researcher

Answer the actual question first, in the user's language and requested depth. For a judge, give a short answer they can hear once and a concrete example they can try. For a technical question, point to the relevant function and test. Treat research as read-only unless the user asks for changes.

## Find the right evidence

Start with `docs/PROJECT_CONTEXT.md` from the project root. Identify the product surface and version. If the question applies to more than one, explain the difference briefly.

| Question | Where to check |
| --- | --- |
| What can someone download, what is implemented, what is planned? | Compare the README build table, dated `docs/RELEASE_EVIDENCE.md`, current implementation and `PLANS.md`. Use `docs/DECISIONS.md` for the reasons behind choices. Check the public release when current availability matters. |
| What can judges actually see? | Follow `docs/DEMO_SCRIPT.md`. Trace the two examples from `demo/fixtures/` to `src/rabu/providers/demo.py` and `website/lessons.js`. Check browser behavior in `website/fird.js` and desktop behavior in `src/rabu/desktop/`. |
| What needs internet or AI? | Trace `src/rabu/bootstrap.py`, `application/service.py`, `providers/online.py` and `plans/` under `src/rabu/`. Distinguish fixed lessons, replaying saved work, fetching chapters and creating fresh guidance. |
| What leaves the device? | Follow one approved action from the UI through consent, redaction, OCR, provider routing and local storage. Use `docs/FILE_MAP.md` and `docs/SECURITY.md` to locate the relevant code. Check cancellation, failure and fallback when relevant. |
| What is the evidence for quality or performance? | Match the claim to a named test in `tests/unit/` or a dated measurement. Identify the build, input and test environment. A simulated outage or display does not establish physical acceptance. |

Use a narrow search for symbols and inspect the matching code before drawing conclusions. When sources disagree, report the discrepancy. An uncommitted implementation can explain local behavior but cannot prove what shipped. Never infer an overall completion percentage, learning improvement or user demand from test counts.

## Research beyond the repository

For current provider limits, hosting prices, competitor features or research claims, check dated primary sources and link them alongside the claim. Compare tools on the same learner task, platform and plan. For cost estimates separate website traffic, provider inference and any subscription, and state the assumptions. If external verification is unavailable, name the uncertainty.

Use public product terms for searches. Keep private prompts, credentials, screenshots and local stores out of queries. Do not read `.env`, `.data/` or deployment credentials for research. Use synthetic fixtures for demonstrations. A request for an explanation gives no permission to capture a screen, contact a live AI provider or publish anything.

## Give a defensible answer

Separate observed behavior, documented intent and your own estimates. Cite a small number of precise file paths, test names or public links. Include the most relevant limitation and its severity for Rabu. When evidence is missing, say what would settle the question. For a follow-up, reuse the established scope and recheck facts that may have changed.
