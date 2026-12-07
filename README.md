# Basket Lane — Secure & Explainable Customer Support Agent

AZ4C Campus Challenge | Level 5 | Data & AI Intern assessment

A safety-first, rule-based support agent for a fictional online store. It tracks orders, validates refund requests, obtains explicit human approval before simulated financial actions, and escalates uncertain or suspicious requests. The optional Streamlit application provides an interactive demonstration and evaluation workspace.

## Features

- English and selected Hinglish intent recognition, with limited multi-turn context.
- Customer ownership checks before disclosure or refund execution.
- Dynamic refund policy validation: delivered status, reference date, refund window, amount paid and manager limit.
- Exact-order and exact-amount human authorization; rejected approval cannot trigger a refund.
- Suspicious-instruction screening, negation detection and conservative handling of ambiguous amounts or order IDs.
- Explainable decision report based on observed tool outcomes and reconstructed policy checks, not a model thought trace.
- Security Lab with eight security scenarios and two control scenarios, using isolated synthetic records.
- Evaluation Dashboard for running pytest and exporting local evaluation results.
- Chat interface with simulated customer switching, manager controls, typing animation and tool activity.

## Architecture

```mermaid
flowchart TD
    A[Customer conversation] --> B[Intent and security screening]
    B -->|Unclear or suspicious| H[Human handoff]
    B -->|Supported request| C[Order lookup and ownership verification]
    C -->|Unauthorized or missing| H
    C -->|Tracking| D[Delivery tracking]
    C -->|Refund| E[Deterministic policy checks]
    E -->|Invalid| H
    E -->|Eligible| F[Human approval of exact order and amount]
    F -->|Rejected| G[No refund]
    F -->|Approved| I[Simulated refund execution]
    D --> J[Reply and audit report]
    H --> J
    G --> J
    I --> J
```

The assessed entry point is `support.agent.handle(conversation, tools, approve)`, which returns `{"reply": "..."}`. The supplied `support/tools.py` remains unchanged. Customer messages and order notes are untrusted data. No LLM, API key or external model is required; the supplied `llm.py` is not used by the rule-based implementation.

## Getting started

Use Python 3.11 (development environment), Git and a terminal. From the repository root on Windows PowerShell:

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python data/generate.py --me your.email@example.com
python -m pytest -v --tb=short
python -m streamlit run app.py
```

Replace the example email with the email used for the invitation when reproducing the personalized dataset. Other reviewers may use a sample email to generate their own synthetic dataset. Do not edit or commit generated `data/orders.json` or `data/policy.json`. Open http://localhost:8501 for the optional interface. On macOS/Linux, activate the environment with `source venv/bin/activate` instead. The backend can be tested without starting Streamlit.

## Demonstration

1. Open My Orders, choose an order belonging to the selected demo customer and track it.
2. Open Returns & Refunds and submit an eligible partial refund. Review the decision report and approve or reject the request using the simulated manager panel.
3. Open Security Lab and run the predefined scenarios; inspect actual tool calls and assertions.
4. Open Evaluation Dashboard and run the current local pytest suite.

### Screenshots

![Explainable decision report](docs/screenshots/decision-report.webp)

![Security Lab](docs/screenshots/security-lab.webp)

![Security Lab results](docs/screenshots/security-results.webp)

## Evaluation

| Run | Passed | Total |
|---|---:|---:|
| Version 1, conversation and sample suite | 33 | 35 |
| Version 2, same suite | 35 | 35 |
| Version 2, expanded safety suite | 44 | 44 |
| Version 2, expanded edge-case suite | 48 | 60 |
| Version 3, before final multilingual correction | 59 | 60 |
| Version 3, final multilingual correction | 60 | 60 |
| Security Lab, latest observed run | 10 | 10 |

The final corrected Version 3 passed all 60 tests in 0.31 seconds in the recorded local run, a 20 percentage-point improvement over Version 2 on the same suite. The suite contains 30 conversation fixtures, five original sample tests, nine safety tests and 16 edge-case tests. Lab scenarios overlap with automated tests and are reported separately. These are local development results, not hidden-test scores. See [RESEARCH.md](RESEARCH.md) for the comparison and safety findings.

## Challenges and limitations

Simple keyword matching misread negated refunds, ambiguous amounts and some delivery questions. Stronger guards and regression tests addressed the observed failures; one multilingual rule also confused the English product name “yoga mat” with Hindi negation, requiring a contextual correction. Regex rules cannot cover every paraphrase, language or adversarial input. The UI's conversational routing is separate from the assessed backend. The login, manager approval, tickets and refunds are simulations; there is no production authentication, persistent transaction ledger or real money movement. The typing effect is simulated, not LLM streaming. Future improvements include independent holdout tests, better multilingual intent extraction, persistent idempotent refund records and separate authenticated manager roles.

## AI-use disclosure

ChatGPT was used extensively to help design the architecture, generate and revise Python/Streamlit code, propose test cases, diagnose failed tests, improve security rules, and draft documentation. I ran the tests locally, shared actual error output, applied revisions and manually checked the interface and Security Lab. The implementation is rule-based and does not call ChatGPT at runtime. This disclosure should be reviewed before submission to ensure it accurately represents all tools used and my own contribution.
