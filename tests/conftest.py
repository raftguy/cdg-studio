import os

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FIXTURES = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fixtures")


@pytest.fixture(scope="session")
def browser():
    sync_api = pytest.importorskip("playwright.sync_api", reason="browser tests need: pip install playwright")
    with sync_api.sync_playwright() as p:
        # CHROME_PATH lets you use an installed Chrome instead of `playwright install chromium`.
        b = p.chromium.launch(executable_path=os.environ.get("CHROME_PATH") or None)
        yield b
        b.close()


@pytest.fixture
def editor(browser):
    """index.html opened from disk, with a fresh autosave. Fails the test on any script error."""
    ctx = browser.new_context(accept_downloads=True)
    page = ctx.new_page()
    page.set_default_timeout(10000)
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.on("console", lambda m: m.type == "error" and errors.append(m.text))
    # Chrome would open a "save as" dialog for every download, which a test can't answer.
    # Without the picker the editor falls back to a plain browser download.
    page.add_init_script("delete window.showSaveFilePicker; delete window.showDirectoryPicker")
    page.goto("file://" + os.path.join(ROOT, "index.html"))
    page.wait_for_function("document.querySelector('#lyr').value !== ''")  # the script has run
    yield page
    ctx.close()
    assert not errors, errors
