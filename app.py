from dash import Dash, dcc, html, Input, Output, State, no_update, ctx, ALL
from flask import send_from_directory
from werkzeug.utils import safe_join
from urllib.parse import quote, urlsplit
import json
import os
import numpy as np
import pandas as pd
import plotly.graph_objects as go
from scipy.stats import linregress

PLOT_FONT = "Insitu, Helvetica, sans-serif"
PAPER = "#ffffff"
INK = "#202020"
ACCENT = "#807500"
THEME_BUTTON = "I want a Claude website, this one is too human"

# Replace these placeholder contact links with your own.
LINKEDIN_URL = "https://www.linkedin.com/in/arno-de-sousa-kornhauser-a9399b309/"
EMAIL_URL = "mailto:arno.desousakornhauser@psl.eu"
GITHUB_URL = "https://github.com/arnoelpablito"

df = pd.read_csv("projects.csv")
df.columns = df.columns.str.strip()
for column in ["category", "description", "pdf", "ipynb", "github_link"]:
    if column not in df.columns:
        df[column] = ""

df["date"] = pd.to_datetime({"year": df["year"], "month": df["month"], "day": 1})
df["date_num"] = df["year"] * 12 + df["month"] - 1

PDF_FILES = {
    "Parliamentary Speech Analysis": "one_voice_no_speaker_linguistics.pdf",
    "Enunciative Effacement in French Far-Right Parliamentary Speech (2017–2022)": "one_voice_no_speaker_linguistics.pdf",
    "Does Anti-Capitalist Discourse Influence Lyrics Attention in French Rap?": "rap-anticapitalist_sdd.pdf",
    "Qui écrit qui ? Mise en scène des personnages et genre de l’auteur.": "qui-ecrit-qui_tall.pdf",
    "Are older paintings more colorful?": "paintings-color_sdd.pdf",
    "What Explains Wealth Variations among Colonized Countries?": "colonized-country-gdp_sdd.pdf",
}


def clean_url(value):
    if pd.isna(value):
        return None
    value = str(value).strip().replace("\\", "/")
    if not value:
        return None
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
        return f"/pdf_rapports/{filename}" if filename else None
    return clean_url(value)


def get_github_url(project):
    value = text_or_empty(project["github_link"]).strip()
    if value.startswith(("github.com/", "www.github.com/")):
        value = "https://" + value
    try:
        url = urlsplit(value)
        return value if url.scheme in ("http", "https") and url.netloc else None
    except ValueError:
        return None


def notebook_path(project):
    value = text_or_empty(project["ipynb"]).strip().replace("\\", "/")
    if value.startswith("ipynb/"):
        value = value[len("ipynb/"):]
    if not value.lower().endswith(".ipynb"):
        return None
    path = safe_join("ipynb", value)
    return path if path and os.path.isfile(path) else None


def get_notebook_url(project):
    value = text_or_empty(project["ipynb"]).strip()
    try:
        url = urlsplit(value)
        if url.scheme in ("http", "https") and url.netloc:
            return value
    except ValueError:
        return None
    path = notebook_path(project)
    return "/ipynb/" + quote(os.path.relpath(path, "ipynb").replace(os.sep, "/")) if path else None


def text_or_empty(value):
    return "" if pd.isna(value) else str(value)


# Keep missing resource links as None, including with pandas 3 string inference.
for column, getter in [("pdf_url", get_pdf_url), ("github_url", get_github_url), ("notebook_url", get_notebook_url)]:
    df[column] = pd.Series([getter(project) for _, project in df.iterrows()], index=df.index, dtype=object)

app = Dash(__name__)
server = app.server
app.title = "Arno De Sousa-Kornhauser"

# Images used in the hover preview. Projects without an image keep the black banner.
PROJECT_IMAGES = {
    'Analyse des conséquences financiere dans le marché des autographes': 'autographes.jpg',
    'Lien entre décisions juridique et médias dans la caractérisition des auteurs de delit d’initié aux USA': 'insider.jpg',
    'Relations entre cinéma et rap francais': 'cinema.jpg',
    'Base de données des notes de frais des élus francais': 'frais.jpg',
    'Enunciative Effacement in French Far-Right Parliamentary Speech (2017–2022)': 'mlp.jpg',
    'Does Anti-Capitalist Discourse Influence Lyrics Attention in French Rap?': 'arsenik.jpg',
    'Identify character movement in the novel': 'tdm.jpg',
    'Qui écrit qui ? Mise en scène des personnages et genre de l’auteur.': 'zola.jpeg',
    'Predicting bike rental demand from weather and calendar features': 'bikes.jpg',
    'Can we predict the score of a video game based on its Steam page?': 'games.jpg',
    'PSLove': 'psllove.png',
    'Are older paintings more colorful?': 'peinture.png',
    'What Explains Wealth Variations among Colonized Countries?': 'pib.jpg',
    'Does higher air pollution increase respiratory disease fatalities?': 'pollution.jpg',
}

# First-paint loading curtain: inline CSS so it does not wait for the assets stylesheet.
LOADING_CSS = """
<style>
#theme-toggle[hidden] { display: none !important; }
#view-toggle:not(.is-unlocked), #timeline-toggle:not(.is-unlocked) { display: none !important; }
#view-toggle.is-unlocked, #timeline-toggle.is-unlocked { animation: graph-button-reveal 200ms ease-out; }
@keyframes graph-button-reveal { from { opacity: 0; } to { opacity: 1; } }
@media (prefers-reduced-motion: reduce) {
    #view-toggle.is-unlocked, #timeline-toggle.is-unlocked { animation: none; }
}
#loading-curtain {
    position: fixed; inset: 0; z-index: 2147483647;
    display: grid; grid-template-columns: repeat(8, minmax(0, 1fr));
    overflow: hidden; pointer-events: auto;
}
#loading-curtain .loading-stripe {
    background: #000; transform: translateY(0);
    transition: transform 380ms cubic-bezier(.76, 0, .24, 1);
    transition-delay: calc(var(--stripe) * 25ms);
}
#loading-curtain .loading-stripe:nth-child(even) { background: #efff00; }
#loading-curtain.is-revealing .loading-stripe:nth-child(odd) { transform: translateY(-101%); }
#loading-curtain.is-revealing .loading-stripe:nth-child(even) { transform: translateY(101%); }
@media (prefers-reduced-motion: reduce) {
    #loading-curtain .loading-stripe { transition: none; }
}
</style>
<noscript><style>#loading-curtain { display: none; }</style></noscript>
"""
LOADING_HTML = '<div id="loading-curtain" aria-hidden="true">' + ''.join(
    f'<div class="loading-stripe" style="--stripe:{i}"></div>' for i in range(8)
) + '</div>'
LOADING_SCRIPT = """
<script>
(function () {
    const curtain = document.getElementById('loading-curtain');
    if (!curtain) return;
    const started = performance.now();
    let polling, watchdog, revealing = false;

    function reveal() {
        if (revealing) return;
        revealing = true;
        clearInterval(polling);
        clearTimeout(watchdog);
        if (window.matchMedia('(prefers-reduced-motion: reduce)').matches) {
            curtain.remove();
            return;
        }
        // Two frames ensure the initial stripes have been painted before the transition.
        requestAnimationFrame(() => requestAnimationFrame(() => {
            curtain.classList.add('is-revealing');
            setTimeout(() => curtain.remove(), 580);
        }));
    }

    function checkReady() {
        const elapsed = performance.now() - started;
        const page = document.getElementById('portfolio-page');
        const plot = document.querySelector('#project-scatter .js-plotly-plot, #project-scatter.js-plotly-plot');
        const ready = plot?._fullLayout && plot.data?.[0]?.customdata?.length && plot.getClientRects().length;
        if (elapsed >= 180 && page && ready && document.fonts?.status !== 'loading') reveal();
        // Do not block a mounted page indefinitely if Plotly or a font fails.
        else if (elapsed >= 5000 && page) reveal();
    }

    polling = setInterval(checkReady, 40);
    watchdog = setTimeout(reveal, 15000);
    checkReady();
})();
</script>
"""
app.index_string = app.index_string.replace("</head>", LOADING_CSS + "</head>").replace(
    "{%app_entry%}", LOADING_HTML + LOADING_SCRIPT + "{%app_entry%}"
)

