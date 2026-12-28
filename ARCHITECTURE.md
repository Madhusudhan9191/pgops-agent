# Architecture and decision boundaries

```mermaid
flowchart TD
  A[CLI synthetic incident] --> B{Hazard phrase?}
  B -->|Yes| C[Safety rule and hazard report]
  B -->|No| D[Gemini classification]
  D --> E{Matches fixture label?}
  E -->|No| F[Stop for manual investigation]
  E -->|Yes| G[Read-only evidence selection]
  G --> H[Up to two optional follow-ups]
  H --> I[Gemini action proposal]
  I --> J[Policy guard]
  C --> J
  J --> K[(SQLite review record)]
  K --> L[FastAPI and dashboard]
  L --> M{Reviewer decision}
  M -->|Reject| N[Closed without receipt]
  M -->|Approve| O[Recheck policy and store simulated receipt]
```

The graph coordinates a fixed set of roles. Model responses select one
allowed value. Python dispatches the case-scoped tools. The model cannot
issue SQL, choose an arbitrary record or execute a real transaction.
The optional follow-up loop removes each used tool and can stop early.
Hazard signals conflicting with a fixture category stop for manual review.
Failures before proposal storage do not create review tickets.

SQLite stores the review boundary. The graph checkpointer is in memory.
Interrupted inference cannot resume mid-call. Reviewers can resume saved
proposals after restart. A write transaction checks the current record
before closure to prevent two decisions for one run. Separate runs for
the same incident are allowed. Tokens identify roles, not individuals.
The local CLI has direct database access. This demo lacks production
identity management, complete audit logging and real escalation delivery.

## Three different evaluations

1. The 16-case pilot compares keyword, direct and staged decisions.
   Replaying direct predictions after inspecting pilot errors is exploratory.
2. The 100-case hybrid experiment routes 36 cases through deterministic
   rules and 64 through a single model decision. It is separate from
   the operator graph. Matrix rows are expected actions and columns are
   predicted actions. Cases include instructions embedded in complaints.
3. The four-case workflow checks the primary tool, proposed action and
   pause before approval. It relies on preclassified fixtures. It cannot
   establish generalization to unseen tenant data or emergency suitability.
