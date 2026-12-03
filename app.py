from dash import Dash, dcc, html, Input, Output
from flask import send_from_directory
import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import statsmodels.api as sm

LATEX_FONT = '"Computer Modern Serif", serif'

df = pd.read_csv("projects.csv")

for column in ["category", "description", "pdf", "github"]:
    if column not in df.columns:
        df[column] = ""

df["date"] = pd.to_datetime({
    "year": df["year"],
    "month": df["month"],
    "day": 1
})

first_date = df["date"].min()
df["date_num"] = (df["date"] - first_date).dt.days / 365.25

PDF_FILES = {
    "Parliamentary Speech Analysis": "one_voice_no_speaker_linguistics.pdf",
    "Does Anti-Capitalist Discourse Influence Lyrics Attention in French Rap?": "rap-anticapitalist_sdd.pdf",
    "Qui écrit qui ? Mise en scène des personnages et genre de l’auteur.": "qui-ecrit-qui_tall.pdf",
    "Are older paintings more colorful?": "paintings-color_sdd.pdf",
    "What Explains Wealth Variations among Colonized Countries?": "colonized-country-gdp_sdd.pdf",
}


def clean_url(value):
    if pd.isna(value):
        return None

    value = str(value).strip()

    if not value:
        return None

    value = value.replace("\\", "/")

    if value.startswith(("http://", "https://", "/")):
        return value

    if value.startswith(("github.com/", "www.")):
        return "https://" + value

    return "/" + value


def get_pdf_url(project):
    value = project.get("pdf", "")

    if pd.isna(value):
        return None

    value = str(value).strip()

    if not value or value.lower() == "no":
        return None

    if value.lower() == "yes":
        filename = PDF_FILES.get(project["title"])

        if filename:
            return f"/pdf_rapports/{filename}"

        return None

    return clean_url(value)


def text_or_empty(value):
    if pd.isna(value):
        return ""

    return str(value)


app = Dash(__name__)
server = app.server
app.title = "Portfolio"


@server.route("/pdf_rapports/<path:filename>")
def serve_pdf(filename):
    return send_from_directory("pdf_rapports", filename)


variables = {
    "humanities": "Humanities",
    "computation": "Data / Computation",
    "hours": "Time spent",
    "date": "Date",
}


app.layout = html.Div([
    html.Header([
        html.Div(
            "PORTFOLIO",
            className="portfolio-label",
        ),
        html.H1(
            "Arno De Sousa-Kornhauser",
            className="main-title",
        ),
        html.P(
            "Humanities, data, and computation.",
            className="subtitle",
        ),
    ], className="header"),

    html.Div([
        html.H2(
            "Explore my work",
            className="section-title",
        ),
        html.P(
            "Choose two dimensions. Each point represents a project.",
            className="section-description",
        ),
    ], className="graph-intro"),

    html.Div([
        html.Div([
            html.Label(
                "X axis",
                className="axis-label",
            ),
            dcc.Dropdown(
                id="x-variable",
                options=[
                    {"label": label, "value": variable}
                    for variable, label in variables.items()
                ],
                value="humanities",
                clearable=False,
                className="axis-dropdown",
            ),
        ], className="axis-block"),

        html.Div([
            html.Label(
                "Y axis",
                className="axis-label",
            ),
            dcc.Dropdown(
                id="y-variable",
                options=[
                    {"label": label, "value": variable}
                    for variable, label in variables.items()
                ],
                value="computation",
                clearable=False,
                className="axis-dropdown",
            ),
        ], className="axis-block"),
    ], className="axis-controls"),

    dcc.Graph(
        id="project-scatter",
        config={
            "displayModeBar": False,
            "scrollZoom": False,
        },
        className="project-graph",
    ),

    html.Div([
        html.Span("Bubble size = time spent."),
        html.Span(
            " Click a project to explore it.",
            className="graph-instruction",
        ),
    ], className="graph-note"),

    html.Div(id="project-detail"),
], className="page")