# Keep the camera upright, with bounded elevation and unrestricted horizontal rotation.
app.index_string = app.index_string.replace("</body>", """
<script>
(function () {
    let drag = null;
    let frame = null;
    let pending = null;
    let updating = false;
    let inFlight = null;
    const minElevation = 0;
    const maxElevation = Math.PI / 2 - Math.PI / 360; // 89.5 degrees: avoid a singular camera.
    let suppressClick = false;
    const clickBound = new WeakSet();
    const plotSelector = '#project-scatter .js-plotly-plot, #project-scatter.js-plotly-plot, #data-scatter .js-plotly-plot, #data-scatter.js-plotly-plot, #humanities-scatter .js-plotly-plot, #humanities-scatter.js-plotly-plot';
    let hoveredPlot = null;
    let lastView = null;
    let lastTheme = null;
    let selectedTitle = null;
    let detailNode = null;
    let detailObserver = null;
    let claudeTimer = null;
    let returningFromClaude = false;
    const claudeVisitKey = 'portfolio-claude-visited';
    let claudeVisited = false;
    try { claudeVisited = localStorage.getItem(claudeVisitKey) === '1'; } catch (_) {}

    function markClaudeVisited() {
        claudeVisited = true;
        try { localStorage.setItem(claudeVisitKey, '1'); } catch (_) {}
    }

    function updateClaudeButton(theme) {
        const button = document.getElementById('theme-toggle');
        if (button) button.hidden = claudeVisited && !theme;
    }

    function clearClaudeTimer() {
        clearTimeout(claudeTimer);
        claudeTimer = null;
    }

    function startClaudeTimer() {
        clearClaudeTimer();
        claudeTimer = setTimeout(() => {
            claudeTimer = null;
            const page = document.getElementById('portfolio-page');
            const button = document.getElementById('theme-toggle');
            if (!page?.classList.contains('claude-mode') || !button || button.getAttribute('aria-pressed') !== 'true') return;
            returningFromClaude = true;
            button.click(); // Use the existing Dash callback to restore the normal theme and figures.
        }, 20000);
    }

    function showClaudeError() {
        const notice = document.getElementById('claude-error');
        if (notice) notice.hidden = false;
        const scroll = () => window.scrollTo({top: 0, behavior: 'instant'});
        if (document.fullscreenElement) document.exitFullscreen().then(scroll, scroll);
        else scroll();
    }

    document.addEventListener('click', event => {
        if (event.target.closest('#claude-error-close')) {
            const notice = document.getElementById('claude-error');
            if (notice) notice.hidden = true;
        }
        if (event.target.closest('#theme-toggle') && !returningFromClaude) clearClaudeTimer();
    }, true);

    // Preload each image once so the automatic preview can switch smoothly.
    const previewImages = new Map();
    function preloadPreviewImages(plot) {
        const rows = plot.data?.[0]?.customdata;
        if (!rows) return;
        for (const row of rows) {
            const url = row[7];
            if (!url || previewImages.has(url)) continue;
            const image = new Image();
            previewImages.set(url, image);
            image.src = url;
        }
    }

    function hidePreview(plot) {
        if (plot && hoveredPlot !== plot) return;
        hoveredPlot = null;
        const banner = document.getElementById('hover-banner');
        if (banner) banner.classList.remove('is-visible');
    }

    function showPreview(plot, event) {
        if (!plot.getClientRects().length || (drag && drag.moved)) return;
        const point = event && event.points && event.points[0];
        if (!point || point.curveNumber !== 0) { hidePreview(plot); return; }
        const index = point.pointNumber ?? point.pointIndex;
        const trace = plot.data && plot.data[0];
        const data = point.customdata || (trace && trace.customdata && trace.customdata[index]);
        if (!data) { hidePreview(plot); return; }
        const banner = document.getElementById('hover-banner');
        const title = document.getElementById('hover-title');
        const context = document.getElementById('hover-context');
        const dataScore = document.getElementById('hover-data-score');
        const humanitiesScore = document.getElementById('hover-humanities-score');
        if (!banner || !title || !context || !dataScore || !humanitiesScore) return;
        const details = [`${data[3]} hours`];
        if (data[4]) details.push('PDF available');
        title.textContent = data[0];
        if (data[2]) {
            const date = document.createElement('span');
            date.textContent = ` (${data[2]})`;
            date.style.fontWeight = '400';
            date.style.fontSize = '0.9em';
            title.appendChild(date);
        }
        context.textContent = details.join(', ');
        dataScore.textContent = `Data ${data[5]}/10`;
        humanitiesScore.textContent = `Humanities ${data[6]}/10`;
        const imageUrl = data[7];
        if (imageUrl) {
            banner.style.setProperty('--project-preview-image', `url(${JSON.stringify(imageUrl)})`);
            banner.classList.add('has-project-image');
        } else {
            banner.style.removeProperty('--project-preview-image');
            banner.classList.remove('has-project-image');
        }
        hoveredPlot = plot;
        banner.classList.add('is-visible');
    }

    // A real project hover pauses the loop; ten seconds off the points resumes it.
    let intro = null;
    let manualPlot = null;
    let resumeAt = 0;
    let nextIntroStep = 0;
    let restoringIntro = false;

    function stopIntro() {
        if (!intro) return;
        const state = intro;
        intro = null;
        clearTimeout(state.timer);
        state.plots.forEach(item => hidePreview(item.plot));
        // Restore each graph independently, without overwriting a newly switched theme.
        restoringIntro = true;
        state.pending.then(() => Promise.allSettled(state.plots.map(item => {
            const marker = item.plot.data?.[0]?.marker;
            if (!item.plot.isConnected || !item.colors || !Array.isArray(marker?.color) ||
                marker.color.length !== item.colors.length ||
                !marker.color.every((color, i) => color === item.colors[i])) return;
            return Plotly.restyle(item.plot, {
                'marker.color': [item.color], 'marker.line.color': [item.lineColor]
            }, [0]);
        }))).catch(console.error).finally(() => { restoringIntro = false; });
    }

    async function advanceIntro(state) {
        if (intro !== state) return;
        if (document.getElementById('portfolio-page')?.classList.contains('claude-mode')) {
            stopIntro();
            return;
        }
        if (state.plots.some(item => !item.plot.isConnected || !item.plot.getClientRects().length)) {
            stopIntro();
            return;
        }
        if (drag && drag.moved) {
            state.timer = setTimeout(() => advanceIntro(state), 150);
            return;
        }
        // All figures use the same project order; highlight the same row in both 2D views.
        const index = state.indices[nextIntroStep % state.indices.length];
        nextIntroStep = (nextIntroStep + 1) % state.indices.length;
        state.pending = Promise.allSettled(state.plots.map(async item => {
            item.colors = state.data.map((_, i) => i === index ? '#efff00' : item.color);
            const outlines = state.data.map((_, i) => i === index ? '#202020' : item.lineColor);
            await Plotly.restyle(item.plot, {
                'marker.color': [item.colors], 'marker.line.color': [outlines]
            }, [0]);
        }));
        const results = await state.pending;
        if (intro !== state) return;
        if (document.getElementById('portfolio-page')?.classList.contains('claude-mode')) {
            stopIntro();
            return;
        }
        const failed = results.find(result => result.status === 'rejected');
        if (failed) {
            console.error(failed.reason);
            resumeAt = Date.now() + 10000;
            stopIntro();
            return;
        }
        showPreview(state.plots[0].plot, {points: [{curveNumber: 0, pointNumber: index}]});
        state.timer = setTimeout(() => advanceIntro(state), 4000);
    }

    function startIntro() {
        if (document.getElementById('loading-curtain') || lastView === 'timeline' || lastTheme !== false || returningFromClaude || intro || manualPlot || restoringIntro || Date.now() < resumeAt ||
            document.hidden || !window.Plotly || document.fonts?.status === 'loading' ||
            window.matchMedia('(prefers-reduced-motion: reduce)').matches) return;
        const ids = lastView === '2d' ? ['data-scatter', 'humanities-scatter'] : ['project-scatter'];
        const plots = ids.map(id => document.querySelector(`#${id} .js-plotly-plot, #${id}.js-plotly-plot`));
        if (plots.some(plot => !plot?._fullLayout || !plot.data?.[0]?.customdata?.length ||
            !plot.getClientRects().length)) return;
        const rect = plots[0].getBoundingClientRect();
        if (rect.bottom <= 0 || rect.top >= window.innerHeight - Math.min(120, rect.height / 3)) return;
        const data = Array.from(plots[0].data[0].customdata);
        // Preview every project in chronological order, then start again.
        const indices = Array.from(data, (_, i) => i).sort((a, b) => Date.parse(data[a][2]) - Date.parse(data[b][2]));
        const state = {plots: plots.map(plot => ({plot, color: plot.data[0].marker.color,
            lineColor: plot.data[0].marker.line.color, colors: null})), data, indices,
            pending: Promise.resolve(), timer: null};
        intro = state;
        state.timer = setTimeout(() => advanceIntro(state), 650);
    }

    function beginManualHover(plot, event) {
        const point = event?.points?.[0];
        const index = point?.pointNumber ?? point?.pointIndex;
        if (point?.curveNumber !== 0 || !plot.getClientRects().length || (drag && drag.moved) ||
            !(point.customdata || plot.data?.[0]?.customdata?.[index])) return;
        manualPlot = plot;
        stopIntro();
        showPreview(plot, event);
    }

    function endManualHover(plot) {
        if (manualPlot !== plot) return;
        manualPlot = null;
        resumeAt = Date.now() + 10000;
        hidePreview(plot);
    }

    document.addEventListener('visibilitychange', () => {
        if (document.hidden) {
            if (manualPlot) endManualHover(manualPlot);
            stopIntro();
        }
    });

    function scrollToProject() {
        const scroll = () => requestAnimationFrame(() => requestAnimationFrame(() => {
            const detail = document.getElementById('project-detail');
            if (detail && detail.querySelector('.project-container')) {
                detail.scrollIntoView({behavior: 'smooth', block: 'start'});
            }
        }));
        if (document.fullscreenElement && document.fullscreenElement.id === 'plot-column') {
            document.exitFullscreen().then(scroll, scroll);
        } else {
            scroll();
        }
    }

    function resizeVisiblePlots() {
        requestAnimationFrame(() => requestAnimationFrame(() => {
            if (!window.Plotly || !Plotly.Plots) return;
            document.querySelectorAll(plotSelector).forEach(plot => {
                if (plot.getClientRects().length && plot._fullLayout) {
                    Promise.resolve(Plotly.Plots.resize(plot)).catch(console.error);
                }
            });
        }));
    }

    document.addEventListener('click', event => {
        const button = event.target.closest('#fullscreen-toggle');
        if (!button) return;
        const column = document.getElementById('plot-column');
        if (!column) return;
        if (document.fullscreenElement === column) {
            document.exitFullscreen().catch(console.error);
        } else if (column.requestFullscreen) {
            column.requestFullscreen().catch(error => {
                console.error(error);
                button.title = 'Fullscreen unavailable in this browser';
            });
        }
    });

    document.addEventListener('fullscreenchange', () => {
        const active = document.fullscreenElement?.id === 'plot-column';
        const button = document.getElementById('fullscreen-toggle');
        if (button) {
            button.textContent = active ? '×' : '⛶';
            const label = active ? 'Exit fullscreen (Esc)' : 'Fullscreen graph';
            button.title = label;
            button.setAttribute('aria-label', label);
            button.setAttribute('aria-pressed', String(active));
        }
        if (!intro && !manualPlot) hidePreview();
        resizeVisiblePlots();
    });

    const fontRedrawn = new WeakSet();
    let insituReady = false;
    if (document.fonts) {
        document.fonts.load('400 15px Insitu').then(faces => {
            insituReady = faces.length > 0 && faces.every(face => face.status === 'loaded');
        }).catch(() => {});
    }

    // Reveal the graph alternatives progressively, starting after the loading curtain.
    let graphButtonsStarted = null;
    function revealGraphButtons() {
        if (document.getElementById('loading-curtain') || !document.getElementById('portfolio-page')) return;
        const now = performance.now();
        if (graphButtonsStarted === null) graphButtonsStarted = now;
        const elapsed = now - graphButtonsStarted;
        if (elapsed >= 10000) document.getElementById('view-toggle')?.classList.add('is-unlocked');
        if (elapsed >= 20000) document.getElementById('timeline-toggle')?.classList.add('is-unlocked');
    }

    function connectPlots() {
        revealGraphButtons();
        document.querySelectorAll(plotSelector).forEach(plot => {
            bindProjectClick(plot);
            preloadPreviewImages(plot);
            if (insituReady && !fontRedrawn.has(plot) && plot._fullLayout && plot.getClientRects().length &&
                window.Plotly && plot.layout.font?.family?.includes('Insitu')) {
                fontRedrawn.add(plot);
                Promise.resolve(Plotly.redraw(plot)).catch(() => {});
            }
        });
        const page = document.getElementById('portfolio-page');
        const theme = page && page.classList.contains('claude-mode');
        if (page && theme !== lastTheme) {
            if (lastTheme !== null) {
                if (manualPlot) endManualHover(manualPlot);
                stopIntro();
            }
            lastTheme = theme;
            hidePreview();
            clearClaudeTimer();
            if (theme) {
                markClaudeVisited();
                returningFromClaude = false;
                const notice = document.getElementById('claude-error');
                if (notice) notice.hidden = true;
                startClaudeTimer();
            } else {
                resumeAt = 0;
                if (returningFromClaude) showClaudeError();
                returningFromClaude = false;
            }
        }
        if (page) updateClaudeButton(theme);
        const view = document.getElementById('view-2d');
        const timeline = document.getElementById('view-timeline');
        const activeView = timeline && timeline.style.display !== 'none' ? 'timeline' :
            view && view.style.display !== 'none' ? '2d' : '3d';
        if (view && activeView !== lastView) {
            const changed = lastView !== null;
            lastView = activeView;
            if (changed) {
                if (manualPlot) endManualHover(manualPlot);
                stopIntro();
            }
            hidePreview();
            if (changed) requestAnimationFrame(() => requestAnimationFrame(() => {
                if (window.Plotly && Plotly.Plots) {
                    document.querySelectorAll(plotSelector).forEach(plot => {
                        if (plot.getClientRects().length && plot._fullLayout) {
                            Promise.resolve(Plotly.Plots.resize(plot)).catch(() => {});
                        }
                    });
                }
            }));
        }
        const detail = document.getElementById('project-detail');
        if (detail && detail !== detailNode) {
            if (detailObserver) detailObserver.disconnect();
            detailNode = detail;
            detailObserver = new MutationObserver(() => {
                const heading = detail.querySelector('.project-title');
                if (heading) {
                    selectedTitle = heading.textContent;
                    scrollToProject();
                }
            });
            detailObserver.observe(detail, {childList: true, subtree: true, characterData: true});
        }
        startIntro();
    }

    // Dash mounts graphs asynchronously. Bind native Plotly events once ready.
    setInterval(connectPlots, 150);
    connectPlots();

    function bindProjectClick(plot) {
        if (clickBound.has(plot) || typeof plot.on !== 'function') return;
        clickBound.add(plot);
        plot.on('plotly_hover', event => beginManualHover(plot, event));
        plot.on('plotly_unhover', () => endManualHover(plot));
        plot.addEventListener('pointerleave', () => endManualHover(plot));
        plot.on('plotly_click', function (event) {
            const point = event && event.points && event.points[0];
            if (!point || point.curveNumber !== 0 || suppressClick) return;
            // New selections scroll after Dash has rendered the detail.
            const index = point.pointNumber ?? point.pointIndex;
            const data = point.customdata || plot.data[0].customdata[index];
            if (data && data[0] === selectedTitle) scrollToProject();
        });
    }

    document.addEventListener('click', event => {
        const button = event.target.closest('.project-list-title, .timeline-project');
        if (button && (button.dataset.projectTitle || button.textContent) === selectedTitle) scrollToProject();
    });

    function updateCamera() {
        frame = null;
        if (updating || !pending) return;
        const {plot, camera} = pending;
        pending = null;
        if (!plot.isConnected || !plot.getClientRects().length) return;
        updating = true;
        inFlight = {plot, camera};
        Promise.resolve().then(() => Plotly.relayout(plot, {'scene.camera': camera})).catch(console.error).finally(function () {
            updating = false;
            inFlight = null;
            if (pending && frame === null) frame = requestAnimationFrame(updateCamera);
        });
    }

    document.addEventListener('pointerdown', function (event) {
        if (event.button !== 0 || !event.isPrimary) return;
        const plot = event.target.closest(plotSelector);
        if (!plot || !plot.layout) return;
        bindProjectClick(plot);
        suppressClick = false;
        if (!plot.closest('#project-scatter') || !plot.layout.scene || !plot.layout.scene.camera) return;
        const camera = pending?.plot === plot ? pending.camera :
            inFlight?.plot === plot ? inFlight.camera : plot.layout.scene.camera;
        const eye = camera.eye;
        drag = {
            plot, pointer: event.pointerId, startX: event.clientX, startY: event.clientY,
            angle: Math.atan2(eye.y, eye.x), radius: Math.hypot(eye.x, eye.y, eye.z),
            elevation: Math.atan2(eye.z, Math.hypot(eye.x, eye.y)),
            center: camera.center, projection: camera.projection, moved: false
        };
    }, true);

    document.addEventListener('pointermove', function (event) {
        if (!drag || event.pointerId !== drag.pointer) return;
        const dx = event.clientX - drag.startX;
        const dy = event.clientY - drag.startY;
        if (!drag.moved && Math.hypot(dx, dy) < 4) return;
        drag.moved = true;
        suppressClick = true;
        if (manualPlot) endManualHover(manualPlot);
        const angle = drag.angle - dx * 0.008;
        const elevation = Math.max(minElevation, Math.min(maxElevation, drag.elevation - dy * 0.004));
        drag.lastAngle = angle;
        drag.lastElevation = elevation;
        queueCamera(drag, angle, elevation);
    }, true);

    function queueCamera(drag, angle, elevation) {
        const horizontal = drag.radius * Math.cos(elevation);
        pending = {plot: drag.plot, camera: {
            eye: {x: horizontal * Math.cos(angle), y: horizontal * Math.sin(angle), z: drag.radius * Math.sin(elevation)},
            up: {x: 0, y: 0, z: 1}, center: drag.center, projection: drag.projection
        }};
        if (frame === null && !updating) frame = requestAnimationFrame(updateCamera);
    }

    function endDrag(event) {
        if (!drag || event.pointerId !== drag.pointer) return;
        if (drag.moved && event.type === 'pointerup') {
            // Snap near the principal planes, but never interrupt a free rotation.
            const rightAngle = Math.round(drag.lastAngle / (Math.PI / 2)) * (Math.PI / 2);
            const angle = Math.abs(drag.lastAngle - rightAngle) < Math.PI / 36 ? rightAngle : drag.lastAngle;
            const elevation = drag.lastElevation < Math.PI / 36 ? minElevation :
                maxElevation - drag.lastElevation < Math.PI / 36 ? maxElevation : drag.lastElevation;
            queueCamera(drag, angle, elevation);
        }
        drag = null;
    }
    document.addEventListener('pointerup', endDrag, true);
    document.addEventListener('pointercancel', endDrag, true);
})();
</script>
</body>
""")


