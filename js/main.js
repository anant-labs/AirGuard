// Shared functions used by the AirGuard pages.

function byId(id) {
  return document.getElementById(id);
}

const PAGE = document.body.dataset.page;
const ROOT = document.body.dataset.root;

// Local storage can be unavailable in some browser settings, so keep the page usable without it.
function readSetting(key, fallback) {
  try {
    return localStorage.getItem(key) || fallback;
  } catch (error) {
    return fallback;
  }
}

function saveSetting(key, value) {
  try {
    localStorage.setItem(key, value);
  } catch (error) {
    // The setting will last only until the page is closed.
  }
}

let currentCity = readSetting('ag_city', 'Delhi');
if (!CITIES[currentCity]) {
  currentCity = 'Delhi';
}

document.documentElement.setAttribute('data-theme', readSetting('ag_theme', 'light'));

const charts = {};
const refreshFunctions = [];

const NAV_ITEMS = [
  ['index.html', 'Dashboard'],
  ['aqi.html', 'AQI Overview'],
  ['exposure.html', 'Personal Exposure'],
  ['forecast.html', 'Best Time Outdoors'],
  ['analytics.html', 'Analytics'],
  ['advisory.html', 'Health Advisory'],
  ['about.html', 'About AirGuard']
];

function getPageLink(file) {
  if (file === 'index.html') {
    return ROOT + 'index.html';
  }

  if (ROOT === '') {
    return 'pages/' + file;
  }

  return file;
}

function getLevel(aqi) {
  for (let i = 0; i < AQI_LEVELS.length; i++) {
    if (aqi <= AQI_LEVELS[i].max) {
      return AQI_LEVELS[i];
    }
  }

  return AQI_LEVELS[AQI_LEVELS.length - 1];
}

function formatHour(hour) {
  const displayHour = hour % 12 || 12;
  return displayHour + (hour < 12 ? ' AM' : ' PM');
}

// Find the lowest or highest average across a group of consecutive hours.
function findWindow(hourData, hoursInWindow, findHighest) {
  if (!Array.isArray(hourData) || hourData.length < hoursInWindow || hoursInWindow < 1) {
    return null;
  }

  let chosenWindow = null;

  for (let start = 0; start <= hourData.length - hoursInWindow; start++) {
    let total = 0;

    for (let offset = 0; offset < hoursInWindow; offset++) {
      total += hourData[start + offset].aqi;
    }

    const average = Math.round(total / hoursInWindow);
    const isBetter = chosenWindow === null ||
      (findHighest ? average > chosenWindow.average : average < chosenWindow.average);

    if (isBetter) {
      chosenWindow = {
        start: hourData[start].hour,
        end: (hourData[start].hour + hoursInWindow) % 24,
        average: average
      };
    }
  }

  return chosenWindow;
}

function formatWindow(windowData) {
  if (!windowData) {
    return 'Not enough hourly data';
  }

  return formatHour(windowData.start) + ' - ' + formatHour(windowData.end);
}

function drawChart(id, type, chartData, yTitle) {
  const canvas = byId(id);
  if (!canvas) {
    return;
  }

  if (typeof Chart === 'undefined') {
    canvas.parentNode.innerHTML = '<p class="empty">The chart could not load. Check your internet connection and refresh the page.</p>';
    return;
  }

  if (charts[id]) {
    charts[id].destroy();
  }

  const pageStyles = getComputedStyle(document.documentElement);
  const gridColor = pageStyles.getPropertyValue('--line').trim();
  Chart.defaults.color = pageStyles.getPropertyValue('--muted').trim();

  if (type === 'line') {
    for (let i = 0; i < chartData.datasets.length; i++) {
      if (chartData.datasets[i].pointRadius === undefined) {
        chartData.datasets[i].pointRadius = 2;
      }
      chartData.datasets[i].tension = 0.3;
    }
  }

  charts[id] = new Chart(canvas, {
    type: type,
    data: chartData,
    options: {
      responsive: true,
      maintainAspectRatio: false,
      plugins: {
        legend: { display: chartData.datasets.length > 1 }
      },
      scales: {
        x: { grid: { color: gridColor } },
        y: {
          beginAtZero: true,
          grid: { color: gridColor },
          title: { display: Boolean(yTitle), text: yTitle }
        }
      }
    }
  });
}

