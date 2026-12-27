
"""ErrorLog AI dashboard."""

import json
import os

import streamlit as st
import database as db
import analytics
import ai_service
import utils
from components import charts


# --------------------------------------------------
# PAGE CONFIGURATION
# --------------------------------------------------

st.set_page_config(
    page_title="ErrorLog AI",
    page_icon="◈",
    layout="wide"
)

db.initialize()

st.markdown("""
<style>
.block-container {
    max-width: 1440px;
    padding-top: 2rem;
}
[data-testid="stMetric"] {
    background: #1b2335;
    border: 1px solid #303b52;
    border-radius: 12px;
    padding: 14px;
}
h1, h2, h3 {
    letter-spacing: -0.035em;
}
</style>
""", unsafe_allow_html=True)


# --------------------------------------------------
# NAVIGATION
# --------------------------------------------------

st.sidebar.title("◈ ErrorLog AI")

section = st.sidebar.radio(
    "Workspace",
    ["Overview", "Add error", "Error history", "Analytics", "Settings"]
)

st.sidebar.caption("Error knowledge workspace")


# --------------------------------------------------
# OVERVIEW DASHBOARD
# --------------------------------------------------

def overview():
    st.title("Workspace overview")
    st.caption("Live information from your error knowledge base")

    records = db.list_errors()
    data = analytics.frame(records)
    values = analytics.metrics(data)

    columns = st.columns(6)

    labels = [
        "Total",
        "Open",
        "Investigating",
        "Resolved",
        "High / critical",
        "Resolution"
    ]

    metrics = [
        values["total"],
        values["open"],
        values["investigating"],
        values["resolved"],
        values["high"],
        f'{values["rate"]:.1f}%'
    ]

    for column, label, value in zip(columns, labels, metrics):
        column.metric(label, value)

    if data.empty:
        st.info("Your workspace is empty. Add an error to start tracking activity.")
        return

    left, right = st.columns(2)

    with left:
        charts.distribution(data, "severity", "Errors by severity")

    with right:
        charts.distribution(data, "status", "Errors by status")

    charts.trend(data)

    left, right = st.columns(2)

    with left:
        charts.distribution(data, "technology", "Errors by technology")

    with right:
        charts.distribution(
            data.assign(
                outcome=data["status"].eq("Resolved").map(
                    {True: "Resolved", False: "Unresolved"}
                )
            ),
            "outcome",
            "Resolution comparison"
        )

    st.subheader("Recent activity")

    recent = data.sort_values(
        "updated_at",
        ascending=False
    ).head(10)

    st.dataframe(
        recent[
            ["title", "technology", "severity", "status", "updated_at"]
        ],
        width="stretch",
        hide_index=True
    )


# --------------------------------------------------
# ADD NEW ERROR
# --------------------------------------------------

def add():
    st.title("Record an error")
    st.caption("Save the original record before running any AI analysis.")

    with st.form("new_error"):

        title = st.text_input("Error title")
        description = st.text_area("Detailed description")

        left, right = st.columns(2)

        with left:
            technology = st.text_input("Technology / language")
            category = st.text_input("Category")

        with right:
            severity = st.slider("Severity", 1, 5, 3)
            status = st.selectbox("Status", db.STATUSES)

        message = st.text_area(
            "Error message / stack trace",
            height=140
        )

        attempted = st.text_area("Attempted solution")
        final = st.text_area("Final solution")

        submitted = st.form_submit_button(
            "Save error",
            type="primary"
        )

    if submitted:
        try:
            ident = db.add_error(
                title=title,
                description=description,
                technology=technology,
                category=category,
                severity=severity,
                status=status,
                error_message=message,
                attempted_solution=attempted,
                final_solution=final
            )

            st.success(
                f"Error #{ident} saved. Open it in Error history to manage it."
            )

        except ValueError as exc:
            st.error(str(exc))


# --------------------------------------------------
# ERROR HISTORY
# --------------------------------------------------