@server.route("/pdf_rapports/<path:filename>")
def serve_pdf(filename):
    return send_from_directory("pdf_rapports", filename)


@server.route("/ipynb/<path:filename>")
def serve_notebook(filename):
    if not filename.lower().endswith(".ipynb"):
        from flask import abort
        abort(404)
    return send_from_directory("ipynb", filename, as_attachment=True)


def initial_camera():
    return dict(
        eye=dict(x=1.4, y=-1.6, z=1.03),
        up=dict(x=0, y=0, z=1),
        center=dict(x=0, y=0, z=0),
        projection=dict(type="orthographic"),
    )


def linear_trend():
    # Two unweighted OLS fits: Data ~ Time and Humanities ~ Time.
    data = df[["date_num", "computation", "humanities"]].dropna()
    if len(data) < 3 or data["date_num"].nunique() < 2:
        return None
    t = data["date_num"].to_numpy(dtype=float)
    origin = t.min()
    t_line = np.linspace(t.min(), t.max(), 100)
    models = {column: linregress(t - origin, data[column]) for column in ["computation", "humanities"]}
    predicted = {column: model.intercept + model.slope * (t_line - origin) for column, model in models.items()}
    return t_line, predicted["computation"], predicted["humanities"], models, len(data)


trend = linear_trend()


