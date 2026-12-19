"""Every look of the clock, rendered as the mirror renders it and run in WebKit (Cog's engine) at a fixed time.

Once: uv run playwright install webkit
"""
import json
from datetime import datetime, timezone
from pathlib import Path

import pytest
from jinja2 import Environment, FileSystemLoader, select_autoescape
from playwright.sync_api import sync_playwright

PKG = Path(__file__).parent.parent / "mirrordash_clock"
STYLES = json.loads((PKG / "config_schema.json").read_text())["properties"]["layout"]["enum"]
NOW = datetime(2026, 10, 12, 13, 47, 20, tzinfo=timezone.utc)  # Monday 15:47:20 in Stockholm (CEST)

# What each look shows at NOW, in Swedish
TEXTS = {
    "classic": {".clock-hm": "15:47", ".clock-s": ":20", "div.clock-date": "Måndag 12 oktober 2026"},
    "minimal": {".clock-hm": "15:47"},
    "stacked": {".clock-h": "15", ".clock-m": "47", "div.clock-date": "Måndag 12 oktober 2026"},
    "words": {".clock-w-lead": "Kvart i", ".clock-w-hour": "fyra", "span.clock-hm": "15:47"},
    "dayfirst": {".clock-weekday": "Måndag", ".clock-daymonth": "12 oktober", ".clock-hm": "15:47"},
    "secline": {".clock-hm": "15:47", "div.clock-date": "Måndag 12 oktober 2026"},
    "rings": {".ring-time": "15:47"},
    "learn": {".clock-w-lead": "Kvart i", ".clock-w-hour": "fyra", ".clock-hm": "15:47", "div.clock-date": "Måndag 12 oktober 2026"},
}
# Hour hand 3 h 47 min = 113.5°, minute hand 47 min 20 s = 284°, second hand 20 s = 120°
HANDS = {".hand-h": "rotate(113.5)", ".hand-m": "rotate(284)", ".hand-s": "rotate(120)"}
ANALOG_HANDS = ["analog-minimal", "station", "dots", "learn"]

# kiosk/core.js: the module's HTML goes into a shadow root, and each script runs with that root as `root`
SHOW = """html => {
    const host = document.body.appendChild(document.createElement('div'));
    const shadow = host.attachShadow({ mode: 'open' });
    shadow.innerHTML = html;
    window.__mirrordashRoot = shadow;
    for (const old of shadow.querySelectorAll('script')) {
        const script = document.createElement('script');
        script.textContent = `(function (root) {\\n${old.textContent}\\n})(window.__mirrordashRoot);`;
        old.replaceWith(script);
    }
}"""


def render(lang="sv", **config):
    """clock.html with the same context plugin.py and the mirror's loader give it."""
    read = lambda name: json.loads((PKG / "translations" / name).read_text())
    env = Environment(loader=FileSystemLoader(PKG / "templates"), autoescape=select_autoescape(["html", "xml"]))
    context = dict(layout="classic", format="24h", show_seconds=True, numbers="both",
                   show_words=True, show_digital=True, lang=lang, timezone="Europe/Stockholm",
                   timezone_display="none", date_format="full", show_header=True, heading="", size=100,
                   translations=read("en.json") | read(f"{lang}.json"))
    return env.get_template("clock.html").render(**(context | config))


@pytest.fixture(scope="module")
def browser():
    with sync_playwright() as p:
        browser = p.webkit.launch()
        yield browser
        browser.close()


@pytest.fixture
def show(browser):
    """show(html, now) puts a rendered clock on a fresh page at that time; any script error fails the test."""
    page = browser.new_page()
    errors = []
    page.on("pageerror", lambda error: errors.append(error))

    def _show(html, now=NOW):
        page.clock.set_fixed_time(now)
        page.evaluate(SHOW, html)
        return page

    yield _show
    page.close()
    assert not errors, errors


def test_every_look_is_tested():
    assert set(STYLES) == set(TEXTS) | set(ANALOG_HANDS)


@pytest.mark.parametrize("style", STYLES)
def test_each_look_shows_the_time(show, style):
    page = show(render(layout=style))
    assert page.locator(".clock-container").get_attribute("data-style") == style
    for selector, text in TEXTS.get(style, {}).items():
        assert page.locator(selector).first.text_content() == text, selector
    if style in ANALOG_HANDS:
        for selector, transform in HANDS.items():
            assert page.locator(selector).get_attribute("transform") == transform, selector


def test_an_unknown_look_falls_back_to_classic(show):
    page = show(render(layout=None))
    assert page.locator(".clock-container").get_attribute("data-style") == "classic"
    assert page.locator(".clock-s").text_content() == ":20"


def test_words_round_to_the_next_hour(show):
    page = show(render(layout="words"), now=datetime(2026, 10, 12, 13, 58, 0, tzinfo=timezone.utc))
    assert page.locator(".clock-w-lead").text_content() == "Klockan är"
    assert page.locator(".clock-w-hour").text_content() == "fyra"


def test_words_in_english(show):
    page = show(render(lang="en", layout="words"))
    assert page.locator(".clock-w-lead").text_content() == "Quarter to"
    assert page.locator(".clock-w-hour").text_content() == "four"


