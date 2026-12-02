// AirGuard uses sample values in this version. They are for demonstrating the pages,
// not readings from a live AQI service.
// Only the six pollutant values of each city are typed in. The city AQI is calculated from them.

const AQI_LEVELS = [
  { max: 50, name: 'Good', color: '#2e9e57', desc: 'Minimal impact on health.' },
  { max: 100, name: 'Satisfactory', color: '#7cb342', desc: 'Minor breathing discomfort for very sensitive people.' },
  { max: 200, name: 'Moderate', color: '#c99a00', desc: 'Discomfort for people with lung or heart disease, children and older adults.' },
  { max: 300, name: 'Poor', color: '#ef7d1a', desc: 'Breathing discomfort on prolonged exposure.' },
  { max: 400, name: 'Very Poor', color: '#e04b3a', desc: 'Respiratory illness likely on prolonged exposure.' },
  { max: 500, name: 'Severe', color: '#8e1b2e', desc: 'Affects healthy people and seriously affects those with existing illness.' }
];

const POLLUTANTS = {
  pm25: { name: 'PM2.5', unit: 'µg/m³', limit: 60, info: 'Fine particles from vehicles, burning and industry. They can reach deep into the lungs.' },
  pm10: { name: 'PM10', unit: 'µg/m³', limit: 100, info: 'Coarse dust from roads and construction. It can irritate the nose and throat.' },
  no2: { name: 'NO2', unit: 'µg/m³', limit: 80, info: 'A gas released mainly by fuel burning. It can worsen breathing problems.' },
  so2: { name: 'SO2', unit: 'µg/m³', limit: 80, info: 'A gas released when coal and oil are burned. It can irritate airways.' },
  co: { name: 'CO', unit: 'mg/m³', limit: 2, info: 'A colourless gas from incomplete burning. High exposure reduces oxygen delivery.' },
  o3: { name: 'O3', unit: 'µg/m³', limit: 100, info: 'Ground-level ozone forms in sunlight and can trigger coughing.' }
};

const CITIES = {
  Delhi: { temp: 24, hum: 48, p: { pm25: 162, pm10: 278, no2: 58, so2: 14, co: 1.9, o3: 36 } },
  Mumbai: { temp: 31, hum: 72, p: { pm25: 52, pm10: 96, no2: 34, so2: 12, co: 0.9, o3: 48 } },
  Chandigarh: { temp: 27, hum: 55, p: { pm25: 68, pm10: 131, no2: 30, so2: 9, co: 1.1, o3: 52 } },
  Kolkata: { temp: 29, hum: 68, p: { pm25: 84, pm10: 140, no2: 41, so2: 18, co: 1.3, o3: 44 } },
  Bengaluru: { temp: 26, hum: 60, p: { pm25: 28, pm10: 61, no2: 22, so2: 6, co: 0.6, o3: 40 } }
};

// Breakpoints in the style of the Indian National AQI (CPCB):
// [concentration from, concentration to, index from, index to]
const BREAKPOINTS = {
  pm25: [[0, 30, 0, 50], [30, 60, 51, 100], [60, 90, 101, 200], [90, 120, 201, 300], [120, 250, 301, 400], [250, 380, 401, 500]],
  pm10: [[0, 50, 0, 50], [50, 100, 51, 100], [100, 250, 101, 200], [250, 350, 201, 300], [350, 430, 301, 400], [430, 510, 401, 500]],
  no2: [[0, 40, 0, 50], [40, 80, 51, 100], [80, 180, 101, 200], [180, 280, 201, 300], [280, 400, 301, 400], [400, 500, 401, 500]],
  so2: [[0, 40, 0, 50], [40, 80, 51, 100], [80, 380, 101, 200], [380, 800, 201, 300], [800, 1600, 301, 400], [1600, 2000, 401, 500]],
  co: [[0, 1, 0, 50], [1, 2, 51, 100], [2, 10, 101, 200], [10, 17, 201, 300], [17, 34, 301, 400], [34, 50, 401, 500]],
  o3: [[0, 50, 0, 50], [50, 100, 51, 100], [100, 168, 101, 200], [168, 208, 201, 300], [208, 748, 301, 400], [748, 1000, 401, 500]]
};

// Sub-index of one pollutant: a straight-line (linear) position inside its breakpoint range.
function getSubIndex(pollutantKey, value) {
  const ranges = BREAKPOINTS[pollutantKey];

  for (let i = 0; i < ranges.length; i++) {
    const range = ranges[i];
    if (value <= range[1]) {
      const share = (value - range[0]) / (range[1] - range[0]);
      return Math.round(range[2] + share * (range[3] - range[2]));
    }
  }

  return 500;
}

// The AQI of a place is the highest sub-index among its pollutants.
function calculateAQI(pollutants) {
  let highest = 0;

  for (const key in pollutants) {
    highest = Math.max(highest, getSubIndex(key, pollutants[key]));
  }

  return highest;
}