function segment(id, callback) {
  const box = byId(id);
  if (!box) {
    return;
  }

  box.addEventListener('click', function (event) {
    const button = event.target.closest('button');
    if (!button) {
      return;
    }

    const buttons = box.querySelectorAll('button');
    for (let i = 0; i < buttons.length; i++) {
      buttons[i].classList.remove('on');
    }

    button.classList.add('on');
    callback(button.dataset.v);
  });
}

function onRefresh(renderFunction) {
  refreshFunctions.push(renderFunction);
  renderFunction();
}

function refreshAll() {
  for (let i = 0; i < refreshFunctions.length; i++) {
    refreshFunctions[i]();
  }
}

function setCity(name) {
  if (!CITIES[name]) {
    return;
  }

  currentCity = name;
  saveSetting('ag_city', name);

  const citySelect = byId('citySel');
  if (citySelect) {
    citySelect.value = name;
  }

  refreshAll();
}

function buildLayout() {
  const main = document.querySelector('main');
  const layout = document.createElement('div');
  layout.className = 'layout';

  let navigationLinks = '';
  for (let i = 0; i < NAV_ITEMS.length; i++) {
    const item = NAV_ITEMS[i];
    const activeClass = item[0] === PAGE ? ' class="active"' : '';
    navigationLinks += '<a href="' + getPageLink(item[0]) + '"' + activeClass + '>' + item[1] + '</a>';
  }

  let cityOptions = '';
  const cityNames = Object.keys(CITIES);
  for (let i = 0; i < cityNames.length; i++) {
    cityOptions += '<option value="' + cityNames[i] + '">' + cityNames[i] + '</option>';
  }

  layout.innerHTML =
    '<aside class="sidebar">' +
      '<div class="brand"><img src="' + ROOT + 'assets/icons/logo.svg" alt=""><b>AirGuard</b></div>' +
      '<nav aria-label="Main navigation">' + navigationLinks + '</nav>' +
    '</aside>' +
    '<div class="content">' +
      '<header class="topbar">' +
        '<button class="ghost" id="menuBtn" type="button" aria-label="Toggle navigation">Menu</button>' +
        '<label for="citySel" class="tag">Location</label>' +
        '<select id="citySel" aria-label="Choose a city">' + cityOptions + '</select>' +
        '<span class="space"></span>' +
        '<span class="tag">Sample data</span>' +
        '<button class="ghost" id="themeBtn" type="button"></button>' +
      '</header>' +
    '</div>';

  layout.querySelector('.content').appendChild(main);
  document.body.prepend(layout);

  if (window.innerWidth <= 900) {
    layout.classList.add('closed');
  }

  byId('citySel').value = currentCity;
  byId('citySel').addEventListener('change', function (event) {
    setCity(event.target.value);
  });

  byId('menuBtn').addEventListener('click', function () {
    layout.classList.toggle('closed');
  });

  function updateThemeButton() {
    const isDark = document.documentElement.getAttribute('data-theme') === 'dark';
    byId('themeBtn').textContent = isDark ? 'Light mode' : 'Dark mode';
  }

  updateThemeButton();

  byId('themeBtn').addEventListener('click', function () {
    const isDark = document.documentElement.getAttribute('data-theme') === 'dark';
    const nextTheme = isDark ? 'light' : 'dark';

    document.documentElement.setAttribute('data-theme', nextTheme);
    saveSetting('ag_theme', nextTheme);
    updateThemeButton();
    refreshAll();
  });
}

buildLayout();
