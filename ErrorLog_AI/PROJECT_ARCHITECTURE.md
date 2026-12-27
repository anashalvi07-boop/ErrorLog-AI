# Project architecture

## Application flow

1. Streamlit collects and validates an error.
2. SQLite stores the record with creation and update timestamps.
3. History, charts, and reports read the stored records.
4. On request, the app sends the saved record to the configured n8n webhook.
5. n8n asks Gemini for JSON and returns validated output.
6. Python validates the response and stores the analysis or records a failure.

## Modules

- `app.py` provides navigation, forms, detail views, and downloads.
- `database.py` manages connections, validation, queries, and timestamps.
- `ai_service.py` sends requests and validates analysis responses.
- `analytics.py` calculates metrics from Pandas data frames.
- `components/charts.py` renders Plotly charts.
- `utils.py` formats Markdown reports.
- `tests/` contains automated checks.

## Data lifecycle

An error begins as Open or Investigating, or as Resolved with a final solution. Resolving records sets a resolution timestamp. Reopening clears that timestamp. Average resolution time uses currently resolved records with timestamps. Recurring titles are counted after trimming whitespace and ignoring case.

AI analysis begins Pending. A successful response becomes Success. An unsuccessful attempt becomes Failed and can be retried. A failed rerun replaces the previous analysis with the failure state.

## Storage and limitations

The database is local to the application folder. Back it up before moving the project. The app is intended for a single local workspace. External analysis sends the selected record to the configured n8n workflow and Gemini, so remove sensitive information from error messages before sending them.