for (const cityName in CITIES) {
  CITIES[cityName].aqi = calculateAQI(CITIES[cityName].p);
}

const ADVICE_LABELS = ['General public', 'Sensitive people', 'Outdoor activity', 'Masks', 'Indoor air'];

const ADVICE = [
  ['Enjoy normal outdoor activities.', 'No special precautions are needed.', 'Normal outdoor activities are fine.', 'A mask is not usually needed for air quality at this level.', 'Ventilate rooms when outdoor air is clean.'],
  ['Air is acceptable for most people.', 'Very sensitive people may notice mild discomfort.', 'Continue normal activity and take a break if you feel unwell.', 'A mask is not usually needed for most people.', 'Open windows during cleaner hours.'],
  ['Reduce long or strenuous activity outdoors.', 'Limit time outside if you are sensitive to air pollution.', 'Choose shorter, lighter activity away from busy roads.', 'A well-fitted N95 or FFP2 mask can reduce particle exposure.', 'Keep windows closed when nearby air is polluted.'],
  ['Limit prolonged outdoor activity.', 'Stay indoors when possible and follow your healthcare plan.', 'Move exercise indoors where practical.', 'A well-fitted N95 or FFP2 mask can reduce particle exposure.', 'Avoid indoor smoke and use a suitable air purifier if available.'],
  ['Avoid strenuous outdoor activity.', 'Stay indoors where possible and seek medical advice if symptoms worsen.', 'Choose light indoor activity instead.', 'Use a well-fitted N95 or FFP2 mask for necessary trips.', 'Keep doors and windows closed when outdoor air is poor.'],
  ['Stay indoors as much as possible.', 'Avoid outdoor exertion and contact a healthcare professional if unwell.', 'Avoid outdoor exercise.', 'Use a well-fitted N95 or FFP2 mask for essential trips.', 'Keep windows closed and avoid adding smoke indoors.']
];

// These multipliers create an example daily pattern. They are not forecast-model output.
const HOUR_FACTORS = [1.16, 1.19, 1.21, 1.22, 1.21, 1.19, 1.16, 1.11, 1.06, 1.0, 0.94, 0.89, 0.84, 0.81, 0.79, 0.78, 0.79, 0.81, 0.84, 0.89, 0.94, 1.0, 1.06, 1.11];
const DAY_FACTORS = [1, 0.9, 1.1, 0.8, 1.2, 0.95, 1.05, 0.85, 1.15, 0.78, 1.22, 0.92, 1.08, 0.88, 1.12, 0.82, 1.18, 0.97, 1.03, 0.86, 1.14, 0.9, 1.1, 0.8, 1.2, 0.94, 1.06, 0.84, 1.16, 0.98];
const WEEK_FACTORS = [0.9, 1.05, 0.95, 1.1, 0.85, 1.0, 1.08, 0.92];

// Make 24 hours of example AQI values for the selected city.
function getHourlyDemoData(city, startHour, count) {
  if (!CITIES[city]) {
    return [];
  }

  if (startHour === undefined) {
    startHour = (new Date().getHours() + 1) % 24;
  }
  if (count === undefined) {
    count = 24;
  }

  const baseAQI = CITIES[city].aqi;
  const hourlyData = [];

  for (let i = 0; i < count; i++) {
    const hour = (startHour + i) % 24;
    hourlyData.push({
      hour: hour,
      aqi: Math.round(baseAQI * HOUR_FACTORS[hour])
    });
  }

  return hourlyData;
}

// Build a sample daily history. The current day uses the city's displayed AQI.
function getDailyDemoData(city, numberOfDays) {
  if (!CITIES[city] || numberOfDays < 1) {
    return [];
  }

  const baseAQI = CITIES[city].aqi;
  const dailyData = [];

  for (let daysAgo = numberOfDays - 1; daysAgo >= 0; daysAgo--) {
    const date = new Date();
    date.setDate(date.getDate() - daysAgo);

    let aqi = baseAQI;
    if (daysAgo > 0) {
      aqi = Math.round(baseAQI * DAY_FACTORS[(daysAgo + city.length) % DAY_FACTORS.length]);
    }

    dailyData.push({
      label: date.toLocaleDateString('en-IN', { day: 'numeric', month: 'short' }),
      aqi: aqi,
      pm25: Math.round(aqi * 0.5),
      pm10: Math.round(aqi * 0.9)
    });
  }

  return dailyData;
}

function getWeeklyDemoAverages(city) {
  if (!CITIES[city]) {
    return [];
  }

  const baseAQI = CITIES[city].aqi;
  const weeklyData = [];

  for (let i = 0; i < WEEK_FACTORS.length; i++) {
    weeklyData.push({
      label: 'Week ' + (i + 1),
      average: Math.round(baseAQI * WEEK_FACTORS[i])
    });
  }

  return weeklyData;
}