def test_seconds_line_fills_over_the_minute(show):
    page = show(render(layout="secline"))
    assert page.locator(".clock-fill").evaluate("el => el.style.width") == "33.9%"  # 20 of 59 s


def test_rings_fill_to_the_time(show):
    page = show(render(layout="rings"))
    dashes = [float(a.get_attribute("stroke-dasharray").split()[0]) for a in page.locator(".ring").all()]
    # Seconds 120°, minutes 284°, hours 113.5° of rings with radius 92, 80 and 68
    assert dashes == pytest.approx([2 * 3.14159265 * r * deg / 360 for r, deg in ((92, 120), (80, 284), (68, 113.5))])


def test_the_learn_look_gives_as_much_help_as_chosen(show):
    texts = lambda page, selector: [t.text_content() for t in page.locator(".clock-container").last.locator(selector).all()]
    hours, minutes = ["12", *map(str, range(1, 12))], [str(m) for m in range(0, 60, 5)]
    for numbers, shown in (("both", (hours, minutes)), ("hours", (hours, [])), ("none", ([], []))):
        page = show(render(layout="learn", numbers=numbers))
        assert (texts(page, ".learn-hour"), texts(page, ".learn-min")) == shown, numbers
    page = show(render(layout="learn", show_words=False, show_digital=False, show_seconds=False))
    assert texts(page, ".clock-said") == texts(page, ".clock-digital") == texts(page, ".hand-s") == []
    assert page.locator(".hand-m").last.get_attribute("transform") == "rotate(284)"


def test_without_seconds_nothing_shows_them(show):
    for style, selector in (("classic", ".clock-s"), ("station", ".hand-s"), ("dots", ".hand-s"), ("secline", ".clock-fill")):
        assert show(render(layout=style, show_seconds=False)).locator(selector).count() == 0, style


def test_twelve_hour_clock(show):
    page = show(render(lang="en", format="12h"))
    assert page.locator(".clock-hm").text_content() == "03:47"
    assert page.locator(".clock-ampm").text_content() == "PM"


def test_own_timezone_shifts_the_time_and_names_it(show):
    page = show(render(lang="en", timezone="America/New_York", timezone_display="city_abbr"))
    assert page.locator(".clock-hm").text_content() == "09:47"
    assert page.locator(".clock-tz").text_content() == "New York · EDT"


def test_an_invalid_timezone_still_shows_a_time(show):
    for style in ("classic", "station"):
        page = show(render(layout=style, timezone="Mars/Olympus_Mons"))
        assert page.locator(".clock-container").last.locator(".clock-date").first.text_content()


def test_while_a_video_plays_the_seconds_go_and_it_ticks_on_the_minute(show):
    """The core puts data-video-is-playing on the module's host and fires mirrordash:video_is_playing."""
    page = show(render(layout="station"))
    playing = """on => { document.body.lastElementChild.toggleAttribute('data-video-is-playing', on);
                        dispatchEvent(new CustomEvent('mirrordash:video_is_playing', { detail: { playing: on } })); }"""
    page.evaluate(playing, True)
    assert page.locator(".hand-s").is_hidden()
    assert page.locator(".hand-m").get_attribute("transform") == "rotate(282)"  # 47 min, the seconds left out
    page.evaluate(playing, False)
    assert page.locator(".hand-s").is_visible()
    assert page.locator(".hand-m").get_attribute("transform") == "rotate(284)"
    page = show(render(layout="classic"))
    page.evaluate(playing, True)
    assert page.locator(".clock-s").is_hidden() and page.locator(".clock-hm").text_content() == "15:47"


# The core's modules.css gives .display-xl, .headline-md and .module-header their sizes; stand-ins for it here
CORE_CSS = ".display-xl { font-size: 75px } .headline-md { font-size: 32px } .module-header { font-size: 14px }"
MEASURE = """sel => {
    const el = document.body.lastElementChild.shadowRoot.querySelector(sel);
    const cs = getComputedStyle(el);
    return sel === '.clock-face' ? el.getBoundingClientRect().width : parseFloat(cs.fontSize);
}"""


@pytest.mark.parametrize("style,selector", [("classic", ".clock-hm"), ("classic", ".clock-s"), ("stacked", ".clock-h"),
                                            ("minimal", ".clock-hm"), ("station", ".clock-face"), ("rings", ".clock-face")])
def test_size_scales_the_clock_but_not_the_header(show, style, selector):
    def measure(size):
        page = show(render(layout=style, size=size).replace("<style>", f"<style>{CORE_CSS}", 1))
        return page.evaluate(MEASURE, selector), page.evaluate(MEASURE, ".module-header")

    base, header = measure(100)
    assert base > 0
    for size in (200, 50):
        scaled, scaled_header = measure(size)
        assert scaled == pytest.approx(base * size / 100, abs=0.01), (style, selector, size)
        assert scaled_header == header == 14


def test_heading_text_replaces_the_title(show):
    assert show(render(lang="en", heading="My clock")).locator(".module-header").inner_text() == "My clock"


def test_the_title_shows_without_a_heading_text(show):
    assert show(render(lang="en")).locator(".module-header").inner_text() == "Clock"


def test_show_header_off_hides_the_heading(show):
    assert show(render(show_header=False)).locator(".module-header").count() == 0
