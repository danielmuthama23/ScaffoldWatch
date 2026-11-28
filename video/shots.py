"""Capture real screens of the analyst app for the video. Usage: python shots.py <work dir>

Starts the app in offline mode (no key, no AI model), clicks through it and saves the images.
"""
import os, pathlib, subprocess, sys, time, urllib.request
from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parent.parent
PORT = "8631"
HIDE = ("header[data-testid=stHeader]{display:none!important}"
        "[data-testid=stElementToolbar]{display:none!important}")


def idle(page):
    time.sleep(1.0)
    page.wait_for_function("!document.querySelector('[data-testid=stStatusWidget]')", timeout=60000)
    time.sleep(1.5)


def box(page, first, last=None, pad=12):
    """Clip rectangle from the top of one element to the bottom of another (main column)."""
    last = last or first
    a, b = first.bounding_box(), last.bounding_box()
    col = page.locator("[data-testid=stMainBlockContainer]").bounding_box()
    return {"x": a["x"] - pad, "y": a["y"] - pad, "width": min(col["width"], max(a["width"], b["width"])) + 2 * pad,
            "height": b["y"] + b["height"] - a["y"] + 2 * pad}


def main(work):
    out = pathlib.Path(work) / "shots"
    out.mkdir(parents=True, exist_ok=True)
    env = {k: v for k, v in os.environ.items() if not k.startswith("OPENAI_")}
    env.update(STREAMLIT_SERVER_PORT=PORT, STREAMLIT_SERVER_HEADLESS="true")
    if (ROOT / ".env").exists():
        sys.exit("Move .env aside first: the video screens must be captured offline.")
    server = subprocess.Popen([sys.executable, "-m", "streamlit", "run",
                               str(ROOT / "scaffoldwatch" / "analyst" / "app.py"),
                               "--server.address", "localhost", "--browser.gatherUsageStats", "false"],
                              cwd=ROOT, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.STDOUT)
    try:
        for _ in range(60):
            try:
                urllib.request.urlopen(f"http://localhost:{PORT}", timeout=1)
                break
            except OSError:
                time.sleep(1)
        with sync_playwright() as p:
            browser = p.chromium.launch()
            page = browser.new_page(viewport={"width": 1420, "height": 3000}, device_scale_factor=2)
            page.goto(f"http://localhost:{PORT}")
            screen = page.get_by_role("button", name="Screen spectrum")
            screen.wait_for(timeout=60000)
            idle(page)
            page.add_style_tag(content=HIDE)
            tab = lambda name: page.get_by_role("tab", name=name).click()
            visible = lambda sel: page.locator(f"{sel}:visible")

            def result(name):
                tab("Screening result")
                idle(page)
                banner = visible("[data-testid=stAlertContainer]").filter(
                    has_text="ignal").first
                table = visible("[data-testid=stDataFrame]").first
                page.screenshot(path=out / f"{name}_banner.png", clip=box(page, banner))
                page.screenshot(path=out / f"{name}_table.png", clip=box(page, table, pad=4))
                chart = visible("[data-testid=stVegaLiteChart]").first
                title = page.get_by_text("Peaks used, strongest first").locator("visible=true").first
                page.screenshot(path=out / f"{name}_spectrum.png", clip=box(page, title, chart))
                print(name, banner.inner_text().replace("\n", " "))

            screen.click()
            idle(page)
            result("carfentanil")
            side = page.locator("[data-testid=stSidebar]").bounding_box()
            end = page.get_by_role("button", name="Clear session").bounding_box()
            start = page.get_by_role("heading", name="Screen a spectrum").bounding_box()
            page.screenshot(path=out / "sidebar.png", clip={
                "x": side["x"], "y": start["y"] - 16, "width": side["width"],
                "height": end["y"] + end["height"] - start["y"] + 32})

            tab("Further analysis")
            page.get_by_role("button", name="Analyse this result").click()
            idle(page)
            head = page.get_by_role("heading", name="Analysis of Carfentanil")
            end = page.get_by_text("Send for confirmation with a reference standard").locator("visible=true").first
            page.screenshot(path=out / "analysis_text.png", clip=box(page, head, end))
            title = page.get_by_text("Similarity to each reference compound: Carfentanil").locator("visible=true").first
            chart = visible("[data-testid=stVegaLiteChart]").nth(1)
            page.screenshot(path=out / "analysis_chart.png", clip=box(page, title, chart))

            tab("Ask questions")
            page.get_by_role("button", name="How reliable is this result? Show a table").click()
            idle(page)
            tab("Ask questions")
            idle(page)
            asked = visible("[data-testid=stChatMessage]").first
            page.screenshot(path=out / "ask_question.png", clip=box(page, asked, pad=4))
            title = page.get_by_text("Benchmark: fentanyl-family detection by method", exact=True).locator("visible=true").last
            charts = visible("[data-testid=stVegaLiteChart]")
            page.screenshot(path=out / "ask_chart.png", clip=box(page, charts.first))
            page.set_viewport_size({"width": 1900, "height": 3000})   # all seven columns
            idle(page)
            table = visible("[data-testid=stDataFrame]").first
            page.screenshot(path=out / "ask_table.png", clip=box(page, table, pad=4))
            page.set_viewport_size({"width": 1420, "height": 3000})
            idle(page)

            page.set_viewport_size({"width": 1000, "height": 3000})   # larger text for side by side
            for label, name in (("Alfentanil, a miss (measured)", "alfentanil"),
                                ("Prallethrin, a false flag (measured)", "prallethrin")):
                page.get_by_role("button", name="Clear session").click()
                idle(page)
                page.locator("[data-testid=stSidebar] [data-testid=stSelectbox]").first.click()
                page.get_by_role("option", name=label).click()
                idle(page)
                screen.click()
                idle(page)
                result(name)
            bad = page.locator("[data-testid=stException]").all_inner_texts()
            if bad:
                sys.exit(f"app error: {bad[0]}")
            browser.close()
    finally:
        server.terminate()
        server.wait(timeout=20)


if __name__ == "__main__":
    main(sys.argv[1])
