"""
AirGuard automated browser tests.

How to run (from the AirGuard folder):
    pip install playwright
    playwright install chromium
    python tests/run_tests.py

What it does
    1. Starts a small local web server for the project (python http.server).
    2. Opens the real pages in Chromium and drives them like a user (click, type, reload).
    3. Compares what the page shows with the value we expect.
    4. Writes documentation/Test_Results.csv and prints a summary.

Test design (explained in documentation/Testing_Report.pdf)
    U  Unit tests            - call single JavaScript functions directly (white-box).
    F  Functional UI tests   - each page and feature behaves as described (black-box).
    E  Exposure form tests   - equivalence partitions + boundary values for every input.
    R  Responsive / robust   - small screens, blocked storage, missing chart library.
"""
import csv
import functools
import http.server
import math
import pathlib
import socketserver
import threading

from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT_CSV = ROOT / "documentation" / "Test_Results.csv"
CDN_URL = "https://cdnjs.cloudflare.com/**"
PORT = 8765
BASE = "http://127.0.0.1:%d/" % PORT

PAGES = [
    ("index.html", "Dashboard"),
    ("pages/aqi.html", "AQI Overview"),
    ("pages/exposure.html", "Personal Exposure"),
    ("pages/forecast.html", "Best Time Outdoors"),
    ("pages/analytics.html", "Analytics"),
    ("pages/advisory.html", "Health Advisory"),
    ("pages/about.html", "About AirGuard"),
]

results = []


# ---------------------------------------------------------------- helpers
class QuietHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


