# ErrorLog AI

ErrorLog AI is a local workspace for recording software errors, tracking resolutions, and learning from previous investigations. It brings scattered debugging notes into a searchable history.

## Objectives

- Preserve error descriptions and solutions in a persistent SQLite database.
- Explore status, severity, technology, and resolution trends.
- Request structured AI analysis through an optional n8n and Gemini workflow.
- Export individual reports or the full history as Markdown.

## Technology

Python, Streamlit, SQLite, Pandas, Plotly, Requests, n8n Cloud, and Google Gemini.

## Architecture

The Streamlit application reads and writes SQLite records through `database.py`. Analytics use those records directly. When requested, `ai_service.py` sends a saved record to n8n and validates the returned analysis before storage. See [PROJECT_ARCHITECTURE.md](PROJECT_ARCHITECTURE.md).

## Windows installation

Install Python 3.12 or newer, then open PowerShell in this folder.

~~~powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m streamlit run app.py
~~~

Open the local address printed by Streamlit. Records are stored in `data/errors.sqlite3` and remain after restarting. The database is created automatically.

## AI configuration

Follow [N8N_SETUP.md](N8N_SETUP.md) to create the external workflow. Set `ERRORLOG_N8N_WEBHOOK_URL` in your environment or copy `.streamlit/secrets.toml.example` to `.streamlit/secrets.toml` and enter the production webhook URL. You can also enter a URL in Settings for the current session. Keep the URL private.

Save an error first, open it in Error history, then select Run / retry AI analysis. Failed requests leave the original record available.

## Tests

~~~powershell
.\.venv\Scripts\python.exe -B -m unittest discover -s tests -v
~~~

Tests use temporary databases and mocked HTTP responses. A real n8n and Gemini run requires your own configuration.

## Screenshots

- Overview screenshot — add after running locally.
- Error detail and analysis screenshot — add after a successful workflow run.

## Future improvements

Possible additions include record editing for original descriptions, database backups, and multi-user access.
