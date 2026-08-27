from dash import Dash, dcc, html, Input, Output
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
import statsmodels.api as sm


# ==================================================
# CONFIG
# ==================================================

LATEX_FONT = '"Computer Modern Serif", serif'

COMPUTER_MODERN_CSS = (
    "https://cdn.jsdelivr.net/gh/"
    "bitmaks/cm-web-fonts@latest/fonts.css"
)


# ==================================================
# DATA
# ==================================================

df = pd.read_csv("projects.csv")


# Optional columns
# This avoids errors while you progressively add
# PDF and GitHub links to the CSV.
for column in [
    "category",
    "description",
    "pdf",
    "github",
]:
    if column not in df.columns:
        df[column] = ""


# Real date variable
df["date"] = pd.to_datetime(
    dict(
        year=df["year"],
        month=df["month"],
        day=1,
    )
)


# Numerical time for regressions:
# years since first project
first_date = df["date"].min()

df["date_num"] = (
    (df["date"] - first_date).dt.days
    / 365.25
)


# ==================================================
# HELPERS
# ==================================================

def clean_url(value):
    """
    Converts links stored in the CSV into URLs
    usable by the browser.

    Examples:
    assets/pdfs/project.pdf
        -> /assets/pdfs/project.pdf

    github.com/user/project
        -> https://github.com/user/project
    """

    if pd.isna(value):
        return None

    value = str(value).strip()

    if not value:
        return None

    value = value.replace("\\", "/")

    if value.startswith(
        ("http://", "https://", "/")
    ):
        return value

    if value.startswith(
        ("github.com/", "www.")
    ):
        return "https://" + value

    return "/" + value


# ==================================================
# APP
# ==================================================

app = Dash(
    __name__,
    external_stylesheets=[
        COMPUTER_MODERN_CSS
    ],
)

app.title = "Portfolio"
server = app.server

# ==================================================
# VARIABLES
# ==================================================

variables = {
    "humanities": "Humanities",
    "computation": "Data / Computation",
    "hours": "Time spent",
    "date": "Date",
}


# ==================================================
# COMMON STYLES
# ==================================================

page_style = {
    "maxWidth": "1100px",
    "margin": "0 auto",
    "padding": "50px 35px 100px 35px",
    "fontFamily": LATEX_FONT,
    "color": "#171717",
}


button_style = {
    "display": "inline-block",
    "padding": "10px 18px",
    "border": "1px solid #222",
    "borderRadius": "2px",
    "textDecoration": "none",
    "color": "#171717",
    "fontFamily": LATEX_FONT,
    "fontSize": "16px",
    "marginRight": "10px",
    "marginBottom": "10px",
}


# ==================================================
# LAYOUT
# ==================================================

app.layout = html.Div(
    [

        # ------------------------------------------
        # HEADER
        # ------------------------------------------

        html.Header(
            [
                html.Div(
                    "PORTFOLIO",
                    style={
                        "fontSize": "13px",
                        "letterSpacing": "0.14em",
                        "marginBottom": "20px",
                    },
                ),

                html.H1(
                    "Projects",
                    style={
                        "fontFamily": LATEX_FONT,
                        "fontSize": "48px",
                        "fontWeight": "normal",
                        "margin": "0 0 10px 0",
                    },
                ),

                html.P(
                    "Humanities, data, and computation.",
                    style={
                        "fontSize": "20px",
                        "margin": "0",
                        "color": "#555",
                    },
                ),
            ],
            style={
                "marginBottom": "55px",
            },
        ),


        # ------------------------------------------
        # INTRO TO GRAPH
        # ------------------------------------------

        html.Div(
            [
                html.H2(
                    "Explore my work",
                    style={
                        "fontWeight": "normal",
                        "fontSize": "28px",
                        "marginBottom": "8px",
                    },
                ),

                html.P(
                    "Choose two dimensions. "
                    "Each point represents a project.",
                    style={
                        "fontSize": "16px",
                        "color": "#666",
                        "marginTop": "0",
                    },
                ),
            ],
            style={
                "marginBottom": "30px",
            },
        ),


        # ------------------------------------------
        # AXIS CONTROLS
        # ------------------------------------------

        html.Div(
            [
                html.Div(
                    [
                        html.Label(
                            "X axis",
                            style={
                                "display": "block",
                                "fontSize": "14px",
                                "marginBottom": "8px",
                            },
                        ),

                        dcc.Dropdown(
                            id="x-variable",

                            options=[
                                {
                                    "label": label,
                                    "value": variable,
                                }
                                for variable, label
                                in variables.items()
                            ],

                            value="humanities",

                            clearable=False,

                            style={
                                "fontFamily": LATEX_FONT,
                            },
                        ),
                    ],

                    style={
                        "flex": "1 1 300px",
                        "minWidth": "0",
                    },
                ),


                html.Div(
                    [
                        html.Label(
                            "Y axis",
                            style={
                                "display": "block",
                                "fontSize": "14px",
                                "marginBottom": "8px",
                            },
                        ),

                        dcc.Dropdown(
                            id="y-variable",

                            options=[
                                {
                                    "label": label,
                                    "value": variable,
                                }
                                for variable, label
                                in variables.items()
                            ],

                            value="computation",

                            clearable=False,

                            style={
                                "fontFamily": LATEX_FONT,
                            },
                        ),
                    ],

                    style={
                        "flex": "1 1 300px",
                        "minWidth": "0",
                    },
                ),
            ],

            style={
                "display": "flex",
                "flexWrap": "wrap",
                "gap": "30px",
                "marginBottom": "10px",
            },
        ),


        # ------------------------------------------
        # GRAPH
        # ------------------------------------------

        dcc.Graph(
            id="project-scatter",

            config={
                "displayModeBar": False,
                "scrollZoom": False,
            },

            style={
                "marginTop": "10px",
            },
        ),


        html.Div(
            [
                html.Span(
                    "Bubble size = time spent."
                ),

                html.Span(
                    " Click a project to explore it.",
                    style={
                        "fontStyle": "italic",
                    },
                ),
            ],

            style={
                "fontSize": "14px",
                "color": "#777",
                "marginTop": "-20px",
                "marginBottom": "70px",
            },
        ),


        # ------------------------------------------
        # SELECTED PROJECT
        # ------------------------------------------

        html.Div(
            id="project-detail",
        ),

    ],

    style=page_style,
)


