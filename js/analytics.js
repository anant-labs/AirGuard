let daysToShow = 14;

function render() {
  const dailyData = getDailyDemoData(currentCity, daysToShow);
  const labels = dailyData.map(function (day) { return day.label; });

  drawChart('dailyChart', 'line', {
    labels: labels,
    datasets: [{
      label: 'Sample AQI',
      data: dailyData.map(function (day) { return day.aqi; }),
      borderColor: '#0f7a4f',
      backgroundColor: '#0f7a4f'
    }]
  }, 'AQI');

  drawChart('pmChart', 'line', {
    labels: labels,
    datasets: [
      { label: 'PM2.5 (sample)', data: dailyData.map(function (day) { return day.pm25; }), borderColor: '#e04b3a' },
      { label: 'PM10 (sample)', data: dailyData.map(function (day) { return day.pm10; }), borderColor: '#0e8f9b' }
    ]
  }, 'µg/m³');

  const pollutantKeys = Object.keys(POLLUTANTS);
  drawChart('polChart', 'bar', {
    labels: pollutantKeys.map(function (key) { return POLLUTANTS[key].name; }),
    datasets: [{
      label: '% of daily standard',
      data: pollutantKeys.map(function (key) {
        return Math.round(CITIES[currentCity].p[key] / POLLUTANTS[key].limit * 100);
      }),
      backgroundColor: '#0e8f9b'
    }]
  }, '% of standard');

  const weeklyData = getWeeklyDemoAverages(currentCity);
  drawChart('weeklyChart', 'bar', {
    labels: weeklyData.map(function (week) { return week.label; }),
    datasets: [{
      label: 'Average AQI (sample)',
      data: weeklyData.map(function (week) { return week.average; }),
      backgroundColor: weeklyData.map(function (week) { return getLevel(week.average).color; })
    }]
  }, 'AQI');

  const hourlyData = getHourlyDemoData(currentCity, 0, 24);
  drawChart('patternChart', 'line', {
    labels: hourlyData.map(function (hour) { return formatHour(hour.hour); }),
    datasets: [{
      label: 'Typical AQI (sample)',
      data: hourlyData.map(function (hour) { return hour.aqi; }),
      borderColor: '#0f7a4f'
    }]
  }, 'AQI');

  let bestDay = dailyData[0];
  let worstDay = dailyData[0];
  let total = 0;

  for (let i = 0; i < dailyData.length; i++) {
    if (dailyData[i].aqi < bestDay.aqi) {
      bestDay = dailyData[i];
    }
    if (dailyData[i].aqi > worstDay.aqi) {
      worstDay = dailyData[i];
    }
    total += dailyData[i].aqi;
  }

  const average = Math.round(total / dailyData.length);
  byId('stats').textContent = 'Last ' + daysToShow + ' days in ' + currentCity +
    ': average AQI ' + average + ', lowest day ' + bestDay.label + ' (' + bestDay.aqi +
    '), highest day ' + worstDay.label + ' (' + worstDay.aqi + ').';
}

segment('daySeg', function (value) {
  daysToShow = Number(value);
  render();
});

onRefresh(render);
