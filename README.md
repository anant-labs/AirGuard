# AirGuard

AirGuard is a small frontend project about air quality and personal exposure. It is built with HTML, CSS and JavaScript.

## Run the project

1. Open the `AirGuard` folder in VS Code.
2. Open `index.html` with the Live Server extension.
3. The charts use Chart.js from a CDN. If the CDN cannot be reached, a local copy in `js/vendor` is used, so the charts also work offline.

## What you can try

- Change the city from the top bar.
- Switch between light and dark mode.
- Open AQI Overview to compare the sample city values.
- Use Personal Exposure to calculate a score from the form.
- Use Best Time Outdoors to compare the example hourly values.
- Change the date range on the Analytics page.
- Select an AQI category on Health Advisory.

## Important note about the data

This version does not connect to a live AQI API. The pollutant values of the five cities are made-up sample data stored in `js/data.js`. The AQI of each city is calculated from those pollutant values (highest pollutant sub-index, with breakpoints in the style of the Indian National AQI). Hourly values and historical charts are created with fixed multipliers; they are not a machine-learning forecast. The activity reference values on the Best Time Outdoors page are examples for the chart, not official health limits.

The Personal Exposure Score is a simple demonstration formula. It adds points for AQI, outdoor hours, commute, age group, health conditions and daily activity. Its maximum is 100. It is not a medical assessment.

## Tests

`tests/run_tests.py` runs 57 automated browser tests (see `tests/README.md`). The results and the explanation of the test design are in `documentation/Testing_Report.pdf`.

## Main files

- `index.html` - dashboard
- `pages/` - the other pages
- `css/style.css` - main colours and layout
- `css/responsive.css` - smaller-screen layout
- `js/data.js` - sample pollutant data, AQI calculation and data-building functions
- `js/main.js` - navigation, city selection, theme and shared chart functions
- `js/aqi.js` - dashboard and AQI Overview
- `js/exposure.js` - exposure score form and calculation
- `js/forecast.js` - hourly comparison
- `js/analytics.js` - charts and summary values
- `js/advisory.js` - AQI category advice
- `js/vendor/chart.umd.js` - local copy of Chart.js 4.4.1 (used if the CDN fails)
- `tests/` - automated tests and screenshot script
- `documentation/` - report, design diagrams, testing report, slides, screenshots, dataset

## Project Links and Resources

- [Live Website](https://anant-labs.github.io/AirGuard/)
- [Project Report](./documentation/Project_Report.pdf)
- [Project Presentation](./documentation/Project_Presentation.pdf)
- [Complete Documentation](./documentation/)
- [Project Demonstration Video](https://youtu.be/N5EtAV3PS5U)
- [Project Blog](https://medium.com/@anantmathur1070/airguard-a-step-towards-healthier-lives-and-cleaner-cities-1c4e6e77399f)


## Possible next steps

A later version could connect to a reliable AQI API, show the source and timestamp of each reading, and replace the sample hourly pattern with a properly evaluated forecasting method.
