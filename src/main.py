"""RadiKaryo website: upload or paste SDD/SDR data, then open the karyogram viewer or download the summary file.

Local testing:  python main.py                       (then open http://localhost:5001)
On the server:  gunicorn -k uvicorn_worker.UvicornWorker main:app   (see DEPLOY.md)
"""

import asyncio
import json
import secrets
from datetime import date

from fasthtml.common import *
from starlette.responses import FileResponse

from app.config import (BASE_DIR, DEVELOPMENT, KEEP_MINUTES, MAX_INPUT_MB, MAX_JOBS, PORT, SECRET_KEY, SOCKET_PATH,
                        TIMEOUT_SECONDS, WORKERS)
from app.helpers import get_html_file, get_summary, get_user_folder, prepare_temp_folder, safe_filename
from RadiKaryo.radikaryo import run_radikaryo

MAX_INPUT_BYTES = MAX_INPUT_MB * 1024 * 1024

# Shown under the title and at the bottom of the page.
AUTHOR = "Samy Boutros"
LAB_NAME = "Kildea Lab"
LAB_URL = "https://kildealab.com"
GITHUB_URL = "https://github.com/kildealab/RadiKaryo"
# Demo data: the "Choose Demo SDD/SDR" buttons run these example files (outside static/, so only /run reads them)
EXAMPLES_DIR = BASE_DIR / "RadiKaryo" / "executable" / "examples"
DEMOS = {"sdd": EXAMPLES_DIR / "exampleSDD.txt", "sdr": EXAMPLES_DIR / "exampleSDR.txt"}

# Funder logos in the footer: (file in static/funders/, name shown to screen readers and on hover)
FUNDERS = [
    ("nserc.png", "Natural Sciences and Engineering Research Council of Canada (NSERC)"),
    ("frq.png", "Fonds de recherche du Québec"),
    ("msss.png", "Ministère de la Santé et des Services sociaux du Québec"),
]
# Banner at the top of the page: "RadiKaryo" as ASCII art (file in static/). It replaces the title text;
# the alt text keeps the name readable for screen readers and search engines.
BANNER_FILE = "ascii-art-text.png"
GUIDE_FILE = BASE_DIR / "guide.md"                 # The "How to use" section, written in Markdown


def last_updated():
    """Date of the newest website file. A git pull touches only the files that changed, so this is the date of the
    last update on the server, with nothing to remember to edit by hand."""
    files = [BASE_DIR / "main.py", GUIDE_FILE, *(BASE_DIR / "app").glob("*.py"), *(BASE_DIR / "static").iterdir()]
    newest = max(f.stat().st_mtime for f in files if f.is_file())
    return date.fromtimestamp(newest).strftime("%B %-d, %Y")       # e.g. November 12, 2026


LAST_UPDATED = last_updated()                                       # Worked out once, when the site starts

# static_path: only files in static/ are served (FastHTML's default would serve files from the project folder itself).
# secret_key: signs the session cookie that holds the CSRF token (see csrf_token below). Set SECRET_KEY in .env on
# the server, so the cookie stays valid when the site restarts; without it a random key is made at every start.
# sess_https_only: on the server the site is https only, so the browser never sends the cookie over plain http.
app, rt = fast_app(
    static_path=str(BASE_DIR / "static"),
    secret_key=SECRET_KEY or secrets.token_hex(32),
    sess_https_only=not DEVELOPMENT,
    same_site="strict",
    hdrs=(Link(rel="stylesheet", href="/style.css"),),
)

job_slots = asyncio.Semaphore(MAX_JOBS)


# ------------------------------------------
# Input page
# ------------------------------------------
# ------------------------------------------
# CSRF protection
# ------------------------------------------
# Every visitor gets a random token, kept in their signed session cookie. The page gives it to htmx, which sends it
# with the form in the X-CSRF-Token header. /run only accepts a form whose header matches the cookie, so another
# website cannot make a visitor's browser send data to /run behind their back.
CSRF_HEADER = "X-CSRF-Token"


def csrf_token(session):
    if "csrf" not in session:
        session["csrf"] = secrets.token_urlsafe(32)
    return session["csrf"]


def csrf_ok(req):
    expected = req.session.get("csrf", "")
    sent = req.headers.get(CSRF_HEADER, "")
    return bool(expected) and secrets.compare_digest(sent, expected)


def choice(name, value, text, checked=False):
    return Label(Input(type="radio", name=name, value=value, checked=checked), text)


