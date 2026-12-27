"""Send a saved record to the configured n8n workflow."""
import os
import requests


class AnalysisError(Exception):
    """A user-facing analysis failure without service details."""


def validate_analysis(value):
    if not isinstance(value, dict):
        raise AnalysisError("The workflow returned an invalid analysis.")
    for key in ("summary", "root_cause", "learning"):
        if not isinstance(value.get(key), str) or not value[key].strip():
            raise AnalysisError("The workflow returned incomplete analysis text.")
    for key in ("solution_steps", "prevention_tips"):
        if not isinstance(value.get(key), list) or not value[key] or not all(
            isinstance(item, str) and item.strip() for item in value[key]
        ):
            raise AnalysisError("The workflow returned an invalid analysis list.")
    return {key: value[key] for key in (
        "summary", "root_cause", "solution_steps", "prevention_tips", "learning")}


def analyze(record, webhook_url=None):
    url = webhook_url or os.environ.get("ERRORLOG_N8N_WEBHOOK_URL", "")
    if not url:
        raise AnalysisError("Configure the n8n webhook URL in Settings before running analysis.")
    payload = {"error_id": record["id"], "title": record["title"],
               "description": record["description"], "category": record["category"],
               "severity": record["severity"], "error_message": record["error_message"],
               "attempted_solution": record["attempted_solution"],
               "current_status": record["status"], "technology": record["technology"],
               "final_solution": record["final_solution"]}
    try:
        response = requests.post(url, json=payload, timeout=(10, 90), allow_redirects=False)
        response.raise_for_status()
        if not 200 <= response.status_code < 300:
            raise AnalysisError("The workflow did not return a successful response.")
        value = response.json()
    except requests.Timeout as exc:
        raise AnalysisError("The workflow timed out. You can retry.") from exc
    except requests.RequestException as exc:
        raise AnalysisError("Could not reach the workflow or it returned an error. You can retry.") from exc
    except ValueError as exc:
        raise AnalysisError("The workflow did not return valid JSON.") from exc
    return validate_analysis(value)
