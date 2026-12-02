let selectedLevel = null;

function render() {
  const currentLevel = AQI_LEVELS.indexOf(getLevel(CITIES[currentCity].aqi));
  if (selectedLevel === null) {
    selectedLevel = currentLevel;
  }

  let buttons = '';
  for (let i = 0; i < AQI_LEVELS.length; i++) {
    const activeClass = i === selectedLevel ? 'on' : '';
    buttons += '<button type="button" data-v="' + i + '" class="' + activeClass + '">' +
      AQI_LEVELS[i].name + '</button>';
  }
  byId('levelBtns').innerHTML = buttons;

  const level = AQI_LEVELS[selectedLevel];
  byId('advTitle').innerHTML =
    '<span class="badge" style="background:' + level.color + '">' + level.name + '</span> ' + level.desc;

  let adviceRows = '';
  for (let i = 0; i < ADVICE_LABELS.length; i++) {
    adviceRows += '<dt>' + ADVICE_LABELS[i] + '</dt><dd>' + ADVICE[selectedLevel][i] + '</dd>';
  }
  byId('advList').innerHTML = adviceRows;

  byId('curNote').textContent = currentCity + ' is in the ' + AQI_LEVELS[currentLevel].name +
    ' category in this sample dataset.';
}

byId('levelBtns').addEventListener('click', function (event) {
  const button = event.target.closest('button[data-v]');
  if (!button) {
    return;
  }

  selectedLevel = Number(button.dataset.v);
  render();
});

onRefresh(render);