# ==================================================
# GRAPH CALLBACK
# ==================================================

@app.callback(
    Output(
        "project-scatter",
        "figure",
    ),

    Input(
        "x-variable",
        "value",
    ),

    Input(
        "y-variable",
        "value",
    ),
)
def update_graph(x, y):


    # ----------------------------------------------
    # SCATTER
    # ----------------------------------------------

    fig = px.scatter(
        df,

        x=x,
        y=y,

        size="hours",
        size_max=28,

        hover_name="title",

        custom_data=[
            "title"
        ],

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


    # ----------------------------------------------
    # DATA USED FOR REGRESSION
    # ----------------------------------------------

    if x == "date":
        x_values = df["date_num"]
    else:
        x_values = df[x]


    if y == "date":
        y_values = df["date_num"]
    else:
        y_values = df[y]


    regression_data = pd.DataFrame(
        {
            "x": x_values,
            "y": y_values,
        }
    ).dropna()


    # ----------------------------------------------
    # OLS
    # ----------------------------------------------

    if (
        len(regression_data) >= 3
        and regression_data["x"].nunique() > 1
    ):

        X = sm.add_constant(
            regression_data["x"]
        )

        model = sm.OLS(
            regression_data["y"],
            X,
        ).fit()


        beta = model.params["x"]
        r_squared = model.rsquared
        p_value = model.pvalues["x"]


        # ------------------------------------------
        # REGRESSION LINE
        # ------------------------------------------

        x_line_num = np.linspace(
            regression_data["x"].min(),
            regression_data["x"].max(),
            100,
        )


        y_line_num = (
            model.params["const"]
            + beta * x_line_num
        )


        # Convert numerical X back to date
        if x == "date":

            x_line = (
                first_date
                + pd.to_timedelta(
                    x_line_num * 365.25,
                    unit="D",
                )
            )

        else:

            x_line = x_line_num


        # Convert numerical Y back to date
        if y == "date":

            y_line = (
                first_date
                + pd.to_timedelta(
                    y_line_num * 365.25,
                    unit="D",
                )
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


        # ------------------------------------------
        # REGRESSION STATS
        # ------------------------------------------

        if p_value < 0.001:

            p_text = "p < 0.001"

        else:

            p_text = (
                f"p = {p_value:.3f}"
            )


        stats_text = (
            f"R² = {r_squared:.3f}"
            f"   ·   {p_text}"
            f"   ·   N = {len(regression_data)}"
        )


        fig.add_annotation(
            x=0.02,
            y=0.98,

            xref="paper",
            yref="paper",

            text=stats_text,

            showarrow=False,

            xanchor="left",
            yanchor="top",

            font={
                "family": LATEX_FONT,
                "size": 15,
                "color": "#333",
            },
        )


    # ==================================================
    # SCATTER STYLE
    # ==================================================

    # Only alter the point trace,
    # not the regression line
    if len(fig.data) > 0:

        fig.data[0].update(
            marker={
                "color": "#1d1d1d",
                "opacity": 0.78,

                "line": {
                    "color": "#ffffff",
                    "width": 1,
                },
            },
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
            },
        },

        showlegend=False,

        clickmode="event+select",

        paper_bgcolor="white",
        plot_bgcolor="white",
    )


    # ----------------------------------------------
    # AXIS STYLE
    # ----------------------------------------------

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


    # ----------------------------------------------
    # 0–10 VARIABLES
    # ----------------------------------------------

    if x in [
        "humanities",
        "computation",
    ]:

        fig.update_xaxes(
            range=[0, 10.5],
            tickvals=[
                0,
                2,
                4,
                6,
                8,
                10,
            ],
        )


    if y in [
        "humanities",
        "computation",
    ]:

        fig.update_yaxes(
            range=[0, 10.5],
            tickvals=[
                0,
                2,
                4,
                6,
                8,
                10,
            ],
        )


    # ----------------------------------------------
    # TIME AXIS
    # ----------------------------------------------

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


