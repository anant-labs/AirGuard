# Tests

`run_tests.py` opens the real pages in Chromium and checks them (57 test cases: unit, functional, exposure form limits, responsive, robustness). It writes `documentation/Test_Results.csv`.
`take_screenshots.py` retakes the images in `documentation/Screenshots`.

    pip install playwright
    playwright install chromium
    python tests/run_tests.py
    python tests/take_screenshots.py

Both scripts start their own small web server, so nothing else needs to be running.
