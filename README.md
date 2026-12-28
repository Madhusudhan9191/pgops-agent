# PGOps | Incident review desk

A tenant reports two rent debits. The ledger shows two records, but only
one payment has settled. PGOps checks for existing tickets and proposes
reconciliation. An operator can approve or reject the simulation.

**Python 3.11 · FastAPI · LangGraph · Gemini · SQLite**

[Architecture and limits](ARCHITECTURE.md) · [Evaluation data](evaluation.json) · [Test suite](tests/)

## Results

| Synthetic action benchmark | Correct | Hazards escalated | Logical model calls |
|---|---:|---:|---:|
| Keyword baseline | 46/100 | 7/25 | 0 |
| Rules with Gemini fallback | 86/100 | 25/25 | 64 |

The hybrid evaluator reached 86.08% macro F1. Eight of 75 nonhazard
cases were escalated. The 36% call reduction uses a hypothetical one-call
per complaint reference and excludes retries. The 100 examples were
handwritten for development. They do not measure the complete workflow.

The separate four-case live workflow passed three cases. A sparking socket
was misclassified as maintenance. The fixture check stopped processing.
A later offline regression verifies a narrow safety rule. The live failure
remains in [the original report](workflow-live.json).

## Quick start

From the extracted root on Windows, run these commands in PowerShell.

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe evaluate_saved.py
.\.venv\Scripts\python.exe review_api.py
```

Open http://127.0.0.1:8765/ and sign in with a temporary token printed
by the server. Use /docs for the API. Viewers can read recent proposals.
Reviewers can record a simulated decision. Restarting rotates tokens.
Keep terminal output private.

A fresh database starts empty. To create a synthetic proposal without an
API key, open another terminal in the same folder and run

```powershell
.\.venv\Scripts\python.exe seed_demo.py
```

Refresh the dashboard. The seed uses scripted replies, has its own model
label and never calls Gemini. To exercise Gemini on the same fixture, run
`.\.venv\Scripts\python.exe gemini_demo.py --case PG-002 --multi --defer`
with a free-tier key at the hidden prompt. Provider quotas apply.

## Reproduce the experiments

- Run `python evaluate_saved.py` to regenerate the 100-case matrix and errors.
- Run `python hybrid.py` for the gate and 16-case retrospective replay.
- Run `python hybrid.py --safety-check` to verify the offline regression.
- Run `python hybrid.py --workflow` for a fresh provider test of the guarded workflow.
- Run `python smoke_browser.py` with Playwright and Chrome installed for an isolated UI check.

The dashboard shows a fixed benchmark snapshot. Keep the saved JSON files
with the source. Fresh benchmark runs can replace reports, so use a copy.

## Container

Build with `docker build -t pgops .`. Set PGOPS_VIEWER_TOKEN and
PGOPS_REVIEWER_TOKEN to distinct randomly generated values of at least
32 characters in your shell. Do not commit credentials.

```sh
docker run --name pgops-demo --rm -p 127.0.0.1:8765:8765 -e PGOPS_VIEWER_TOKEN -e PGOPS_REVIEWER_TOKEN -v pgops-data:/data pgops
```

In another terminal run `docker exec pgops-demo python seed_demo.py`.
The named volume is separate from the local SQLite file. The image serves
the operator demo. Run saved-data evaluations from the source checkout.
The included GitHub Actions workflow runs tests, builds the image and checks
the container API. Hosted execution must be verified after publication.

## Walk through a review

1. Seed the payment example and select PG-002. The ledger alone cannot establish a duplicate charge. Check the settlement and open-ticket evidence before deciding.
2. Sign in as a reviewer and approve the proposal. Inspect the simulated receipt. Refresh to confirm the decision persists.
3. Run the seed again and reject the new proposal. Compare the two run IDs. The rejected run closes without a receipt.

The [decision diagram](ARCHITECTURE.md) shows where the workflow stops on conflicting evidence. The scripted example exercises the review path without spending provider quota.