@rt('/', methods=['GET'])
def get(session):
    # guide.md is plain Markdown: edit it like a README. The browser turns it into formatted text (MarkdownJS),
    # so no extra Python package is needed. The file is read on every visit, so an edit shows at once.
    guide_text = GUIDE_FILE.read_text(encoding="utf-8") if GUIDE_FILE.is_file() else "The guide is not written yet."
    return Title("RadiKaryo - Radiation-Affected DNA Illustrated with Karyograms"), MarkdownJS(), Main(
        Header(
            Div(
                H1(Img(src=f"/{BANNER_FILE}", alt="RadiKaryo", cls="banner"),
                   Small("Radiation-Affected DNA Illustrated with Karyograms")),
                P(f"By {AUTHOR}, ", A(LAB_NAME, href=LAB_URL, target="_blank", rel="noopener"), Br(),
                  f"Last updated {LAST_UPDATED}", cls="byline"),
            ),
            cls="site-header",
        ),
        # Collapsible: closed when the page opens, so the form stays near the top. Click the heading to open it.
        # Add open=True to Details(...) to have it open by default instead.
        Section(
            Details(
                Summary(H2("How to use"), Span(cls="hint")),          # The hint text is set in style.css
                Div(guide_text, cls="marked guide"),
            ),
            id="how-to-use",
        ),
        Section(
            H2("Input SDD or SDR files"),
            P("Upload or paste Standard for DNA Damage (SDD) or Standard for DNA Repair (SDR) data to see one karyogram "
              f"per cell, and download the summary file. Limit: {MAX_INPUT_MB} MB.", cls="lead"),
            Form(hx_post="/run", hx_target="#result", hx_disabled_elt="find button", hx_indicator="#busy",
                 hx_headers=json.dumps({CSRF_HEADER: csrf_token(session)}))(
                Div(
                    Fieldset(Legend("File type"),
                             choice("input_file_type", "sdr", "SDR (mutations)", checked=True),
                             choice("input_file_type", "sdd", "SDD (DNA damage)")),
                    Fieldset(Legend("Genome"),
                             choice("genome", "human", "Human (realistic centromere positions)", checked=True),
                             choice("genome", "other", "Other (generic centromere positions)")),
                    cls="grid",
                ),
                Fieldset(
                    Legend("Data"),
                    Div("Drop an SDD/SDR file here, or ",
                        Input(type="file", name="file_data", id="file", accept=".txt,.sdd,.sdr"),
                        Div(Span("No file? Try an example:"),
                            Button("Choose Demo SDD", type="submit", name="demo", value="sdd", cls="secondary outline"),
                            Button("Choose Demo SDR", type="submit", name="demo", value="sdr", cls="secondary outline"),
                            cls="demo-buttons"),
                        id="drop"),
                    Textarea(name="data_text", id="text", rows=10, placeholder="...or paste the file contents here"),
                    Small("A chosen file is used instead of the text box."),
                ),
                Button("Draw karyograms", type="submit"),
                Span("Drawing karyograms...", id="busy", cls="htmx-indicator", aria_busy="true"),
            ),
            Div(id="result"),
            id="input",
        ),
        site_footer(),
        Script(src="/input.js"),
        cls="container",
    )


def site_footer():
    """Links at the bottom of the page."""
    return Footer(
        Div(A("GitHub", href=GITHUB_URL, target="_blank", rel="noopener"), cls="footer-links"),
        Div(
            Small("Funded by"),
            Div(*[Img(src=f"/funders/{file}", alt=name, title=name, height="50") for file, name in FUNDERS],
                cls="funder-logos"),
            cls="funders",
        ),
        cls="site-footer",
    )


