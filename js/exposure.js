// Points used by the simple exposure estimate. The maximum possible total is 100.
const agePoints = { child: 8, teen: 4, adult: 0, senior: 8 };
const conditionPoints = { asthma: 12, heart: 8 };
const activityPoints = { indoor: 0, student: 3, outdoor: 8, traffic: 8 };

const scoreCategories = [
  { max: 24, name: 'Low', color: '#2e9e57' },
  { max: 49, name: 'Moderate', color: '#c99a00' },
  { max: 74, name: 'High', color: '#ef7d1a' },
  { max: 100, name: 'Very high', color: '#e04b3a' }
];

function calculateExposureScore(input, aqi) {
  let healthPoints = 0;

  for (let i = 0; i < input.conds.length; i++) {
    healthPoints += conditionPoints[input.conds[i]] || 0;
  }
  // The health section is worth at most 14 points, even if both options are selected.
  healthPoints = Math.min(healthPoints, 14);

  const outdoorHours = Math.min(input.hours, 8);
  const commuteMinutes = Math.min(input.commute, 120);

  const factors = [
    { label: 'Current AQI level', points: Math.round(Math.min(aqi, 500) / 500 * 40), max: 40 },
    { label: 'Time spent outdoors', points: Math.round(outdoorHours / 8 * 20), max: 20 },
    { label: 'Daily commute', points: Math.round(commuteMinutes / 120 * 10), max: 10 },
    { label: 'Age group', points: agePoints[input.age], max: 8 },
    { label: 'Health conditions', points: healthPoints, max: 14 },
    { label: 'Daily activity', points: activityPoints[input.job], max: 8 }
  ];

  let score = 0;
  for (let i = 0; i < factors.length; i++) {
    score += factors[i].points;
  }

  let category = scoreCategories[scoreCategories.length - 1];
  for (let i = 0; i < scoreCategories.length; i++) {
    if (score <= scoreCategories[i].max) {
      category = scoreCategories[i];
      break;
    }
  }

  return { score: score, category: category, factors: factors };
}

function getRecommendations(result, input) {
  const adviceByCategory = {
    Low: [
      'Normal outdoor routines are generally fine at this sample AQI level.',
      'Check the Best Time Outdoors page to compare the example hourly values.'
    ],
    Moderate: [
      'Consider shortening long outdoor sessions.',
      'Use the hourly comparison to plan around lower sample AQI values.'
    ],
    High: [
      'Reduce time near busy roads and other pollution sources.',
      'Consider a well-fitted N95 or FFP2 mask when particle pollution is high.',
      'Move strenuous exercise indoors where practical.'
    ],
    'Very high': [
      'Limit outdoor activity when air quality is poor.',
      'Use a well-fitted N95 or FFP2 mask for necessary trips.',
      'Avoid adding smoke or dust indoors.'
    ]
  };

  const tips = adviceByCategory[result.category.name].slice();

  if (input.conds.includes('asthma')) {
    tips.push('Follow the advice and medication plan given by your healthcare professional.');
  }
  if (input.conds.includes('heart')) {
    tips.push('Avoid strenuous activity when air quality is poor and follow your healthcare plan.');
  }
  if (input.age === 'child' || input.age === 'senior') {
    tips.push('Take extra care when planning longer outdoor activities.');
  }

  tips.push('This score is an educational estimate, not a medical assessment.');
  return tips;
}

function validateExposureInput(input) {
  if (!input.age) {
    return 'Choose an age group.';
  }
  if (!input.job) {
    return 'Choose your daily activity.';
  }
  if (input.conds.length === 0) {
    return 'Select a health condition, or choose None.';
  }
  if (input.conds.includes('none') && input.conds.length > 1) {
    return 'None cannot be selected with another condition.';
  }
  if (Number.isNaN(input.hours) || input.hours < 0 || input.hours > 16) {
    return 'Outdoor hours must be between 0 and 16.';
  }
  if (Number.isNaN(input.commute) || input.commute < 0 || input.commute > 300) {
    return 'Commute time must be between 0 and 300 minutes.';
  }

  return '';
}

let lastInput = null;

function showResult() {
  if (!lastInput) {
    return;
  }

  const aqi = CITIES[currentCity].aqi;
  const result = calculateExposureScore(lastInput, aqi);
  const tips = getRecommendations(result, lastInput);

  let factorRows = '';
  for (let i = 0; i < result.factors.length; i++) {
    const factor = result.factors[i];
    const barWidth = factor.points / factor.max * 100;

    factorRows += '<div class="prow wide">' +
      '<span>' + factor.label + '</span>' +
      '<div class="bar"><i style="width:' + barWidth + '%; background:' + result.category.color + '"></i></div>' +
      '<span>' + factor.points + '/' + factor.max + '</span>' +
      '</div>';
  }

  let tipItems = '';
  for (let i = 0; i < tips.length; i++) {
    tipItems += '<li>' + tips[i] + '</li>';
  }

  byId('result').innerHTML =
    '<h2>Your exposure in ' + currentCity + ' (sample AQI ' + aqi + ')</h2>' +
    '<div class="bignum" style="border-color:' + result.category.color + '"><span>' + result.score + '</span><small>out of 100</small></div>' +
    '<p><span class="badge" style="background:' + result.category.color + '">' + result.category.name + ' exposure estimate</span></p>' +
    '<h2 class="section-gap">What contributed</h2>' + factorRows +
    '<h2 class="section-gap">Suggestions</h2><ul>' + tipItems + '</ul>' +
    '<p class="notice">The formula uses sample AQI values and simple point weights. It is for a college project demonstration, not a medical tool.</p>';

  try {
    localStorage.setItem('ag_exposure', JSON.stringify({
      score: result.score,
      category: result.category.name
    }));
  } catch (error) {
    // The result still appears even if the browser blocks local storage.
  }
}

byId('expForm').addEventListener('submit', function (event) {
  event.preventDefault();

  const checkedBoxes = document.querySelectorAll('input[name="cond"]:checked');
  const conditions = [];
  for (let i = 0; i < checkedBoxes.length; i++) {
    conditions.push(checkedBoxes[i].value);
  }

  const input = {
    age: byId('age').value,
    job: byId('job').value,
    hours: parseFloat(byId('hours').value),
    commute: parseFloat(byId('commute').value),
    conds: conditions
  };

  const errorMessage = validateExposureInput(input);
  byId('err').textContent = errorMessage;

  if (errorMessage) {
    return;
  }

  lastInput = input;
  showResult();
});

onRefresh(showResult);
