"""Consistent Plotly charts for the dashboard."""
import plotly.express as px
import streamlit as st

COLORS = ["#818cf8", "#38bdf8", "#a78bfa", "#34d399", "#fb923c"]


def distribution(data, column, title):
    if data.empty:
        st.info("No records to chart yet.")
        return
    counts = data[column].astype(str).value_counts().rename_axis(column).reset_index(name="Count")
    figure = px.bar(counts, x=column, y="Count", title=title,
                    color_discrete_sequence=COLORS)
    show(figure)


def show(figure):
    figure.update_layout(template="plotly_dark", paper_bgcolor="rgba(0,0,0,0)",
                         plot_bgcolor="rgba(0,0,0,0)", margin=dict(l=12, r=12, t=48, b=12))
    st.plotly_chart(figure, width='stretch')


def trend(data):
    if data.empty:
        st.info("No records to chart yet.")
        return
    counts = data.groupby(data["created_at"].dt.date).size().reset_index(name="Errors")
    show(px.line(counts, x="created_at", y="Errors", title="Errors created by day",
                 markers=True, color_discrete_sequence=COLORS))