def p_label(p):
    if not np.isfinite(p):
        return "p unavailable"
    return "p < 0.001" if p < 0.001 else f"p = {p:.3f}"


def theme_text(plain, claude):
    return [html.Span(plain, className="plain-copy"), html.Span(claude, className="claude-copy")]


def claude_paragraph(text):
    return html.P(text, className="claude-copy claude-prose")


def regression_explanation(two_d=False):
    plain = (
        "Each line is a regression on time. I wanted to see whether my projects were becoming more quantitative or more focused on the humanities."
        if two_d else
        "The line combines two regressions on time. I wanted to see whether my projects were becoming more quantitative or more focused on the humanities."
    )
    claude = (
        "Two plots. Two perspectives. One interconnected narrative. By thoughtfully disentangling these dimensions, we unlock a more nuanced understanding of my evolving intellectual landscape. Each line is a regression on time."
        if two_d else
        "Every dot tells a story. Every slope sparks a question. By weaving together two linear regressions on time, this visualization invites us to explore the delicate interplay between quantitative rigor and humanistic inquiry."
    )
    return theme_text(plain, claude)


def regression_note():
    children = [
        html.P(theme_text("I love graphs and regressions, so I made both for myself.", "More than a graph. A journey of becoming."), className="personal-note"),
        html.P(regression_explanation(), id="regression-explanation"),
    ]
    if trend is not None:
        _, _, _, models, n = trend
        children.append(html.Table([
            html.Thead(html.Tr([html.Th(""), html.Th("Pts/year"), html.Th("p-value")])),
            html.Tbody([html.Tr([html.Th(label, scope="row"), html.Td(f"{models[column].slope * 12:+.2f}"),
                                html.Td(f"{models[column].pvalue:.3f}" if np.isfinite(models[column].pvalue) else "N/A")])
                        for column, label in [("computation", "Data"), ("humanities", "Humanities")]])
        ], className="regression-table"))
        children.append(html.P(theme_text(
            f"{n} projects. I made this graph for the fun of it, and it has no scientific meaning whatsoever. The Humanities and Data scores are based on two vaguely defined concepts, an entirely subjective assessment, and the questionable judgment of a sample of one: myself.",
            f"{n} projects. Countless possibilities. A gentle note on intentionality: these self-assigned scores are not intended as scientifically meaningful measurements. Rather, they embrace subjectivity as a feature, not a bug. Because not everything that matters can be measured — and not everything we measure matters."
        ), className="small-note"))
    return html.Aside(children, className="regression-note")