# ------------------------------------------
# Running radikaryo
# ------------------------------------------
@rt('/run', methods=['POST'])
async def run(req):
    """Runs radikaryo on the uploaded or pasted data and returns the result box shown under the form."""
    if not csrf_ok(req):
        return error_box("This page has expired. Please reload it (F5) and try again.")

    if int(req.headers.get("content-length", "0")) > MAX_INPUT_BYTES:
        return error_box(f"The data is larger than the {MAX_INPUT_MB} MB limit of this website. "
                         "Use the radikaryo program on your own computer for files this big.")

    form = await req.form(max_part_size=MAX_INPUT_BYTES)       # The default limit for the paste box is only 1 MB
    input_file_type = form.get("input_file_type")
    genome = form.get("genome")

    if input_file_type not in ("sdd", "sdr") or genome not in ("human", "other"):
        return error_box("Please choose the file type and the genome.")

    upload = form.get("file_data")
    demo = form.get("demo")
    if demo in DEMOS:                                           # A demo button: run the example file of that type
        input_file_type = demo
        name = DEMOS[demo].stem
        data = DEMOS[demo].read_bytes()
    elif upload is not None and getattr(upload, "filename", ""):  # An uploaded file wins over the text box
        name = safe_filename(upload.filename, default="uploaded")
        data = await upload.read()
    else:
        name = "pasted"
        data = form.get("data_text", "").encode("utf-8")

    if not data.strip():
        return error_box("No data given. Choose a file or paste SDD/SDR data into the box.")

    if job_slots.locked():                                      # Safeguard: a few big files at once could exhaust the server
        return error_box("The server is busy drawing other karyograms. Please try again in a minute.")

    async with job_slots:
        job_id, folder = prepare_temp_folder()
        file_path = folder / f"{name}.txt"
        file_path.write_bytes(data.replace(b"\r\n", b"\n"))       # Pasted text from Windows browsers uses CRLF
        # radikaryo runs in a separate thread, so the site keeps answering other visitors while it draws.
        success, error = await asyncio.to_thread(run_radikaryo, file_path=file_path, input_file_type=input_file_type,
                                                 user_folder=folder, genome=genome)

    if not success:
        return error_box("RadiKaryo could not process this data. Its messages are below.", error)

    found_html, html_error = get_html_file(folder)
    if not found_html:
        return error_box(f"RadiKaryo finished but the karyogram viewer is missing ({html_error}), "
                         "for example because no cell has data.")
    found_summary, _ = get_summary(folder)

    return Article(
        Header(Strong("Karyograms ready")),
        Div(
            A("Open karyogram viewer", href=f"/jobs/{job_id}/viewer", target="_blank", role="button"),
            A("Download summary file", href=f"/jobs/{job_id}/summary", role="button", cls="secondary outline")
            if found_summary else "",
            cls="actions",
        ),
        Footer(Small(f"The viewer opens in a new tab and has its own PNG/SVG downloads. "
                     f"These results are deleted from the server after {KEEP_MINUTES} minutes.")),
    )


# ------------------------------------------
# Results of a run
# ------------------------------------------
@rt('/jobs/{job_id}/viewer', methods=['GET'])
def viewer(job_id: str):
    folder = get_user_folder(job_id)
    found, viewer_path = get_html_file(folder) if folder else (False, None)
    if not found:
        return expired_page()
    return FileResponse(viewer_path, media_type="text/html")


@rt('/jobs/{job_id}/summary', methods=['GET'])
def summary(job_id: str):
    folder = get_user_folder(job_id)
    found, summary_path = get_summary(folder) if folder else (False, None)
    if not found:
        return expired_page()
    return FileResponse(summary_path, media_type="text/plain", filename=summary_path.name)


# ------------------------------------------
# Messages
# ------------------------------------------
def error_box(message, details=""):
    # Status 200 on purpose: htmx only shows answers with a success status.
    return Article(
        Header(Strong("Could not draw the karyograms"), cls="error"),
        P(message),
        Pre(details) if details else "",
    )


def expired_page():
    return Titled("Results no longer available",
                  P(f"Results are kept for {KEEP_MINUTES} minutes. Please run your data again."),
                  A("Back to RadiKaryo", href="/", role="button"))


# ------------------------------------------
# Starting the site: `python main.py`
# ------------------------------------------
def run_production():
    """gunicorn with uvicorn workers on a unix socket; nginx passes visitors to that socket.
    The same as `gunicorn -k uvicorn_worker.UvicornWorker --bind unix:SOCKET_PATH ... main:app`, with the
    settings kept here and in .env instead of in the systemd file."""
    from gunicorn.app.base import BaseApplication

    options = {
        "bind": f"unix:{SOCKET_PATH}",
        "workers": WORKERS,
        "worker_class": "uvicorn_worker.UvicornWorker",
        "timeout": TIMEOUT_SECONDS + 30,     # A bit above radikaryo's own limit, so its timeout message reaches the user
        "umask": 0o007,                      # Socket readable/writable by its owner and group (www-data, so nginx)
        "accesslog": "-",                    # Requests and errors go to the service log (journalctl -u radikaryo-web)
        "errorlog": "-",
        "control_socket_disable": True,      # gunicorn 26+ would otherwise make a control socket in the user's home
    }

    class Server(BaseApplication):
        def load_config(self):
            for key, value in options.items():
                if key in self.cfg.settings:     # Skips settings an older gunicorn does not have
                    self.cfg.set(key, value)

        def load(self):
            return app

    Server().run()


if __name__ == "__main__":
    if DEVELOPMENT:
        serve(port=PORT, host="127.0.0.1")   # Test server on http://localhost:PORT, restarts when a file changes
    else:
        run_production()