def start_server():
    handler = functools.partial(QuietHandler, directory=str(ROOT))
    socketserver.TCPServer.allow_reuse_address = True
    server = socketserver.TCPServer(("127.0.0.1", PORT), handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server


class Tab:
    """One isolated browser context + page, so tests never share localStorage."""

    def __init__(self, browser, width=1366, height=900, cdn="block", vendor="allow", no_storage=False):
        self.context = browser.new_context(viewport={"width": width, "height": height})
        if no_storage:
            self.context.add_init_script(
                "Storage.prototype.getItem = function(){ throw new Error('blocked'); };"
                "Storage.prototype.setItem = function(){ throw new Error('blocked'); };")
        self.requests = []
        if cdn == "block":
            self.context.route(CDN_URL, lambda r: r.abort())
        elif cdn == "serve":
            chart_js = (ROOT / "js" / "vendor" / "chart.umd.js").read_bytes()
            self.context.route(CDN_URL, lambda r: r.fulfill(
                status=200, content_type="application/javascript", body=chart_js))
        if vendor == "block":
            self.context.route("**/js/vendor/**", lambda r: r.abort())
        self.page = self.context.new_page()
        self.errors = []
        self.page.on("pageerror", lambda e: self.errors.append(str(e)))
        self.page.on("request", lambda r: self.requests.append(r.url))

    def go(self, path):
        self.page.goto(BASE + path, wait_until="load")
        return self

    def text(self, selector):
        return self.page.inner_text(selector).strip()

    def js(self, expression):
        return self.page.evaluate(expression)

    def close(self):
        self.context.close()


def case(test_id, group, technique, title, steps, expected, fn):
    """Run one test. fn() returns (passed, actual_text)."""
    try:
        passed, actual = fn()
    except Exception as error:  # a crash in the test is a failed test
        passed, actual = False, "Test crashed: " + str(error)[:120]
    results.append({
        "ID": test_id, "Group": group, "Technique": technique, "Test case": title,
        "Input / steps": steps, "Expected result": expected,
        "Actual result": str(actual)[:170], "Status": "Pass" if passed else "Fail",
    })
    print("%-5s %-4s %s" % (test_id, "PASS" if passed else "FAIL", title))


def js_round(x):
    return math.floor(x + 0.5)


def fill_form(tab, age="", job="", conds=(), hours="", commute=""):
    page = tab.page
    page.select_option("#age", age)
    page.select_option("#job", job)
    for name in conds:
        page.check('input[name="cond"][value="%s"]' % name)
    page.fill("#hours", str(hours))
    page.fill("#commute", str(commute))
    page.click("button.btn")


# ---------------------------------------------------------------- tests
def unit_tests(browser):
    tab = Tab(browser).go("pages/exposure.html")

    levels = {0: "Good", 50: "Good", 51: "Satisfactory", 100: "Satisfactory", 101: "Moderate",
              200: "Moderate", 201: "Poor", 300: "Poor", 301: "Very Poor", 400: "Very Poor",
              401: "Severe", 500: "Severe"}

    def u01():
        got = tab.js("(%s).map(a => [a, getLevel(a).name])" % list(levels.keys()))
        bad = [g for g in got if levels[g[0]] != g[1]]
        return not bad, "12 boundary values checked; wrong: %s" % (bad or "none")
    case("U01", "Unit", "Boundary value analysis", "getLevel() at every category edge",
         "AQI 0, 50, 51, 100, 101, 200, 201, 300, 301, 400, 401, 500",
         "Edges fall in the lower/upper category exactly as the Indian AQI table", u01)

    def u02():
        got = tab.js("[['pm25',30],['pm25',60],['pm25',90],['pm25',120],['pm25',250],['pm25',999],['co',2]].map(a => getSubIndex(a[0], a[1]))")
        want = [50, 100, 200, 300, 400, 500, 100]
        return got == want, "got %s" % got
    case("U02", "Unit", "Boundary value analysis", "getSubIndex() at breakpoint edges",
         "PM2.5 = 30, 60, 90, 120, 250, 999 and CO = 2",
         "50, 100, 200, 300, 400, 500 and 100", u02)

    def u03():
        delhi = tab.js("[getSubIndex('pm25', 162), getSubIndex('pm10', 278), calculateAQI(CITIES.Delhi.p), calculateAQI(CITIES.Mumbai.p)]")
        # Hand calculation, Delhi PM2.5: 301 + (162-120)/(250-120) x (400-301) = 332.98 -> 333
        # Hand calculation, Delhi PM10:  201 + (278-250)/(350-250) x (300-201) = 228.72 -> 229
        ok = delhi == [333, 229, 333, 96]
        return ok, "Delhi PM2.5=%d, PM10=%d, AQI=%d (max of sub-indices); Mumbai AQI=%d" % tuple(delhi)
    case("U03", "Unit", "Hand-calculated oracle", "City AQI = highest pollutant sub-index",
         "Delhi PM2.5 162 and PM10 278; Mumbai pollutants",
         "Delhi 333 (PM2.5 is highest), PM10 sub-index 229, Mumbai 96", u03)

    def u04():
        r = tab.js("""[
          calculateExposureScore({age:'adult',job:'indoor',hours:0,commute:0,conds:['none']}, 0).score,
          calculateExposureScore({age:'senior',job:'traffic',hours:16,commute:300,conds:['asthma','heart']}, 500).score,
          calculateExposureScore({age:'adult',job:'student',hours:2,commute:30,conds:['none']}, 333).score
        ]""")
        return r == [0, 100, 38], "minimum=%d, maximum=%d, Delhi example=%d" % tuple(r)
    case("U04", "Unit", "Boundary value + worked example", "calculateExposureScore() minimum, maximum and example",
         "All-lowest inputs; all-highest inputs; adult student, Delhi, 2 h, 30 min",
         "0, 100 and 38 (27+5+3+0+0+3)", u04)

    def u05():
        r = tab.js("""[
          calculateExposureScore({age:'adult',job:'indoor',hours:8,commute:120,conds:['none']}, 100).score,
          calculateExposureScore({age:'adult',job:'indoor',hours:16,commute:300,conds:['none']}, 100).score,
          calculateExposureScore({age:'adult',job:'indoor',hours:0,commute:0,conds:['asthma','heart']}, 0).factors[4].points
        ]""")
        return r[0] == r[1] and r[2] == 14, "8 h/120 min = %d, 16 h/300 min = %d, asthma+heart health points = %d" % tuple(r)
    case("U05", "Unit", "Cap / limit testing", "Caps: outdoor time 8 h, commute 120 min, health 14 points",
         "Compare 8 h/120 min with 16 h/300 min; select asthma + heart", "Equal scores; health points capped at 14", u05)

    def u06():
        r = tab.js("""(() => {
          const d = [{hour:0,aqi:10},{hour:1,aqi:20},{hour:2,aqi:5},{hour:3,aqi:6}];
          const low = findWindow(d, 2, false), high = findWindow(d, 2, true);
          return [low.start, low.end, low.average, high.start, high.end, high.average, findWindow(d.slice(0,1), 2, false)];
        })()""")
        return r == [2, 4, 6, 0, 2, 15, None], "got %s" % r
    case("U06", "Unit", "Worked example", "findWindow() lowest and highest 2-hour window",
         "AQI by hour: 10, 20, 5, 6", "Lowest 2-3 (avg 6), highest 0-1 (avg 15); too little data returns null", u06)

    def u07():
        r = tab.js("[0, 11, 12, 13, 23].map(formatHour)")
        return r == ["12 AM", "11 AM", "12 PM", "1 PM", "11 PM"], "got %s" % r
    case("U07", "Unit", "Boundary value analysis", "formatHour() around midnight and noon",
         "Hours 0, 11, 12, 13, 23", "12 AM, 11 AM, 12 PM, 1 PM, 11 PM", u07)

    def u08():
        r = tab.js("""(() => {
          const a = getHourlyDemoData('Delhi', 0, 24), b = getHourlyDemoData('Delhi', 0, 24);
          const vals = a.map(x => x.aqi);
          return [a.length, JSON.stringify(a) === JSON.stringify(b), a[vals.indexOf(Math.min(...vals))].hour, a[vals.indexOf(Math.max(...vals))].hour];
        })()""")
        return r == [24, True, 15, 3], "length=%s, repeatable=%s, lowest at hour %s, highest at hour %s" % tuple(r)
    case("U08", "Unit", "Property check", "Hourly sample data: 24 values, repeatable, fixed pattern",
         "getHourlyDemoData('Delhi', 0, 24) twice", "24 values, identical both times, lowest 3 PM, highest 3 AM", u08)

    def u09():
        r = tab.js("""[getDailyDemoData('Delhi', 7).length, getDailyDemoData('Delhi', 30).length,
                      getDailyDemoData('Mumbai', 14).slice(-1)[0].aqi === CITIES.Mumbai.aqi, getDailyDemoData('Nowhere', 7).length]""")
        return r == [7, 30, True, 0], "got %s" % r
    case("U09", "Unit", "Equivalence partitioning", "getDailyDemoData(): length, today's value, unknown city",
         "7 and 30 days; Mumbai today; city 'Nowhere'", "7, 30, today = city AQI, empty list for unknown city", u09)
    tab.close()


def functional_tests(browser):
    # --- dashboard
    tab = Tab(browser).go("index.html")
    case("F01", "Functional", "Black-box", "Dashboard default shows Delhi from calculated AQI",
         "Open index.html", "AQI 333, category Very Poor, heading mentions Delhi",
         lambda: (tab.text("#aqiNumber") == "333" and tab.text("#levelName") == "Very Poor" and "Delhi" in tab.text("#welcome"),
                  "%s / %s / %s" % (tab.text("#aqiNumber"), tab.text("#levelName"), tab.text("#welcome"))))
    case("F02", "Functional", "Black-box", "Dashboard pollutant panel",
         "Open index.html", "Six pollutant rows (PM2.5, PM10, NO2, SO2, CO, O3)",
         lambda: (tab.js("document.querySelectorAll('#pollutants .prow').length") == 6,
                  "%d rows" % tab.js("document.querySelectorAll('#pollutants .prow').length")))

    def f03():
        tab.page.select_option("#citySel", "Bengaluru")
        a, b, c = tab.text("#aqiNumber"), tab.text("#levelName"), tab.text("#welcome")
        return a == "62" and b == "Satisfactory" and "Bengaluru" in c, "%s / %s / %s" % (a, b, c)
    case("F03", "Functional", "Equivalence partitioning", "Changing city refreshes the dashboard",
         "Choose Bengaluru in the top bar", "AQI 62, Satisfactory, heading says Bengaluru", f03)

    def f04():
        rows = []
        ok = True
        for city in ["Delhi", "Mumbai", "Chandigarh", "Kolkata", "Bengaluru"]:
            tab.page.select_option("#citySel", city)
            shown = (int(tab.text("#aqiNumber")), tab.text("#levelName"))
            want = tab.js("[CITIES['%s'].aqi, getLevel(CITIES['%s'].aqi).name]" % (city, city))
            ok = ok and shown == tuple(want)
            rows.append("%s %d %s" % (city, shown[0], shown[1]))
        return ok, "; ".join(rows)
    case("F04", "Functional", "Equivalence partitioning", "All five cities: number and category agree",
         "Select each city in turn", "Number shown = calculated AQI and badge = matching category", f04)
    tab.close()

    # --- navigation
    tab = Tab(browser).go("index.html")

    def f05():
        seen = []
        for index, (path, title) in enumerate(PAGES):
            tab.page.click("nav a:nth-child(%d)" % (index + 1))
            tab.page.wait_for_load_state("load")
            active = tab.text("nav a.active")
            seen.append(active)
            if not tab.page.url.endswith(path) or active != title:
                return False, "link %d went to %s, active=%s" % (index + 1, tab.page.url, active)
        return True, "7 links followed; highlighted: %s" % ", ".join(seen)
    case("F05", "Functional", "Black-box", "Sidebar: every link opens the right page and is highlighted",
         "Click the 7 sidebar links one after another", "Correct URL and matching active item each time", f05)
    case("F05b", "Functional", "Error guessing", "No uncaught JavaScript errors while navigating",
         "Same navigation as F05", "Error list is empty", lambda: (not tab.errors, "errors: %s" % (tab.errors or "none")))
    tab.close()

    # --- theme + city persistence (real browser localStorage)
    tab = Tab(browser).go("index.html")

    def f06():
        tab.page.click("#themeBtn")
        dark = tab.js("document.documentElement.dataset.theme")
        tab.page.reload()
        after = tab.js("document.documentElement.dataset.theme")
        button = tab.text("#themeBtn")
        tab.page.click("#themeBtn")
        back = tab.js("document.documentElement.dataset.theme")
        return (dark, after, back) == ("dark", "dark", "light"), "after click=%s, after reload=%s (button '%s'), clicked again=%s" % (dark, after, button, back)
    case("F06", "Functional", "State transition", "Theme toggle survives a real page reload",
         "Click Dark mode, reload, click again", "dark -> still dark after reload -> light", f06)

    def f07():
        tab.page.select_option("#citySel", "Mumbai")
        tab.go("pages/aqi.html")
        return tab.js("document.getElementById('citySel').value") == "Mumbai" and tab.text("#aqiNumber") == "96", \
            "selector=%s, AQI=%s" % (tab.js("document.getElementById('citySel').value"), tab.text("#aqiNumber"))
    case("F07", "Functional", "State transition", "Chosen city is remembered on another page",
         "Choose Mumbai on the dashboard, then open AQI Overview", "Mumbai still selected, AQI 96", f07)
    tab.close()

    # --- AQI overview
    tab = Tab(browser).go("pages/aqi.html")

    def f08():
        rows = tab.js("[...document.querySelectorAll('#compare tr')].map(r => [r.children[0].textContent, +r.children[1].textContent])")
        values = [r[1] for r in rows]
        return len(rows) == 5 and values == sorted(values, reverse=True) and rows[0][0].startswith("Delhi"), \
            ", ".join("%s %d" % (r[0].replace(" (selected)", ""), r[1]) for r in rows)
    case("F08", "Functional", "Black-box", "City comparison table is sorted highest AQI first",
         "Open AQI Overview", "5 rows, descending AQI, Delhi first", f08)

    def f09():
        tab.page.click("#compare tr[data-city='Mumbai']")
        sel = tab.js("document.getElementById('citySel').value")
        return sel == "Mumbai" and tab.text("#aqiNumber") == "96" and "(selected)" in tab.text("#compare tr[data-city='Mumbai']"), \
            "selector=%s, hero AQI=%s" % (sel, tab.text("#aqiNumber"))
    case("F09", "Functional", "Black-box", "Clicking a table row selects that city",
         "Click the Mumbai row", "Top-bar selector and hero card switch to Mumbai (96)", f09)

    def f10():
        tab.page.select_option("#hours", "12")
        h12 = tab.js("charts.hourChart.data.labels.length")
        tab.page.select_option("#days", "30")
        d30 = tab.js("charts.dayChart.data.labels.length")
        return (h12, d30) == (12, 30), "hourly bars=%d, daily bars=%d" % (h12, d30)
    case("F10", "Functional", "Equivalence partitioning", "Hour and day selectors change the charts",
         "Choose 'first 12 h' and '30 days'", "12 hourly bars and 30 daily bars", f10)
    case("F11", "Functional", "Black-box", "Category table ranges",
         "Open AQI Overview", "Six rows with ranges 0-50 ... 401-500",
         lambda: (tab.js("[...document.querySelectorAll('#levels tr')].map(r => r.children[1].textContent).join(',')") == "0-50,51-100,101-200,201-300,301-400,401-500",
                  tab.js("[...document.querySelectorAll('#levels tr')].map(r => r.children[1].textContent).join(', ')")))
    tab.close()

    # --- charts and chart library loading
    tab = Tab(browser, cdn="block").go("pages/analytics.html")
    case("F12", "Functional", "Black-box", "Analytics page draws all five charts",
         "Open Analytics (CDN unreachable, local Chart.js copy used)", "Five Chart.js charts exist, no fallback message",
         lambda: (sorted(tab.js("Object.keys(charts)")) == ["dailyChart", "patternChart", "pmChart", "polChart", "weeklyChart"] and tab.js("document.querySelectorAll('.empty').length") == 0,
                  "charts: %s" % ", ".join(sorted(tab.js("Object.keys(charts)")))))
    tab.close()

    tab = Tab(browser, cdn="serve").go("pages/analytics.html")
    case("F13", "Functional", "Black-box", "Chart.js loads from the CDN when it is reachable",
         "CDN request answered with Chart.js 4.4.1 (test simulates an online CDN)", "Charts drawn and the local copy is NOT requested",
         lambda: (tab.js("typeof Chart") == "function" and not any("js/vendor" in u for u in tab.requests) and len(tab.js("Object.keys(charts)")) == 5,
                  "local copy requested: %s" % any("js/vendor" in u for u in tab.requests)))
    tab.close()

    tab = Tab(browser, cdn="block", vendor="block").go("pages/analytics.html")
    case("F14", "Functional", "Error guessing", "Both CDN and local copy missing: friendly message, page still works",
         "Block Chart.js completely and open Analytics", "Message 'The chart could not load', no uncaught errors, stats text still shown",
         lambda: ("could not load" in tab.text(".chartbox") and not tab.errors and tab.text("#stats").startswith("Last 14 days"),
                  "message shown, errors=%s, stats='%s'" % (tab.errors or "none", tab.text("#stats")[:40])))
    tab.close()

    # --- analytics
    tab = Tab(browser).go("pages/analytics.html")

    def f15():
        out = []
        for days in (7, 30, 14):
            tab.page.click("#daySeg button[data-v='%d']" % days)
            out.append((tab.js("charts.dailyChart.data.labels.length"), tab.text("#stats").startswith("Last %d days" % days)))
        return out == [(7, True), (30, True), (14, True)], "bars/text for 7, 30, 14 days: %s" % out
    case("F15", "Functional", "Equivalence partitioning", "Date-range buttons",
         "Click 7, 30 and 14 days", "Chart length and summary sentence follow the choice", f15)

    def f16():
        data = tab.js("charts.dailyChart.data.datasets[0].data")
        text = tab.text("#stats")
        avg, lo, hi = js_round(sum(data) / len(data)), min(data), max(data)
        ok = ("average AQI %d" % avg) in text and ("(%d)" % lo) in text and ("(%d)" % hi) in text
        return ok, "chart data gives avg %d, low %d, high %d; page says: %s" % (avg, lo, hi, text[len("Last 14 days in Delhi: "):])
    case("F16", "Functional", "Cross-check", "Summary numbers match the plotted data",
         "Recalculate average, lowest, highest from the chart's own values", "Same three numbers as the page sentence", f16)
    tab.close()

    # --- forecast
    tab = Tab(browser).go("pages/forecast.html")

    def f17():
        counts = []
        for h in (6, 24, 12):
            tab.page.click("#rangeSeg button[data-v='%d']" % h)
            counts.append(tab.js("document.querySelectorAll('#strip .chip').length"))
        tab.page.select_option("#activity", "jog")
        return counts == [6, 24, 12] and "jogging" in tab.text("#windows"), "chips for 6/24/12 h: %s; text mentions jogging: %s" % (counts, "jogging" in tab.text("#windows"))
    case("F17", "Functional", "Equivalence partitioning", "Hour range and activity controls",
         "Click 6 h, 24 h, 12 h; choose Jogging", "6, 24, 12 hour cards; advice text names jogging", f17)

    def f18():
        tab.page.click("#rangeSeg button[data-v='12']")
        vals = tab.js("[...document.querySelectorAll('#strip .chip b')].map(b => +b.textContent)")
        avgs = [js_round((vals[i] + vals[i + 1]) / 2) for i in range(len(vals) - 1)]
        text = tab.text("#windows")
        return ("average AQI %d" % min(avgs)) in text and ("average AQI %d" % max(avgs)) in text, \
            "from the 12 cards: lowest 2 h avg=%d, highest=%d; page: %s" % (min(avgs), max(avgs), " | ".join(text.split("\n")[:4]))
    case("F18", "Functional", "Cross-check", "Lower / higher window agree with the hourly cards",
         "Recalculate every 2-hour average from the 12 cards", "Page's lowest and highest averages equal the recalculated ones", f18)
    case("F19", "Functional", "Black-box", "Parts-of-day table",
         "Open Best Time Outdoors", "Four periods listed",
         lambda: (tab.js("document.querySelectorAll('#periods tr').length") == 4, "%d rows" % tab.js("document.querySelectorAll('#periods tr').length")))
    tab.close()

    # --- advisory
    tab = Tab(browser).go("pages/advisory.html")

    def f20():
        buttons = tab.js("[...document.querySelectorAll('#levelBtns button')].map(b => b.textContent)")
        on = tab.text("#levelBtns button.on")
        rows = tab.js("document.querySelectorAll('#advList dt').length")
        return len(buttons) == 6 and on == "Very Poor" and rows == 5, "buttons=%s; default selected=%s; advice rows=%d" % (len(buttons), on, rows)
    case("F20", "Functional", "Black-box", "Advisory: six categories, city's category preselected, five advice rows",
         "Open Health Advisory with Delhi", "6 buttons, 'Very Poor' selected, 5 advice entries", f20)

    def f21():
        tab.page.click("#levelBtns button[data-v='0']")
        title = tab.text("#advTitle")
        tab.page.select_option("#citySel", "Mumbai")
        still = tab.text("#levelBtns button.on")
        note = tab.text("#curNote")
        return title.startswith("Good") and still == "Good" and "Mumbai" in note and "Satisfactory" in note, "title='%s'; after city change selected=%s; note='%s'" % (title[:20], still, note)
    case("F21", "Functional", "State transition", "Chosen advisory category stays when the city changes",
         "Click Good, then switch city to Mumbai", "Good stays selected; note says Mumbai is Satisfactory", f21)
    tab.close()

    tab = Tab(browser).go("pages/about.html")
    case("F22", "Functional", "Black-box", "About page explains scoring and carries the disclaimer",
         "Open About", "Heading, six scoring areas and the 'not medically validated' notice",
         lambda: ("About AirGuard" in tab.text("h1") and "not been medically validated" in tab.text(".notice") and "(up to 40)" in tab.text("ol"),
                  tab.text(".notice")[:80]))
    tab.close()


def exposure_tests(browser):
    tab = Tab(browser).go("pages/exposure.html")

    def error_after(**kw):
        tab.go("pages/exposure.html")
        fill_form(tab, **kw)
        return tab.text("#err")

    base = dict(age="adult", job="student", conds=("none",), hours="2", commute="30")

    def err_case(test_id, title, steps, expected, **override):
        args = dict(base)
        args.update(override)
        case(test_id, "Exposure form", "Equivalence / boundary", title, steps, expected,
             lambda: (error_after(**args) == expected, "message: '%s'" % error_after(**args)))

    def ok_case(test_id, title, steps, **override):
        args = dict(base)
        args.update(override)

        def run():
            msg = error_after(**args)
            shown = tab.js("!!document.querySelector('#result .bignum')")
            return msg == "" and shown, "no error, result card shown=%s" % shown
        case(test_id, "Exposure form", "Equivalence / boundary", title, steps, "Accepted, score card appears", run)

    err_case("E01", "Nothing selected", "Press Calculate on an empty form", "Choose an age group.", age="", job="", conds=(), hours="", commute="")
    err_case("E02", "Age chosen, no activity", "Age = Adult only", "Choose your daily activity.", job="", conds=(), hours="", commute="")
    err_case("E03", "No health option ticked", "Age + activity, no checkbox", "Select a health condition, or choose None.", conds=())
    err_case("E04", "'None' combined with another condition", "Tick None and Asthma", "None cannot be selected with another condition.", conds=("none", "asthma"))
    err_case("E05", "Outdoor hours blank", "Hours field left empty", "Outdoor hours must be between 0 and 16.", hours="")
    err_case("E06", "Outdoor hours just below range", "Hours = -1", "Outdoor hours must be between 0 and 16.", hours="-1")
    ok_case("E07", "Outdoor hours at lower limit", "Hours = 0", hours="0")
    ok_case("E08", "Outdoor hours at upper limit", "Hours = 16", hours="16")
    err_case("E09", "Outdoor hours just above range", "Hours = 17", "Outdoor hours must be between 0 and 16.", hours="17")
    err_case("E10", "Commute blank", "Commute field left empty", "Commute time must be between 0 and 300 minutes.", commute="")
    err_case("E11", "Commute just below range", "Commute = -1", "Commute time must be between 0 and 300 minutes.", commute="-1")
    ok_case("E12", "Commute at lower limit", "Commute = 0", commute="0")
    ok_case("E13", "Commute at upper limit", "Commute = 300", commute="300")
    err_case("E14", "Commute just above range", "Commute = 301", "Commute time must be between 0 and 300 minutes.", commute="301")

    def start_in_delhi():
        tab.go("pages/exposure.html")
        tab.page.select_option("#citySel", "Delhi")

    def e15():
        start_in_delhi()
        fill_form(tab, **base)
        score = tab.text("#result .bignum span")
        badge = tab.text("#result .badge")
        rows = tab.js("[...document.querySelectorAll('#result .prow.wide span:last-child')].map(s => s.textContent).join(' ')")
        return score == "38" and "Moderate" in badge and rows == "27/40 5/20 3/10 0/8 0/14 3/8", "score %s, %s, factors %s" % (score, badge, rows)
    case("E15", "Exposure form", "Worked example", "Delhi adult student example",
         "Adult, student, None, 2 h, 30 min, Delhi", "38 / 100, Moderate, factors 27/40 5/20 3/10 0/8 0/14 3/8", e15)

    def e16():
        start_in_delhi()
        fill_form(tab, age="senior", job="traffic", conds=("asthma", "heart"), hours="16", commute="300")
        score, badge = tab.text("#result .bignum span"), tab.text("#result .badge")
        return score == "87" and "Very high" in badge, "score %s, %s" % (score, badge)
    case("E16", "Exposure form", "Worked example", "Highest-risk profile in Delhi",
         "Senior, delivery, asthma + heart, 16 h, 300 min", "87 / 100, Very high (27+20+10+8+14+8)", e16)

    def e17():
        tab.go("pages/exposure.html")
        tab.page.select_option("#citySel", "Bengaluru")
        fill_form(tab, age="adult", job="indoor", conds=("none",), hours="0", commute="0")
        score, badge = tab.text("#result .bignum span"), tab.text("#result .badge")
        return score == "5" and "Low" in badge, "score %s, %s" % (score, badge)
    case("E17", "Exposure form", "Worked example", "Lowest-risk profile in Bengaluru",
         "Adult, mostly indoors, None, 0 h, 0 min, Bengaluru", "5 / 100, Low (only the AQI part: 5)", e17)

    def e18():
        start_in_delhi()
        fill_form(tab, **base)
        before = tab.text("#result .bignum span")
        tab.page.select_option("#citySel", "Bengaluru")
        after, heading = tab.text("#result .bignum span"), tab.text("#result h2")
        return (before, after) == ("38", "16") and "62" in heading, "%s -> %s; heading '%s'" % (before, after, heading)
    case("E18", "Exposure form", "State transition", "Changing the city recalculates the shown result",
         "Calculate for Delhi, then switch city to Bengaluru", "38 changes to 16 without pressing Calculate again", e18)

    def e19():
        start_in_delhi()
        fill_form(tab, **base)
        tab.go("index.html")
        text = tab.text("#expPreview")
        return text == "Your last score: 38/100 (Moderate).", text
    case("E19", "Exposure form", "State transition", "Last score is saved and shown on the dashboard",
         "Calculate, then open the dashboard (real localStorage)", "'Your last score: 38/100 (Moderate).'", e19)

    def e20():
        start_in_delhi()
        fill_form(tab, age="child", job="student", conds=("asthma",), hours="2", commute="30")
        tips = tab.text("#result ul")
        return "healthcare professional" in tips and "extra care" in tips and "not a medical assessment" in tips, "tips include medical-plan, extra-care and disclaimer lines"
    case("E20", "Exposure form", "Decision table", "Suggestions react to child + asthma",
         "Child, student, asthma", "Medical-plan tip, extra-care tip and the disclaimer line", e20)
    tab.close()


def robustness_tests(browser):
    def overflow_all(width, height):
        tab = Tab(browser, width=width, height=height)
        bad = []
        for path, title in PAGES:
            tab.go(path)
            if tab.js("document.documentElement.scrollWidth > window.innerWidth + 1"):
                bad.append(title)
        errors = tab.errors
        tab.close()
        return bad, errors

    def r01():
        bad, errors = overflow_all(1366, 900)
        tab = Tab(browser).go("index.html")
        visible = tab.js("getComputedStyle(document.querySelector('.sidebar')).display !== 'none'")
        tab.close()
        return not bad and visible and not errors, "sidebar visible=%s; pages with sideways scroll: %s; JS errors: %s" % (visible, bad or "none", errors or "none")
    case("R01", "Responsive", "Black-box", "Desktop 1366x900: sidebar visible, no sideways scrolling on all 7 pages",
         "Open every page at 1366 px", "Sidebar shown, no horizontal overflow, no errors", r01)

    def r02():
        bad, errors = overflow_all(390, 844)
        tab = Tab(browser, width=390, height=844).go("index.html")
        closed = tab.js("getComputedStyle(document.querySelector('.sidebar')).display === 'none'")
        tab.page.click("#menuBtn")
        opened = tab.js("getComputedStyle(document.querySelector('.sidebar')).display !== 'none'")
        tab.close()
        return not bad and closed and opened and not errors, "closed at start=%s, opens on Menu=%s; pages with sideways scroll: %s" % (closed, opened, bad or "none")
    case("R02", "Responsive", "Black-box", "Phone 390x844: menu starts closed, opens, no sideways scrolling",
         "Open every page at 390 px, tap Menu on the dashboard", "Sidebar hidden then visible; no horizontal overflow", r02)

    def r03():
        tab = Tab(browser, no_storage=True).go("index.html")
        ok_start = tab.text("#aqiNumber") == "333"
        tab.page.click("#themeBtn")
        dark = tab.js("document.documentElement.dataset.theme")
        tab.go("pages/exposure.html")
        fill_form(tab, age="adult", job="student", conds=("none",), hours="2", commute="30")
        score = tab.text("#result .bignum span")
        errors = tab.errors
        tab.close()
        return ok_start and dark == "dark" and score == "38" and not errors, "dashboard AQI ok=%s, theme switched=%s, score=%s, errors=%s" % (ok_start, dark, score, errors or "none")
    case("R03", "Robustness", "Error guessing", "Browser storage blocked: site still works",
         "Make localStorage throw an error, then use dashboard, theme and exposure form", "Pages work; settings simply are not remembered; no uncaught errors", r03)

    def r04():
        tab = Tab(browser)
        for path, _ in PAGES:
            tab.go(path)
        errors = tab.errors
        tab.close()
        return not errors, "errors over 7 pages: %s" % (errors or "none")
    case("R04", "Robustness", "Error guessing", "No uncaught JavaScript errors on any page at load",
         "Open each of the 7 pages", "Error list empty", r04)

    def r05():
        tab = Tab(browser).go("index.html")
        tab.page.evaluate("localStorage.setItem('ag_city', 'Atlantis'); localStorage.setItem('ag_exposure', '{broken')")
        tab.page.reload()
        ok = tab.text("#aqiNumber") == "333" and tab.text("#expPreview") == "You have not calculated a score yet."
        errors = tab.errors
        tab.close()
        return ok and not errors, "falls back to Delhi and 'not calculated yet'; errors=%s" % (errors or "none")
    case("R05", "Robustness", "Error guessing", "Corrupted saved settings are ignored",
         "Store city 'Atlantis' and broken JSON as the saved score, then reload", "Falls back to Delhi / no score, no crash", r05)


def main():
    server = start_server()
    with sync_playwright() as p:
        browser = p.chromium.launch()
        version = browser.version
        unit_tests(browser)
        functional_tests(browser)
        exposure_tests(browser)
        robustness_tests(browser)
        browser.close()
    server.shutdown()

    fields = ["ID", "Group", "Technique", "Test case", "Input / steps", "Expected result", "Actual result", "Status"]
    with open(OUT_CSV, "w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        writer.writerows(results)

    passed = sum(1 for r in results if r["Status"] == "Pass")
    print("\nChromium %s | %d tests | %d passed | %d failed" % (version, len(results), passed, len(results) - passed))
    print("Results written to", OUT_CSV)


if __name__ == "__main__":
    main()