# ==================================================
# PROJECT CALLBACK
# ==================================================

@app.callback(
    Output(
        "project-detail",
        "children",
    ),

    Input(
        "project-scatter",
        "clickData",
    ),
)
def show_project(click_data):


    # ----------------------------------------------
    # NOTHING SELECTED
    # ----------------------------------------------

    if click_data is None:

        return html.Div(
            [
                html.Div(
                    "SELECTED PROJECT",
                    style={
                        "fontSize": "12px",
                        "letterSpacing": "0.12em",
                        "marginBottom": "15px",
                    },
                ),

                html.P(
                    "Select a point above to open a project.",
                    style={
                        "fontSize": "20px",
                        "color": "#777",
                    },
                ),
            ],

            style={
                "borderTop": "1px solid #bbb",
                "paddingTop": "30px",
            },
        )


    # ----------------------------------------------
    # FIND PROJECT
    # ----------------------------------------------

    title = (
        click_data["points"][0]
        ["customdata"][0]
    )


    project = df[
        df["title"] == title
    ].iloc[0]


    pdf_url = clean_url(
        project["pdf"]
    )


    github_url = clean_url(
        project["github"]
    )


    # ----------------------------------------------
    # ACTION BUTTONS
    # ----------------------------------------------

    actions = []


    if pdf_url:

        actions.append(
            html.A(
                "Read PDF  ↗",

                href=pdf_url,

                target="_blank",

                rel="noopener noreferrer",

                style=button_style,
            )
        )


    if github_url:

        actions.append(
            html.A(
                "GitHub  ↗",

                href=github_url,

                target="_blank",

                rel="noopener noreferrer",

                style=button_style,
            )
        )


    # ----------------------------------------------
    # METADATA
    # ----------------------------------------------

    date_text = (
        project["date"]
        .strftime("%B %Y")
    )


    metadata = (
        f"{project['category']}"
        f"  ·  {date_text}"
        f"  ·  {project['hours']} hours"
    )


    # ----------------------------------------------
    # LEFT SIDE
    # ----------------------------------------------

    project_info = html.Div(
        [

            html.Div(
                "SELECTED PROJECT",
                style={
                    "fontSize": "12px",
                    "letterSpacing": "0.12em",
                    "marginBottom": "18px",
                },
            ),


            html.H2(
                project["title"],

                style={
                    "fontSize": "34px",
                    "fontWeight": "normal",
                    "lineHeight": "1.15",
                    "margin": "0 0 12px 0",
                },
            ),


            html.Div(
                metadata,

                style={
                    "fontSize": "15px",
                    "color": "#777",
                    "marginBottom": "30px",
                },
            ),


            html.P(
                project["description"],

                style={
                    "fontSize": "18px",
                    "lineHeight": "1.6",
                    "marginBottom": "30px",
                },
            ),


            html.Div(
                actions
                if actions
                else html.Span(
                    "No external material yet.",
                    style={
                        "color": "#888",
                        "fontStyle": "italic",
                    },
                )
            ),


            html.Div(
                [
                    html.Div(
                        "Humanities",
                        style={
                            "color": "#777",
                        },
                    ),

                    html.Div(
                        f"{project['humanities']} / 10",
                        style={
                            "fontSize": "20px",
                            "marginBottom": "15px",
                        },
                    ),


                    html.Div(
                        "Data / Computation",
                        style={
                            "color": "#777",
                        },
                    ),

                    html.Div(
                        f"{project['computation']} / 10",
                        style={
                            "fontSize": "20px",
                        },
                    ),
                ],

                style={
                    "marginTop": "40px",
                },
            ),
        ],

        style={
            "flex": "1 1 260px",
            "minWidth": "0",
        },
    )


    # ----------------------------------------------
    # PDF VIEWER
    # ----------------------------------------------

    if pdf_url:

        pdf_viewer = html.Div(
            [
                html.Div(
                    "DOCUMENT",

                    style={
                        "fontSize": "12px",
                        "letterSpacing": "0.12em",
                        "marginBottom": "12px",
                    },
                ),

                html.Iframe(
                    src=pdf_url,

                    style={
                        "width": "100%",
                        "height": "600px",
                        "border": "1px solid #ccc",
                    },
                ),
            ],

            style={
                "flex": "2 1 520px",
                "minWidth": "0",
            },
        )


    else:

        pdf_viewer = html.Div()


    # ----------------------------------------------
    # COMPLETE PROJECT VIEW
    # ----------------------------------------------

    return html.Div(
        [
            project_info,
            pdf_viewer,
        ],

        style={
            "display": "flex",
            "flexWrap": "wrap",
            "gap": "55px",

            "borderTop": "1px solid #999",

            "paddingTop": "35px",
            "marginTop": "10px",
        },
    )


# ==================================================
# RUN
# ==================================================

if __name__ == "__main__":
    app.run(debug=True)