def project_custom_data():
    return pd.DataFrame({
        "title": df["title"], "category": df["category"].fillna(""),
        "date": df["date"].dt.strftime("%B %Y"), "hours": df["hours"],
        "report": np.where(df["pdf_url"].notna(), "PDF available", ""),
        "data": df["computation"], "humanities": df["humanities"],
        "image": [app.get_asset_url("images/" + PROJECT_IMAGES[title.strip()])
                  if title.strip() in PROJECT_IMAGES else "" for title in df["title"]],
    }).to_numpy()


def plot_palette(claude):
    if claude:
        return "#fffaf3", "#483429", "#bd6246", "#e4d6c5", "Georgia, serif"
    return PAPER, INK, ACCENT, "#dddddd", PLOT_FONT


def create_graph(claude=False):
    paper, ink, accent, grid, font = plot_palette(claude)
    start = int(df["date_num"].min())
    end = int(df["date_num"].max())
    ticks = np.unique(np.linspace(start, end, 4).round().astype(int)).tolist()
    tick_labels = [pd.Timestamp(year=t // 12, month=t % 12 + 1, day=1).strftime("%b %y") for t in ticks]

    custom_data = project_custom_data()

    fig = go.Figure(go.Scatter3d(
        x=df["date_num"], y=df["computation"], z=df["humanities"],
        mode="markers", customdata=custom_data, name="Projects",
        marker=dict(
            size=df["hours"], sizemode="area",
            sizeref=2 * max(float(df["hours"].max()), 1) / 28**2,
            sizemin=4, color=ink, opacity=0.88,
            symbol=np.where(df["pdf_url"].notna(), "diamond", "circle").tolist(),
            line=dict(color=paper, width=0.8),
        ),
        # Hide Plotly's tooltip but keep hover and click events.
        hoverinfo="none",
    ))

    if trend is not None:
        t_line, data_line, humanities_line, _, _ = trend
        fig.add_trace(go.Scatter3d(
            x=t_line, y=data_line, z=humanities_line, mode="lines",
            line=dict(color=accent, width=3 if claude else 5, dash="dash" if claude else "solid"),
            name="OLS trend", hoverinfo="skip",
        ))

    axis_style = dict(
        showbackground=False, showgrid=True, gridcolor=grid,
        showline=True, linecolor="#777777", zeroline=False,
        ticks="outside", tickfont=dict(size=11 if claude else 13),
    )
    score_axis = dict(range=[0, 10.5], tickvals=[0, 2, 4, 6, 8, 10])

    fig.update_layout(
        template="simple_white", autosize=True,
        margin=dict(l=20, r=20, t=0, b=20),
        font=dict(family=font, size=13 if claude else 15, color=ink),
        hoverlabel=dict(font=dict(family=font, size=14)),
        paper_bgcolor=paper, showlegend=False,
        uirevision="portfolio",
        scene=dict(
            xaxis=dict(**axis_style, title=dict(text=""), tickmode="array", tickvals=ticks,
                       ticktext=tick_labels, range=[start - 1, end + 1]),
            yaxis=dict(**axis_style, **score_axis, title=dict(text="Data", font=dict(size=12 if claude else 14))),
            zaxis=dict(**axis_style, **score_axis, title=dict(text="Humanities", font=dict(size=12 if claude else 14))),
            aspectmode="manual", aspectratio=dict(x=1.5, y=1, z=1),
            camera=initial_camera(), dragmode=False,
        ),
    )
    return fig


def create_2d_graph(column, label, claude=False):
    paper, ink, accent, grid, font = plot_palette(claude)
    start = int(df["date_num"].min())
    end = int(df["date_num"].max())
    ticks = np.unique(np.linspace(start, end, 4).round().astype(int)).tolist()
    tick_labels = [pd.Timestamp(year=t // 12, month=t % 12 + 1, day=1).strftime("%b %y") for t in ticks]
    fig = go.Figure(go.Scatter(
        x=df["date_num"], y=df[column], mode="markers", customdata=project_custom_data(),
        name="Projects", hoverinfo="none",
        marker=dict(
            size=df["hours"], sizemode="area",
            sizeref=2 * max(float(df["hours"].max()), 1) / 28**2,
            sizemin=4, color=ink, opacity=0.88,
            symbol=np.where(df["pdf_url"].notna(), "diamond", "circle").tolist(),
            line=dict(color=paper, width=0.8),
        ),
    ))
    title = label
    if trend is not None:
        t_line, data_line, humanities_line, models, _ = trend
        values = data_line if column == "computation" else humanities_line
        fig.add_trace(go.Scatter(
            x=[t_line[0], t_line[-1]], y=[values[0], values[-1]], mode="lines",
            line=dict(color=accent, width=1.5 if claude else 2.5, dash="dash" if claude else "solid"), name="OLS trend", hoverinfo="skip",
        ))
        title = f"{label}<br>{p_label(models[column].pvalue)}" if not claude else f"{label}<br><sup>{p_label(models[column].pvalue)}</sup>"
    fig.update_layout(
        template="simple_white", autosize=True, margin=dict(l=42, r=24, t=60, b=66),
        font=dict(family=font, size=12 if claude else 14, color=ink), paper_bgcolor=paper,
        plot_bgcolor=paper, showlegend=False, dragmode=False, hovermode="closest",
        title=dict(text=title, x=0.0, xanchor="left", xref="paper", font=dict(size=15)),
        uirevision=column,
    )
    fig.update_xaxes(title="Time", tickmode="array", tickvals=ticks, ticktext=tick_labels, showgrid=False,
                     range=[start - 2, end + 2],
                     fixedrange=True, linecolor="#777", tickangle=-35, automargin=True, tickfont=dict(size=11 if claude else 13), title_standoff=8)
    fig.update_yaxes(range=[0, 11.2], tickvals=[0, 2, 4, 6, 8, 10],
                     gridcolor=grid, showgrid=True, zeroline=False, fixedrange=True, linecolor="#777", automargin=True)
    return fig


def notebook_viewer(project):
    if not text_or_empty(project["notebook_url"]).strip():
        return None
    path = notebook_path(project)
    if not path:
        return None  # External notebooks are available through the project link.
    try:
        with open(path, encoding="utf-8") as file:
            notebook = json.load(file)
        cells = notebook["cells"]
        if not isinstance(cells, list):
            return None
    except (OSError, ValueError, KeyError, TypeError):
        return None  # The download link remains available.

    content = []
    for cell in cells:
        if not isinstance(cell, dict):
            continue
        source = cell.get("source", "")
        if isinstance(source, list):
            source = "".join(str(line) for line in source)
        if not isinstance(source, str) or not source.strip():
            continue
        if cell.get("cell_type") == "code":
            count = cell.get("execution_count")
            label = f"In [{count if count is not None else ' '}]"
            content.append(html.Div([html.Span(label, className="cell-label"), html.Pre(source)], className="notebook-cell"))
        elif cell.get("cell_type") == "markdown":
            content.append(dcc.Markdown(source, className="notebook-markdown", dangerously_allow_html=False))
        elif cell.get("cell_type") == "raw":
            content.append(html.Pre(source, className="notebook-raw"))

    return html.Details([
        html.Summary("View notebook source"),
        html.Div(content or [html.P("This notebook is empty.")], className="notebook-content"),
    ], className="notebook-viewer")


# Self-contained SVG icons: no external images or icon libraries.
RESOURCE_ICONS = {
    "GitHub": '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 16 16" fill="#24292f"><path d="M8 0C3.58 0 0 3.58 0 8c0 3.54 2.29 6.53 5.47 7.59.4.07.55-.17.55-.38 0-.19-.01-.82-.01-1.49-2.01.37-2.53-.49-2.69-.94-.09-.23-.48-.94-.82-1.13-.28-.15-.68-.52-.01-.53.63-.01 1.08.58 1.23.82.72 1.21 1.87.87 2.33.66.07-.52.28-.87.51-1.07-1.78-.2-3.64-.89-3.64-3.95 0-.87.31-1.59.82-2.15-.08-.2-.36-1.02.08-2.12 0 0 .67-.21 2.2.82a7.65 7.65 0 0 1 4 0c1.53-1.04 2.2-.82 2.2-.82.44 1.1.16 1.92.08 2.12.51.56.82 1.27.82 2.15 0 3.07-1.87 3.75-3.65 3.95.29.25.54.73.54 1.48 0 1.07-.01 1.93-.01 2.2 0 .21.15.46.55.38A8.01 8.01 0 0 0 16 8c0-4.42-3.58-8-8-8Z"/></svg>',
    "PDF": '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="#b32929" stroke-width="1.7" stroke-linejoin="round"><path d="M5 2h9l5 5v15H5z M14 2v6h5"/><path d="M7 16c3-1 6-5 5-7-2 0-1 7 5 7-1-3-7-1-10 0z"/></svg>',
    "Notebook": '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="#e46e27" stroke-width="1.8" stroke-linecap="round"><path d="M3 9c4-7 14-7 18 0M3 15c4 7 14 7 18 0"/><circle cx="5" cy="3" r="1" fill="#777" stroke="none"/><circle cx="19" cy="21" r="1.5" fill="#777" stroke="none"/></svg>',
}


CONTACT_ICONS = {
    "LinkedIn": '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="black"><path d="M22 0H2C.9 0 0 .9 0 2v20c0 1.1.9 2 2 2h20c1.1 0 2-.9 2-2V2c0-1.1-.9-2-2-2zM7.1 20.5H3.6V9h3.5v11.5zM5.35 7.5a2.03 2.03 0 1 1 0-4.06 2.03 2.03 0 0 1 0 4.06zM20.5 20.5H17v-5.6c0-1.34-.03-3.06-1.87-3.06-1.87 0-2.16 1.46-2.16 2.97v5.69H9.5V9h3.33v1.57h.05a3.65 3.65 0 0 1 3.29-1.8c3.52 0 4.33 2.32 4.33 5.34v6.39z"/></svg>',
    "Email": '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="black" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><rect x="2" y="4.5" width="20" height="15" rx="2"/><path d="m3 6 9 7 9-7"/></svg>',
    "GitHub": RESOURCE_ICONS["GitHub"],
}


def contact_links():
    links = []
    for label, url in [("LinkedIn", LINKEDIN_URL), ("Email", EMAIL_URL), ("GitHub", GITHUB_URL)]:
        image = "url('data:image/svg+xml," + quote(CONTACT_ICONS[label], safe="") + "')"
        attrs = {"target": "_blank", "rel": "noopener noreferrer"} if label != "Email" else {}
        links.append(html.A(
            html.Span(className="contact-icon", style={"maskImage": image, "WebkitMaskImage": image}, **{"aria-hidden": "true"}),
            href=url, title=label, className="contact-link " + label.lower(), **{"aria-label": label}, **attrs,
        ))
    return html.Nav(links, className="contact-links", **{"aria-label": "Contact and social profiles"})


def resource_links(project):
    links = []
    for column, label in [("pdf_url", "PDF"), ("github_url", "GitHub"), ("notebook_url", "Notebook")]:
        url = text_or_empty(project[column]).strip()
        if not url:
            continue
        icon = html.Img(src="data:image/svg+xml," + quote(RESOURCE_ICONS[label], safe=""), alt="", className="resource-icon")
        links.append(html.A([icon, html.Span(label)], href=url, target="_blank", rel="noopener noreferrer",
                            className="resource-link", title=f"{label}: {project['title']}"))
    return links


def projects_list():
    projects = df.sort_values("date", ascending=False, kind="stable")
    return html.Section([
        html.H2(theme_text("Projects", "From curiosity to impact"), className="section-title"),
        claude_paragraph("A thoughtfully curated tapestry of explorations, experiments, and ideas in motion. Each project is more than a deliverable — it is an invitation to delve deeper, challenge assumptions, and reimagine what is possible at the intersection of disciplines."),
        html.Ul([
            html.Li([
                html.Time(project["date"].strftime("%b %Y"), className="report-date"),
                html.Button(project["title"], id={"type": "project-list-item", "index": int(index)},
                            n_clicks=0, className="project-list-title", type="button"),
                html.Div(resource_links(project), className="project-resources"),
            ], className="project-list-row") for index, project in projects.iterrows()
        ], className="project-list"),
    ], className="reports all-projects", id="projects-list")


def photographic_timeline():
    projects = df.sort_values("date", kind="stable")
    entries = []
    for index, project in projects.iterrows():
        title = project["title"]
        filename = PROJECT_IMAGES.get(title.strip())
        image = html.Img(src=app.get_asset_url("images/" + filename), alt="", className="timeline-image") if filename else None
        entries.append(html.Li([
            html.Time(project["date"].strftime("%b %Y"), className="timeline-date"),
            html.Button([
                html.Span(image, className="timeline-photo"),
                html.Span(title, className="timeline-title"),
            ], id={"type": "timeline-item", "index": int(index)}, n_clicks=0, type="button",
                className="timeline-project", **{"data-project-title": title}),
        ], className="timeline-entry"))
    return html.Div([
        html.P("Scroll horizontally to explore the projects. Click a photograph for the full description.", className="timeline-instructions"),
        html.Ol(entries, className="timeline-strip", tabIndex=0, **{"aria-label": "Projects in chronological order"}),
    ], id="view-timeline", style={"display": "none"})


# Education, in reverse chronological order.
EDUCATION = [
    {
        "institution": "Université PSL",
        "logo": "psl.svg",
        "degree": "CPES in Data Science, Arts and Culture (Years 2 and 3)",
        "dates": "2025 to 2027 (expected)",
        "honors": "Year 2: Mention Bien",
        "subjects": "Mathematics, algorithms, data analysis, natural language processing, linguistics, literature and art history.",
    },
    {
        "institution": "Lycée Louis-le-Grand",
        "logo": "llg.jpg",
        "degree": "CPES in Data Science, Arts and Culture (Year 1)",
        "dates": "2024 to 2025",
        "honors": "Mention Très Bien",
        "subjects": "Mathematics, data analysis, programming, algorithms, literature, history, art history and English.",
    },
    {
        "institution": "Lycée International de l’Est Parisien",
        "logo": "liep.png",
        "degree": "French International Baccalaureate (BFI), American Section",
        "dates": "2021 to 2024",
        "honors": "Mention Très Bien",
        "subjects": "Mathematics and physics, with advanced mathematics; American history, geography and literature.",
    },
]


def research_section():
    internship = df[df["title"].str.strip().eq("Identify character movement in the novel")]
    links = resource_links(internship.iloc[0]) if not internship.empty else []
    has_logo = os.path.isfile("assets/logos/ens.png")
    return html.Section([
        html.H2(theme_text("Research experience", "Where theory meets practice"), className="section-title"),
        claude_paragraph("Research, for me, is not merely about finding answers. It is about asking better questions, embracing complexity, and making space for the unexpected. Here's a glimpse into that journey."),
        html.Div([
            html.Img(src=app.get_asset_url("logos/ens.png"), alt="École normale supérieure logo", className="education-logo", width=90, height=72) if has_logo else None,
            html.Div([
                html.H3("École normale supérieure (ENS)", className="education-institution"),
                html.P("Research internship at the Lattice laboratory (ENS, CNRS, Sorbonne Nouvelle)", className="education-degree"),
                html.P("January to June 2026, Paris, France", className="education-meta"),
                html.P("Identifying character movement in novels: toward a model of literary space using natural language processing.", className="education-subjects"),
                html.Div(links, className="research-resources") if links else None,
            ], className="education-info"),
        ], className="education-row" + ("" if has_logo else " no-logo")),
    ], id="research-experience", className="education-section research-section")


def education_section():
    return html.Section([
        html.H2(theme_text("Education", "Rooted in curiosity. Driven by discovery."), className="section-title"),
        claude_paragraph("Learning is not a destination — it is a lifelong journey. From the foundations of mathematics to the rich tapestry of the humanities, each chapter has shaped the way I engage with an increasingly interconnected world."),
        html.Ol([
            html.Li([
                html.Img(src=app.get_asset_url("logos/" + entry["logo"]), alt=entry["institution"] + " logo", className="education-logo", width=90, height=72),
                html.Div([
                    html.H3(entry["institution"], className="education-institution"),
                    html.P(entry["degree"], className="education-degree"),
                    html.P([html.Span(entry["dates"], className="education-date"), ", ", html.Span(entry["honors"], className="education-honors")], className="education-meta"),
                    html.P(entry["subjects"], className="education-subjects"),
                ], className="education-info"),
            ], className="education-row") for entry in EDUCATION
        ], className="education-list"),
    ], id="education", className="education-section")


app.layout = html.Main([
    html.Div([
        html.Span([html.Strong("Error 429: Too many em dashes. "), "Beige quota exceeded. Original website restored."]),
        html.Button("×", id="claude-error-close", type="button", title="Dismiss message", **{"aria-label": "Dismiss message"}),
    ], id="claude-error", className="claude-error", role="status", hidden=True),
    html.Header([
        html.Div("✳  A thoughtfully curated corner of the internet", className="claude-eyebrow"),
        html.Div([
            html.H1("Arno De Sousa-Kornhauser", className="main-title"),
            contact_links(),
        ], className="header-top"),
        html.P(theme_text("I am a student at the intersection of humanities, social sciences and data.", "Student. Explorer. Lifelong learner. Bridging the worlds of data, humanities, and human connection."), className="subtitle"),
        html.P(["In a world increasingly driven by data, I believe that the most meaningful insights emerge when we dare to ", html.Em("think beyond the boundaries"), " of traditional disciplines."], className="claude-tagline"),
        claude_paragraph("Welcome to my little corner of the digital universe! Whether you're a fellow curious mind, a data enthusiast, or simply someone who appreciates the beauty of interdisciplinary thinking, I'm glad you're here. Let's explore, learn, and grow together — one meaningful insight at a time."),
        html.Div([
            html.A(theme_text("View all projects", "Explore the journey ↗"), href="#projects-list"),
            html.A(theme_text("Research experience", "Discover the research ↗"), href="#research-experience"),
            html.A(theme_text("Education", "Meet the foundations ↗"), href="#education"),
            html.Button(THEME_BUTTON, id="theme-toggle", n_clicks=0, className="theme-toggle", **{"aria-pressed": "false"}),
        ], className="site-nav"),
    ], className="header"),

    html.Section([
        html.Div([
            html.H2(theme_text("Graph", "Visualizing the invisible"), id="view-heading", className="section-title"),
            html.Button("I hate 3D graphs", id="view-toggle", n_clicks=0, className="view-toggle", **{"aria-pressed": "false"}),
            html.Button("I hate graphs", id="timeline-toggle", n_clicks=0, className="view-toggle", **{"aria-pressed": "false"}),
        ], className="graph-intro"),
        html.Div([
            html.Div([
                html.Div([
                    html.Div([
                        html.P(theme_text("Hover to overview a project, click to have a full description", "Ready to dive in? Hover to uncover a story, click to explore it further."), className="project-hover-instruction"),
                        html.P(theme_text("Point area: hours spent. Diamonds: PDF available. Solid line: OLS trend.", "Point area: hours spent. Diamonds: PDF available. Dashed line: OLS trend."), className="graph-note"),
                    ], className="plot-instructions"),
                    html.Div([
                        html.Div(id="hover-title", className="project-hover-title"),
                        html.Div([
                            html.Div(id="hover-context", className="project-hover-context"),
                            html.Div([
                                html.Span(id="hover-data-score"),
                                html.Span(id="hover-humanities-score"),
                            ], className="project-hover-scores"),
                        ], id="hover-meta", className="project-hover-meta"),
                    ], id="hover-banner", className="project-hover-banner", role="status"),
                ], className="project-preview-anchor"),
                html.Div([
                    dcc.Graph(id="project-scatter", figure=create_graph(), clear_on_unhover=True,
                              config=dict(displayModeBar=False, scrollZoom=False), responsive=True,
                              style={"width": "100%", "height": "100%"}, className="project-graph"),
                    html.Button("⛶", id="fullscreen-toggle", className="fullscreen-toggle",
                                title="Fullscreen graph", type="button",
                                **{"aria-label": "Fullscreen graph", "aria-pressed": "false"}),
                ], id="view-3d", className="plot-frame"),
                html.Div([
                    dcc.Graph(id="data-scatter", figure=create_2d_graph("computation", "Data"), clear_on_unhover=True,
                              config=dict(displayModeBar=False, scrollZoom=False), responsive=True, className="small-graph"),
                    dcc.Graph(id="humanities-scatter", figure=create_2d_graph("humanities", "Humanities"), clear_on_unhover=True,
                              config=dict(displayModeBar=False, scrollZoom=False), responsive=True, className="small-graph"),
                ], id="view-2d", className="two-graphs", style={"display": "none"}),
            ], id="plot-column", className="plot-column"),
            regression_note(),
        ], id="graph-layout", className="graph-layout"),
        photographic_timeline(),
    ], id="work"),
    html.Div(id="project-detail"),
    projects_list(),
    research_section(),
    education_section(),
    html.Footer([
        html.P("Let's keep the conversation going.", className="claude-footer-title"),
        html.P("The best ideas emerge not in isolation, but in the spaces between us. Here's to staying curious, asking the hard questions, and making the world a little more human — one data point at a time."),
        html.P("Built with curiosity, intention, and a touch of ✨ magic."),
    ], className="claude-copy claude-footer"),
], id="portfolio-page", className="page")


@app.callback(
    Output("portfolio-page", "className"), Output("theme-toggle", "children"),
    Output("theme-toggle", "aria-pressed"), Output("project-scatter", "figure"),
    Output("data-scatter", "figure"), Output("humanities-scatter", "figure"),
    Input("theme-toggle", "n_clicks"), State("project-scatter", "relayoutData"),
    prevent_initial_call=True,
)
def switch_theme(n_clicks, relayout):
    claude = (n_clicks or 0) % 2 == 1
    fig = create_graph(claude)
    camera = (relayout or {}).get("scene.camera")
    if isinstance(camera, dict):
        fig.update_layout(scene_camera=camera)
    return (
        "page claude-mode" if claude else "page",
        "Who is Claude ?" if claude else THEME_BUTTON,
        "true" if claude else "false",
        fig, create_2d_graph("computation", "Data", claude), create_2d_graph("humanities", "Humanities", claude),
    )


# Use a regular Dash callback for the toggle. No clientside callback registration.
@app.callback(
    Output("view-3d", "style"), Output("view-2d", "style"), Output("view-toggle", "children"),
    Output("view-toggle", "aria-pressed"), Output("regression-explanation", "children"),
    Output("graph-layout", "style"), Output("view-timeline", "style"),
    Output("timeline-toggle", "children"), Output("timeline-toggle", "aria-pressed"),
    Output("view-toggle", "style"), Output("view-heading", "children"),
    Input("view-toggle", "n_clicks"), Input("timeline-toggle", "n_clicks"),
)
def switch_view(n_clicks, timeline_clicks):
    two_d = (n_clicks or 0) % 2 == 1
    timeline = (timeline_clicks or 0) % 2 == 1
    return (
        {"display": "none" if two_d else "block"},
        {"display": "grid" if two_d else "none"},
        "I miss 3D graphs" if two_d else "I hate 3D graphs",
        "true" if two_d else "false",
        regression_explanation(two_d),
        {"display": "none"} if timeline else {},
        {} if timeline else {"display": "none"},
        "I miss graphs" if timeline else "I hate graphs",
        "true" if timeline else "false",
        {"display": "none"} if timeline else {},
        theme_text("Photographic timeline", "A tapestry of moments") if timeline else theme_text("Graph", "Visualizing the invisible"),
    )


@app.callback(
    Output("project-detail", "children"), Input("project-scatter", "clickData"),
    Input("data-scatter", "clickData"), Input("humanities-scatter", "clickData"),
    Input({"type": "project-list-item", "index": ALL}, "n_clicks"),
    Input({"type": "timeline-item", "index": ALL}, "n_clicks"),
    State("view-toggle", "n_clicks"), State("timeline-toggle", "n_clicks"),
)
def show_project(click_3d, click_data_2d, click_humanities, list_clicks, timeline_clicks, n_clicks, timeline_mode):
    trigger = ctx.triggered_id
    if isinstance(trigger, dict) and trigger.get("type") in ("project-list-item", "timeline-item"):
        index = trigger.get("index")
        clicks = timeline_clicks if trigger["type"] == "timeline-item" else list_clicks
        if not any(clicks or []) or index not in df.index:
            return no_update
        project = df.loc[index]
    else:
        sources = {"project-scatter": click_3d, "data-scatter": click_data_2d, "humanities-scatter": click_humanities}
        if trigger and ((timeline_mode or 0) % 2 == 1 or (((n_clicks or 0) % 2 == 1) == (trigger == "project-scatter"))):
            return no_update
        click_data = sources.get(trigger)
        if not click_data or not click_data.get("points"):
            return html.Div([
                html.P("", className="empty-project-text"),
            ], className="empty-project")

        point = click_data["points"][0]
        if point.get("curveNumber") != 0:
            return no_update
        custom = point.get("customdata")
        if isinstance(custom, (list, tuple)) and custom:
            matches = df[df["title"] == custom[0]]
            if matches.empty:
                return no_update
            project = matches.iloc[0]
        else:
            index = point.get("pointNumber", point.get("pointIndex"))
            if not isinstance(index, (int, np.integer)) or not 0 <= index < len(df):
                return no_update
            project = df.iloc[index]

    pdf_url = text_or_empty(project["pdf_url"]).strip()
    actions = resource_links(project)

    date_text = project["date"].strftime("%B %Y")
    metadata = ", ".join(filter(None, [text_or_empty(project["category"]), date_text, f"{project['hours']:g} hours"]))

    project_info = html.Div([
        html.H2(project["title"], className="project-title"),
        claude_paragraph("Behind every project lies a story of curiosity, exploration, and discovery. Let's take a deeper look at the what, the why, and the how."),
        html.Div(metadata, className="project-metadata"),
        html.P(text_or_empty(project["description"]), className="project-description"),
        html.Div(actions, className="project-links") if actions else None,
        html.Div([
            html.Div("Humanities", className="project-score-label"),
            html.Div(f"{project['humanities']} / 10", className="project-score"),
            html.Div("Data", className="project-score-label"),
            html.Div(f"{project['computation']} / 10", className="project-score"),
        ], className="project-scores"),
    ], className="project-info")

    pdf_viewer = html.Div([
        html.Iframe(src=pdf_url if "#" in pdf_url else pdf_url + "#pagemode=none&view=FitH",
                    className="pdf-frame", title=project["title"]),
    ], className="pdf-viewer") if pdf_url else html.Div()
    return html.Div([project_info, pdf_viewer, notebook_viewer(project)], className="project-container")

if __name__ == "__main__":
    app.run(debug=True, dev_tools_hot_reload=False)