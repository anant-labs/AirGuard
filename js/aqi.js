function showPollutants(cityName, showDetails) {
  const cityData = CITIES[cityName];
  const pollutantNames = Object.keys(POLLUTANTS);
  let html = '';

  for (let i = 0; i < pollutantNames.length; i++) {
    const key = pollutantNames[i];
    const pollutant = POLLUTANTS[key];
    const value = cityData.p[key];
    const percentage = Math.min((value / pollutant.limit) * 100, 100);

    let barColor = '#2e9e57';
    if (percentage >= 100) {
      barColor = '#e04b3a';
    } else if (percentage > 66) {
      barColor = '#ef7d1a';
    }

    html += '<div class="prow">' +
      '<b>' + pollutant.name + '</b>' +
      '<div class="bar"><i style="width:' + percentage + '%; background:' + barColor + '"></i></div>' +
      '<span>' + value + ' ' + pollutant.unit + '</span>';

    if (showDetails) {
      html += '<small>' + pollutant.info + '</small>';
    }

    html += '</div>';
  }

  byId('pollutants').innerHTML = html;
}

function render() {
  const cityData = CITIES[currentCity];
  const level = getLevel(cityData.aqi);
  const levelIndex = AQI_LEVELS.indexOf(level);

  byId('aqiNumber').textContent = cityData.aqi;
  byId('aqiBox').style.borderColor = level.color;
  byId('levelName').textContent = level.name;
  byId('levelName').style.backgroundColor = level.color;
  byId('levelDesc').textContent = level.desc;
  byId('meta').textContent = currentCity + ' | ' + cityData.temp + '°C | ' + cityData.hum + '% humidity | sample data';

  showPollutants(currentCity, PAGE === 'aqi.html');

  if (PAGE === 'index.html') {
    renderDashboard(levelIndex);
  } else {
    renderOverview();
  }
}

function renderDashboard(levelIndex) {
  const hour = new Date().getHours();
  let greeting = 'Good evening';

  if (hour < 12) {
    greeting = 'Good morning';
  } else if (hour < 17) {
    greeting = 'Good afternoon';
  }

  byId('welcome').textContent = greeting + ' - air in ' + currentCity;
  byId('advice').textContent = ADVICE[levelIndex][0];

  const hourlyData = getHourlyDemoData(currentCity);
  const betterWindow = findWindow(hourlyData, 2, false);
  byId('bestPreview').textContent = formatWindow(betterWindow) +
    ' (average AQI ' + betterWindow.average + ', sample data)';

  let savedScore = null;
  try {
    savedScore = JSON.parse(localStorage.getItem('ag_exposure'));
  } catch (error) {
    savedScore = null;
  }

  if (savedScore && typeof savedScore.score === 'number') {
    byId('expPreview').textContent = 'Your last score: ' + savedScore.score + '/100 (' + savedScore.category + ').';
  } else {
    byId('expPreview').textContent = 'You have not calculated a score yet.';
  }

  const lastSevenDays = getDailyDemoData(currentCity, 7);
  drawChart('trendChart', 'line', {
    labels: lastSevenDays.map(function (day) { return day.label; }),
    datasets: [{
      label: 'AQI',
      data: lastSevenDays.map(function (day) { return day.aqi; }),
      borderColor: '#0f7a4f',
      backgroundColor: '#0f7a4f'
    }]
  }, 'AQI');
}

let hoursShown = 24;
let daysShown = 7;

function renderOverview() {
  const hourlyData = getHourlyDemoData(currentCity, undefined, 24).slice(0, hoursShown);
  drawChart('hourChart', 'bar', {
    labels: hourlyData.map(function (item) { return formatHour(item.hour); }),
    datasets: [{
      label: 'Sample AQI',
      data: hourlyData.map(function (item) { return item.aqi; }),
      backgroundColor: hourlyData.map(function (item) { return getLevel(item.aqi).color; })
    }]
  }, 'AQI');

  const dailyData = getDailyDemoData(currentCity, daysShown);
  drawChart('dayChart', 'bar', {
    labels: dailyData.map(function (day) { return day.label; }),
    datasets: [{
      label: 'Sample AQI',
      data: dailyData.map(function (day) { return day.aqi; }),
      backgroundColor: dailyData.map(function (day) { return getLevel(day.aqi).color; })
    }]
  }, 'AQI');

  const cityNames = Object.keys(CITIES);
  cityNames.sort(function (a, b) {
    return CITIES[b].aqi - CITIES[a].aqi;
  });

  let cityRows = '';
  for (let i = 0; i < cityNames.length; i++) {
    const name = cityNames[i];
    const cityLevel = getLevel(CITIES[name].aqi);
    const selectedText = name === currentCity ? ' (selected)' : '';

    cityRows += '<tr class="click" data-city="' + name + '">' +
      '<td>' + name + selectedText + '</td>' +
      '<td>' + CITIES[name].aqi + '</td>' +
      '<td><span class="badge" style="background:' + cityLevel.color + '">' + cityLevel.name + '</span></td>' +
      '</tr>';
  }
  byId('compare').innerHTML = cityRows;

  let levelRows = '';
  for (let i = 0; i < AQI_LEVELS.length; i++) {
    const level = AQI_LEVELS[i];
    const lowerLimit = i === 0 ? 0 : AQI_LEVELS[i - 1].max + 1;

    levelRows += '<tr><td><span class="badge" style="background:' + level.color + '">' + level.name + '</span></td>' +
      '<td>' + lowerLimit + '-' + level.max + '</td>' +
      '<td>' + level.desc + '</td></tr>';
  }
  byId('levels').innerHTML = levelRows;
}

if (PAGE === 'aqi.html') {
  byId('hours').addEventListener('change', function (event) {
    hoursShown = Number(event.target.value);
    render();
  });

  byId('days').addEventListener('change', function (event) {
    daysShown = Number(event.target.value);
    render();
  });

  byId('compare').addEventListener('click', function (event) {
    const row = event.target.closest('tr[data-city]');
    if (row) {
      setCity(row.dataset.city);
    }
  });
}

onRefresh(render);