def history():
    st.title("Error history")

    records = db.list_errors()

    if not records:
        st.info("No errors recorded yet.")
        return

    search = st.text_input(
        "Search title, description or message"
    )

    cols = st.columns(4)

    status = cols[0].selectbox(
        "Status",
        ["All", *db.STATUSES]
    )

    severity = cols[1].selectbox(
        "Severity",
        ["All", 1, 2, 3, 4, 5]
    )

    technology = cols[2].selectbox(
        "Technology",
        ["All", *sorted({r["technology"] for r in records})]
    )

    category = cols[3].selectbox(
        "Category",
        ["All", *sorted({r["category"] for r in records})]
    )

    sort = st.selectbox(
        "Sort",
        ["Newest", "Oldest", "Severity"]
    )

    matches = db.list_errors(
        search=search,
        status=None if status == "All" else status,
        severity=None if severity == "All" else severity,
        technology=None if technology == "All" else technology,
        category=None if category == "All" else category,
        sort=sort
    )

    if not matches:
        st.info("No errors match these filters.")
        return

    st.download_button(
        "Download complete history",
        utils.export_history(records),
        "error-history.md",
        "text/markdown"
    )

    st.caption(f"{len(matches)} matching records")

    table = analytics.frame(matches)
    table["description"] = table["description"].str.slice(0, 100)

    st.dataframe(
        table[
            [
                "title",
                "description",
                "technology",
                "severity",
                "status",
                "created_at",
                "ai_analysis_status"
            ]
        ],
        width="stretch",
        hide_index=True
    )

    ident = st.selectbox(
        "Open error",
        [r["id"] for r in matches],
        format_func=lambda i: next(
            f'#{r["id"]} · {r["title"]}'
            for r in matches
            if r["id"] == i
        )
    )

    record = db.get_error(ident)

    st.subheader(record["title"])

    st.caption(
        f'#{ident} · {record["technology"]} · '
        f'{record["category"]} · Severity {record["severity"]} · '
        f'{record["status"]}'
    )

    st.write(record["description"])

    if record["error_message"]:
        st.code(record["error_message"], language=None)

    st.caption(
        f'Created {record["created_at"]} · '
        f'Updated {record["updated_at"]}'
    )

    with st.form(f"resolution_{ident}"):

        status = st.selectbox(
            "Current status",
            db.STATUSES,
            index=db.STATUSES.index(record["status"])
        )

        attempted = st.text_area(
            "Attempted solution",
            record["attempted_solution"]
        )

        final = st.text_area(
            "Final solution",
            record["final_solution"]
        )

        save = st.form_submit_button("Update resolution")

    if save:
        try:
            db.update_resolution(
                ident,
                status=status,
                attempted_solution=attempted,
                final_solution=final
            )

            st.success("Resolution updated.")
            st.rerun()

        except ValueError as exc:
            st.error(str(exc))

    analysis_section(record)

    st.download_button(
        "Download error report",
        utils.report(record),
        f"error-{ident}.md",
        "text/markdown"
    )


# --------------------------------------------------
# WEBHOOK CONFIGURATION
# --------------------------------------------------

def webhook_url():

    if st.session_state.get("webhook_override"):
        return st.session_state["webhook_override"]

    if os.environ.get("ERRORLOG_N8N_WEBHOOK_URL"):
        return os.environ["ERRORLOG_N8N_WEBHOOK_URL"]

    try:
        return st.secrets.get("ERRORLOG_N8N_WEBHOOK_URL", "")

    except FileNotFoundError:
        return ""


# --------------------------------------------------
# SAFE AI LIST PARSER
# --------------------------------------------------

def analysis_items(value):
    """Convert AI analysis data into a clean Python list."""

    if not value:
        return []

    if isinstance(value, list):
        return value

    try:
        parsed = json.loads(value)

    except (TypeError, json.JSONDecodeError):
        return [str(value)]

    if isinstance(parsed, list):
        return parsed

    if parsed is None:
        return []

    return [str(parsed)]


