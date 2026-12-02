// These reference values are only for demonstrating the chart comparison.
// They are not official health limits or medical advice.
const activities = {
  walk: { name: 'walking', referenceValue: 150 },
  jog: { name: 'jogging', referenceValue: 100 },
  cycle: { name: 'cycling', referenceValue: 120 }
};

const dayPeriods = [
  { name: 'Morning (6-10 AM)', hours: [6, 7, 8, 9] },
  { name: 'Afternoon (12-4 PM)', hours: [12, 13, 14, 15] },
  { name: 'Evening (5-9 PM)', hours: [17, 18, 19, 20] },
  { name: 'Late night (10 PM-2 AM)', hours: [22, 23, 0, 1] }
];

let hoursToShow = 12;
let selectedActivity = 'walk';

function render() {
  const allHours = getHourlyDemoData(currentCity);
  const visibleHours = allHours.slice(0, hoursToShow);
  const activity = activities[selectedActivity];

  let hourCards = '';
  for (let i = 0; i < visibleHours.length; i++) {
    const item = visibleHours[i];
    const level = getLevel(item.aqi);

    hourCards += '<div class="chip" style="background:' + level.color + '">' +
      formatHour(item.hour) + '<b>' + item.aqi + '</b></div>';
  }
  byId('strip').innerHTML = hourCards;

  const referenceLine = visibleHours.map(function () {
    return activity.referenceValue;
  });

  drawChart('fChart', 'line', {
    labels: visibleHours.map(function (item) { return formatHour(item.hour); }),
    datasets: [
      {
        label: 'Sample AQI',
        data: visibleHours.map(function (item) { return item.aqi; }),
        borderColor: '#0e8f9b',
        backgroundColor: '#0e8f9b'
      },
      {
        label: 'Illustrative activity reference',
        data: referenceLine,
        borderColor: '#e04b3a',
        borderDash: [6, 4],
        pointRadius: 0
      }
    ]
  }, 'AQI');

  const betterWindow = findWindow(visibleHours, 2, false);
  const worseWindow = findWindow(visibleHours, 2, true);
  let suggestion;

  if (betterWindow && betterWindow.average <= activity.referenceValue) {
    suggestion = 'The sample values stay below the illustrative reference during this window.';
  } else {
    suggestion = 'The sample values do not stay below the illustrative reference for a full two-hour window.';
  }

  byId('windows').innerHTML =
    '<dl>' +
      '<dt>Lower-AQI window</dt><dd>' + formatWindow(betterWindow) +
      (betterWindow ? ', average AQI ' + betterWindow.average : '') + '</dd>' +
      '<dt>Higher-AQI window</dt><dd>' + formatWindow(worseWindow) +
      (worseWindow ? ', average AQI ' + worseWindow.average : '') + '</dd>' +
      '<dt>For ' + activity.name + '</dt><dd>' + suggestion + '</dd>' +
    '</dl>';

  let periodRows = '';
  for (let i = 0; i < dayPeriods.length; i++) {
    const period = dayPeriods[i];
    let total = 0;
    let count = 0;

    for (let j = 0; j < allHours.length; j++) {
      if (period.hours.includes(allHours[j].hour)) {
        total += allHours[j].aqi;
        count++;
      }
    }

    const average = count ? Math.round(total / count) : 0;
    const level = getLevel(average);
    const category = count ? '<span class="badge" style="background:' + level.color + '">' + level.name + '</span>' : '-';

    periodRows += '<tr><td>' + period.name + '</td><td>' + (count ? average : '-') + '</td><td>' + category + '</td></tr>';
  }

  byId('periods').innerHTML = periodRows;
}

segment('rangeSeg', function (value) {
  hoursToShow = Number(value);
  render();
});

byId('activity').addEventListener('change', function (event) {
  selectedActivity = event.target.value;
  render();
});

onRefresh(render);
