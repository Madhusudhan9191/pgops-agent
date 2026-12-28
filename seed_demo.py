"""Create one explicitly labeled synthetic review without provider access."""
import gemini_demo
import review_store


def seed():
    replies = iter(["payment", "check_invoice_ledger", "check_settlement",
                    "check_open_tickets", "request_reconciliation"])
    def scripted(key, purpose, data, choices):
        answer = next(replies)
        if answer not in choices:
            raise ValueError("Demo sequence is incompatible with current choices")
        return answer
    record = gemini_demo.run("", "PG-002", query=scripted, multi=True)
    record["model"] = "scripted-demo"
    record["trace"] = ["scripted_plan" if s == "gemini_plan" else s for s in record["trace"]]
    review_store.save(record)
    return record["run_id"]


if __name__ == "__main__":
    print("Created simulated review", seed())