# --------------------------------------------------
# AI ANALYSIS DISPLAY
# --------------------------------------------------

def analysis_section(record):

    st.subheader("AI analysis")

    st.caption(
        "Status: " + record["ai_analysis_status"]
    )

    if record["ai_analysis_status"] == "Success":

        st.markdown("### Summary")
        st.write(record["ai_summary"])

        st.markdown("### Possible root cause")
        st.write(record["ai_root_cause"])

        st.markdown("### Debugging steps")

        steps = analysis_items(
            record["ai_solution_steps"]
        )

        if steps:
            for i, step in enumerate(steps, 1):
                st.markdown(f"{i}. {step}")
        else:
            st.caption("No debugging steps available.")

        st.markdown("### Prevention tips")

        tips = analysis_items(
            record["ai_prevention_tips"]
        )

        if tips:
            for tip in tips:
                st.markdown(f"- {tip}")
        else:
            st.caption("No prevention tips available.")

        st.markdown("### Learning takeaway")
        st.write(record["ai_learning"])

    if st.button(
        "Run / retry AI analysis",
        key=f"analyze_{record['id']}"
    ):

        try:
            with st.spinner("Waiting for n8n and Gemini…"):

                result = ai_service.analyze(
                    record,
                    webhook_url()
                )

            db.save_analysis(
                record["id"],
                result,
                "Success"
            )

            st.success("Analysis saved.")
            st.rerun()

        except ai_service.AnalysisError as exc:

            db.save_analysis(
                record["id"],
                status="Failed"
            )

            st.error(str(exc))


# --------------------------------------------------
# ANALYTICS
# --------------------------------------------------

def insights():

    st.title("Analytics")

    data = analytics.frame(
        db.list_errors()
    )

    if data.empty:
        st.info("Record errors to see patterns and trends.")
        return

    hours = analytics.resolution_hours(data)

    st.metric(
        "Average resolution time",
        "Insufficient data"
        if hours is None
        else f"{hours:.1f} hours"
    )

    charts.distribution(
        data,
        "category",
        "Frequent categories"
    )

    charts.distribution(
        data,
        "technology",
        "Technologies by error count"
    )

    charts.distribution(
        data,
        "severity",
        "Severity distribution"
    )

    charts.trend(data)

    resolved = data.loc[
        data["resolved_at"].notna()
        & data["status"].eq("Resolved")
    ]

    if not resolved.empty:

        import pandas as pd
        import plotly.express as px

        counts = (
            resolved.groupby(
                resolved["resolved_at"].dt.date
            )
            .size()
            .reset_index(name="Resolved")
        )

        charts.show(
            px.line(
                counts,
                x="resolved_at",
                y="Resolved",
                title="Resolutions by day",
                markers=True
            )
        )

    else:
        st.info("No resolved records with timestamps yet.")

    patterns = (
        data["title"]
        .str.strip()
        .str.casefold()
        .value_counts()
    )

    repeated = patterns[patterns > 1]

    st.subheader("Recurring titles")

    if repeated.empty:
        st.info("No repeated titles yet.")

    else:
        st.dataframe(
            repeated.rename_axis("Title").reset_index(name="Count"),
            hide_index=True
        )


# --------------------------------------------------
# SETTINGS
# --------------------------------------------------

def settings():

    st.title("Settings")

    st.write(
        "Configure your n8n production webhook. "
        "A session override takes precedence over environment "
        "variables and Streamlit secrets."
    )

    st.text_input(
        "Webhook URL for this session",
        type="password",
        key="webhook_override"
    )

    st.caption(
        "A saved URL is never displayed. "
        "See N8N_SETUP.md for permanent configuration."
    )

    st.write(
        "Webhook configured"
        if webhook_url()
        else "Webhook not configured"
    )


# --------------------------------------------------
# PAGE ROUTING
# --------------------------------------------------

pages = {
    "Overview": overview,
    "Add error": add,
    "Error history": history,
    "Analytics": insights,
    "Settings": settings
}

pages[section]()
