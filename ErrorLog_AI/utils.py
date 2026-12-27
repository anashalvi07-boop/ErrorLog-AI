"""Readable Markdown reports generated from saved records."""
import json


def _items(raw):
    try:
        values = json.loads(raw or "[]")
        return values if isinstance(values, list) else []
    except (TypeError, ValueError):
        return []


def report(record):
    lines = [f'# Error #{record["id"]} — {record["title"]}', "",
             f'- Technology: {record["technology"]}', f'- Category: {record["category"]}',
             f'- Severity: {record["severity"]}/5', f'- Status: {record["status"]}',
             f'- Created: {record["created_at"]}', f'- Updated: {record["updated_at"]}',
             f'- Resolved: {record["resolved_at"] or "—"}', "", "## Description",
             record["description"], "", "## Error message", record["error_message"] or "None recorded",
             "", "## Attempted solution", record["attempted_solution"] or "None recorded",
             "", "## Final solution", record["final_solution"] or "None recorded",
             "", "## AI analysis", f'Status: {record["ai_analysis_status"]}']
    if record["ai_analysis_status"] == "Success":
        lines += ["", "### Summary", record["ai_summary"], "", "### Possible root cause",
                  record["ai_root_cause"], "", "### Debugging steps"]
        lines += [f"{i}. {item}" for i, item in enumerate(_items(record["ai_solution_steps"]), 1)]
        lines += ["", "### Prevention tips"]
        lines += [f"- {item}" for item in _items(record["ai_prevention_tips"])]
        lines += ["", "### Learning takeaway", record["ai_learning"]]
    return "\n".join(lines) + "\n"


def export_history(records):
    return "# ErrorLog AI — Error history\n\n" + "\n---\n\n".join(
        report(record) for record in records)
