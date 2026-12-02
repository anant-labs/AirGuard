# Website screenshots

These images were taken from the running website (served over http and opened in Chromium) with `tests/take_screenshots.py`. Charts are drawn because Chart.js is available (from the CDN or from the local copy in `js/vendor`). The data shown is sample data for Delhi unless the file name says otherwise.

| File | Shows |
|---|---|
| 01_Dashboard | Dashboard with the 7-day chart |
| 02_Dark_Mode | Dashboard in dark mode |
| 03_AQI_Overview | Pollutants, city comparison, hourly and daily charts |
| 04_Exposure_Form | Empty exposure form |
| 05_Exposure_Validation_Error | Message shown when the empty form is submitted |
| 06_Exposure_Result | Delhi example, adult student, 2 h outdoors, 30 min commute: 38/100 |
| 07_Best_Time_Outdoors | Hourly cards, chart and lower/higher AQI windows |
| 08_Analytics | Five charts and the summary sentence |
| 09_Health_Advisory | Advice for the selected category |
| 10_About | Problem, features and scoring explanation |
| 11_Mobile_Dashboard / 12_Mobile_Menu | Phone width (390 px), menu closed and open |
| 13_Mobile_Health_Advisory | Phone width after the button-wrapping fix |

To retake them: `python tests/take_screenshots.py`.
