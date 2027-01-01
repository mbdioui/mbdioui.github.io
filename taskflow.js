const filter = document.querySelector('#module');
if (filter) {
  function filterLessons() {
    for (const card of document.querySelectorAll('.lesson-card')) {
      card.classList.toggle('lesson-card--hidden', !!filter.value && card.dataset.module !== filter.value);
    }
  }
  filter.addEventListener('change', filterLessons);
  window.addEventListener('pageshow', filterLessons);
}

const tabs = [...document.querySelectorAll('.lesson-tabs__btn')];
if (tabs.length) {
  function showTab() {
    const current = tabs.find(tab => tab.hash === location.hash) || tabs[0];
    for (const tab of tabs) {
      const active = tab === current;
      tab.classList.toggle('is-active', active);
      tab.setAttribute('aria-current', String(active));
      document.querySelector(tab.hash).classList.toggle('is-active', active);
    }
    if (location.hash === current.hash) {
      current.scrollIntoView({block: 'nearest', inline: 'nearest', behavior: 'instant'});
      document.querySelector(current.hash).scrollIntoView({block: 'start', behavior: 'instant'});
    }
  }
  window.addEventListener('hashchange', showTab);
  showTab();
}

for (const question of document.querySelectorAll('.quiz-question')) {
  const options = question.querySelectorAll('.quiz-option');
  for (const option of options) {
    option.addEventListener('click', () => {
      for (const choice of options) {
        choice.disabled = true;
        if (choice.dataset.correct === 'true') choice.classList.add('is-correct');
      }
      const correct = option.dataset.correct === 'true';
      if (!correct) option.classList.add('is-wrong');
      question.classList.add(correct ? 'is-correct' : 'is-wrong');
      question.querySelector('.quiz-explanation').classList.add('is-revealed');
    });
  }
}
