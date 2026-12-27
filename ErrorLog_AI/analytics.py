"""Data preparation for dashboard and analytics."""
import pandas as pd


def frame(records):
    data = pd.DataFrame(records)
    if not data.empty:
        for column in ("created_at", "updated_at", "resolved_at"):
            data[column] = pd.to_datetime(data[column], utc=True, errors="coerce")
    return data


def metrics(data):
    if data.empty:
        return dict(total=0, open=0, investigating=0, resolved=0, high=0, rate=0)
    counts = data["status"].value_counts()
    resolved = int(counts.get("Resolved", 0))
    return dict(total=len(data), open=int(counts.get("Open", 0)),
                investigating=int(counts.get("Investigating", 0)), resolved=resolved,
                high=int((data["severity"] >= 4).sum()), rate=100 * resolved / len(data))


def resolution_hours(data):
    if data.empty:
        return None
    resolved = data.loc[data["status"].eq("Resolved") & data["resolved_at"].notna()]
    if resolved.empty:
        return None
    return (resolved["resolved_at"] - resolved["created_at"]).dt.total_seconds().mean() / 3600