@app.callback(
    Output("project-scatter", "figure"),
    Input("x-variable", "value"),
    Input("y-variable", "value"),
)
def update_graph(x, y):
    fig = px.scatter(
        df,
        x=x,
        y=y,
        size="hours",
        size_max=28,
        hover_name="title",
        custom_data=["title"],
        hover_data={
            "category": True,
            "date": "|%B %Y",
            "humanities": True,
            "computation": True,
            "hours": True,
            "date_num": False,
            "year": False,
            "month": False,
        },
    )

    x_values = df["date_num"] if x == "date" else df[x]
    y_values = df["date_num"] if y == "date" else df[y]

    regression_data = pd.DataFrame({
        "x": x_values,
        "y": y_values,
    }).dropna()

    if len(regression_data) >= 3 and regression_data["x"].nunique() > 1:
        X = sm.add_constant(regression_data["x"])
        model = sm.OLS(regression_data["y"], X).fit()

        beta = model.params["x"]
        r_squared = model.rsquared
        p_value = model.pvalues["x"]

        x_line_num = np.linspace(
            regression_data["x"].min(),
            regression_data["x"].max(),
            100,
        )

        y_line_num = model.params["const"] + beta * x_line_num

        if x == "date":
            x_line = first_date + pd.to_timedelta(
                x_line_num * 365.25,
                unit="D",
            )
        else:
            x_line = x_line_num

        if y == "date":
            y_line = first_date + pd.to_timedelta(
                y_line_num * 365.25,
                unit="D",
            )
        else:
            y_line = y_line_num

        fig.add_trace(
            go.Scatter(
                x=x_line,
                y=y_line,
                mode="lines",
                line={
                    "width": 1.5,
                    "dash": "dash",
                    "color": "#777",
                },
                hoverinfo="skip",
                name="OLS",
            )
        )

        p_text = "p < 0.001" if p_value < 0.001 else f"p = {p_value:.3f}"

        fig.add_annotation(
            x=0.02,
            y=0.98,
            xref="paper",
            yref="paper",
            text=f"R² = {r_squared:.3f}   ·   {p_text}   ·   N = {len(regression_data)}",
            showarrow=False,
            xanchor="left",
            yanchor="top",
            font={
                "family": LATEX_FONT,
                "size": 15,
                "color": "#333",
            },
        )

    if len(fig.data) > 0:
        fig.data[0].update(
            marker={
                "color": "#1d1d1d",
                "opacity": 0.78,
                "line": {
                    "color": "#ffffff",
                    "width": 1,
                },
            }
        )

    fig.update_layout(
        template="simple_white",
        height=650,
        margin={
            "l": 70,
            "r": 30,
            "t": 50,
            "b": 70,
        },
        font={
            "family": LATEX_FONT,
            "size": 15,
            "color": "#222",
        },
        hoverlabel={
            "font": {
                "family": LATEX_FONT,
                "size": 14,
            }
        },
        showlegend=False,
        clickmode="event+select",
        paper_bgcolor="white",
        plot_bgcolor="white",
    )

    fig.update_xaxes(
        title=variables[x],
        showline=True,
        linewidth=1,
        linecolor="#555",
        showgrid=False,
        zeroline=False,
        ticks="outside",
    )

    fig.update_yaxes(
        title=variables[y],
        showline=True,
        linewidth=1,
        linecolor="#555",
        showgrid=False,
        zeroline=False,
        ticks="outside",
    )

    if x in ["humanities", "computation"]:
        fig.update_xaxes(
            range=[0, 10.5],
            tickvals=[0, 2, 4, 6, 8, 10],
        )

    if y in ["humanities", "computation"]:
        fig.update_yaxes(
            range=[0, 10.5],
            tickvals=[0, 2, 4, 6, 8, 10],
        )

    if x == "date":
        fig.update_xaxes(
            title="Time",
            tickformat="%b %Y",
            dtick="M3",
        )

    if y == "date":
        fig.update_yaxes(
            title="Time",
            tickformat="%b %Y",
            dtick="M3",
        )

    return fig


@app.callback(
    Output("project-detail", "children"),
    Input("project-scatter", "clickData"),
)
def show_project(click_data):
    if click_data is None:
        return html.Div([
            html.Div(
                "SELECTED PROJECT",
                className="project-label",
            ),
            html.P(
                "Select a point above to open a project.",
                className="empty-project-text",
            ),
        ], className="empty-project")

    title = click_data["points"][0]["customdata"][0]
    project = df[df["title"] == title].iloc[0]

    pdf_url = get_pdf_url(project)
    github_url = clean_url(project.get("github", ""))

    actions = []

    if pdf_url:
        actions.append(
            html.A(
                "Read PDF  ↗",
                href=pdf_url,
                target="_blank",
                rel="noopener noreferrer",
                className="project-button",
            )
        )

    if github_url:
        actions.append(
            html.A(
                "GitHub  ↗",
                href=github_url,
                target="_blank",
                rel="noopener noreferrer",
                className="project-button",
            )
        )

    date_text = project["date"].strftime("%B %Y")

    metadata = (
        f"{project['category']}"
        f"  ·  {date_text}"
        f"  ·  {project['hours']:g} hours"
    )

    project_info = html.Div([
        html.Div(
            "SELECTED PROJECT",
            className="project-label",
        ),

        html.H2(
            project["title"],
            className="project-title",
        ),

        html.Div(
            metadata,
            className="project-metadata",
        ),

        html.P(
            text_or_empty(project["description"]),
            className="project-description",
        ),

        html.Div(
            actions if actions else html.Span(
                "No external material yet.",
                className="no-material",
            )
        ),

        html.Div([
            html.Div(
                "Humanities",
                className="project-score-label",
            ),
            html.Div(
                f"{project['humanities']} / 10",
                className="project-score",
            ),
            html.Div(
                "Data / Computation",
                className="project-score-label",
            ),
            html.Div(
                f"{project['computation']} / 10",
                className="project-score project-score-last",
            ),
        ], className="project-scores"),
    ], className="project-info")

    if pdf_url:
        pdf_viewer = html.Div([
            html.Div(
                "DOCUMENT",
                className="document-label",
            ),
            html.Iframe(
                src=pdf_url,
                className="pdf-frame",
            ),
        ], className="pdf-viewer")
    else:
        pdf_viewer = html.Div()

    return html.Div([
        project_info,
        pdf_viewer,
    ], className="project-container")


if __name__ == "__main__":
    app.run(debug=True)