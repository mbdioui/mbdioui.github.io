const english = document.documentElement.lang === 'en';
const tr = (en, fr) => english ? en : fr;

// Storage can be disabled. Browsing, practice and quiz attempts still work.
function read(key, session = false) {
  try {
    return JSON.parse((session ? sessionStorage : localStorage).getItem('taskflow.' + key));
  } catch {
    return null;
  }
}
function save(key, value, session = false) {
  try {
    (session ? sessionStorage : localStorage).setItem('taskflow.' + key, JSON.stringify(value));
    return true;
  } catch {
    return false;
  }
}

const filter = document.querySelector('#module');
if (filter) {
  const search = document.querySelector('#search');
  const clear = document.querySelector('.filter-status button');
  const status = document.querySelector('.filter-status [role=status]');
  const cards = [...document.querySelectorAll('.lesson-card')];
  const free = cards.filter(card => card.querySelector('.lesson-card__badge--free'));
  const normalize = s => s.normalize('NFD').replace(/\p{M}/gu, '').toLowerCase();
  const index = cards.map(card => normalize(card.textContent));
  const searchKey = 'search.' + document.documentElement.lang;
  function filterLessons() {
    const terms = normalize(search.value.trim()).split(/\s+/);
    let count = 0;
    cards.forEach((card, i) => {
      const match = (!filter.value || card.dataset.module === filter.value) &&
        terms.every(term => index[i].includes(term));
      card.classList.toggle('lesson-card--hidden', !match);
      if (match) count++;
    });
    status.textContent = count
      ? tr(`Showing ${count} of ${cards.length}`, `${count} sur ${cards.length} leçons`)
      : tr('No lessons match your filters.', 'Aucune leçon ne correspond à ces filtres.');
    clear.hidden = !filter.value && !search.value;
    save('module', filter.value, true);
    save(searchKey, search.value, true);
  }
  function showProgress() {
    const last = read('last');
    const card = free.find(a => a.dataset.lesson === last?.lesson);
    const panel = document.querySelector('.progress-panel');
    if (!card) return;
    let completed = 0;
    for (const item of free) {
      const checks = read('skills.' + item.dataset.lesson);
      const done = Array.isArray(checks) && checks.length === 3 && checks.every(Boolean);
      item.classList.toggle('completed', done);
      if (done) completed++;
      item.querySelector('.card-action').firstChild.textContent = done
        ? tr('✓ Completed', '✓ Terminée') : tr('Open lesson','Commencer la leçon');
      item.setAttribute('aria-label', [item.querySelector('.card-action').textContent,
        item.dataset.lesson, item.querySelector('h3').textContent].join(' · '));
    }
    const resume = panel.querySelector('a');
    panel.hidden = false;
    panel.querySelector('span').textContent = tr('Free lessons completed','Leçons offertes terminées') +
      ` · ${completed} / ${free.length}`;
    resume.textContent = tr('Continue', 'Reprendre') + ' · ' + last.lesson + ' →';
    resume.href = card.pathname + (/^#(?:tab-(theory|exercise|quiz|errors|resume)|topic-\d+)$/.test(last.hash) ? last.hash : '');
  }
  clear.addEventListener('click', () => {
    filter.value = search.value = '';
    filterLessons();
    search.focus();
  });
  search.addEventListener('input', filterLessons);
  filter.addEventListener('change', filterLessons);
  window.addEventListener('pageshow', () => {
    if (location.hash === '#program') {
      filter.value = read('module', true) || '';
      search.value = read(searchKey, true) || '';
    }
    filterLessons();
    showProgress();
  });
}

const tabs = [...document.querySelectorAll('.lesson-tabs__btn')];
if (tabs.length) {
  const lesson = document.querySelector('main').dataset.lesson;
  const language = document.querySelector('.language');
  const checks = [...document.querySelectorAll('.checklist input')];
  const skillsKey = 'skills.' + lesson;
  const previous = read(skillsKey);
  function showSkills() {
    const count = checks.filter(c => c.checked).length;
    document.querySelector('.checklist [role=status]').textContent = count === checks.length
      ? tr('✓ Lesson complete', '✓ Leçon terminée')
      : tr(`${count} of 3 skills checked`, `${count} / 3 compétences cochées`);
  }
  checks.forEach((check, i) => {
    check.checked = previous?.[i] === true;
    check.addEventListener('change', () => {
      save(skillsKey, checks.map(c => c.checked));
      showSkills();
    });
  });
  showSkills();
  function showTab() {
    const current = tabs.find(tab => tab.hash === location.hash) || tabs[0];
    const topic = document.getElementById(location.hash.slice(1));
    const target = topic?.matches('h3.topic') ? topic : document.querySelector(current.hash);
    for (const tab of tabs) {
      const active = tab === current;
      tab.classList.toggle('is-active', active);
      tab.setAttribute('aria-current', String(active));
      document.querySelector(tab.hash).classList.toggle('is-active', active);
    }
    const hash = '#' + target.id;
    language.hash = location.hash === hash ? hash : '';
    if (!save('last', {lesson, hash})) {
      document.querySelector('.checklist small').textContent = tr(
        'Browser storage is unavailable. Progress lasts until you leave this page.',
        'Stockage indisponible. Ta progression sera perdue en quittant cette page.');
    }
    if (location.hash === hash) {
      target.scrollIntoView({block:'start', behavior:'instant'});
    }
  }
  window.addEventListener('hashchange', showTab);
  showTab();
}

const quiz = document.querySelector('.lesson-quiz');
if (quiz) {
  const questions = [...quiz.querySelectorAll('.quiz-question')];
  const result = quiz.querySelector('[role=status]');
  const retry = quiz.querySelector('.quiz-result button');
  function score() {
    const right = questions.filter(q => q.classList.contains('is-correct')).length;
    const answered = right + questions.filter(q => q.classList.contains('is-wrong')).length;
    retry.hidden = answered < questions.length;
    result.textContent = retry.hidden
      ? tr(`Answered ${answered} of ${questions.length}`, `${answered} / ${questions.length} réponses`)
      : `${tr('Score', 'Résultat')} · ${right} / ${questions.length}`;
  }
  score();
  for (const question of questions) {
    const options = question.querySelectorAll('.quiz-option');
    const answer = question.querySelector('[data-correct=true]');
    const feedback = question.querySelector('.quiz-explanation');
    for (const option of options) {
      option.addEventListener('click', () => {
        for (const choice of options) choice.disabled = true;
        const correct = option === answer;
        answer.classList.add('is-correct');
        if (!correct) option.classList.add('is-wrong');
        question.classList.add(correct ? 'is-correct' : 'is-wrong');
        const letter = answer.querySelector('.quiz-option-letter').textContent;
        feedback.querySelector('strong').textContent = correct
          ? tr('Correct!', 'Bonne réponse !')
          : tr(`Incorrect. The answer is ${letter}.`, `Réponse incorrecte. La bonne réponse est ${letter}.`);
        feedback.hidden = false;
        feedback.classList.add('is-revealed');
        score();
        feedback.focus({preventScroll:true});
        feedback.scrollIntoView({block:'nearest'});
      });
    }
  }
  retry.addEventListener('click', () => {
    for (const question of questions) {
      question.classList.remove('is-correct','is-wrong');
      const feedback = question.querySelector('.quiz-explanation');
      feedback.hidden = true;
      feedback.classList.remove('is-revealed');
      const options = [...question.querySelectorAll('.quiz-option')];
      // Move entire buttons so the answer, text and event handler stay together.
      for (let i = options.length - 1; i > 0; i--) {
        const j = Math.floor(Math.random() * (i + 1));
        [options[i], options[j]] = [options[j], options[i]];
      }
      options.forEach((option, i) => {
        option.disabled = false;
        option.classList.remove('is-correct','is-wrong');
        option.querySelector('.quiz-option-letter').textContent = 'ABCD'[i];
        option.parentElement.append(option);
      });
    }
    score();
    quiz.querySelector('button').focus({preventScroll:true});
    document.querySelector('#tab-quiz').scrollIntoView();
  });
}

// Highlight only source text. Preserve every character for copying and execution.
function highlight(code, source) {
  const tokens = /(\/\/[^\n]*)|("(?:[^"\\]|\\.)*")|\b(val|var|fun|return|data|class|if|else|when|for|in|downTo|package|true|false|null)\b|\b(Boolean|String|Long|Int|\d+L?)\b/g;
  let offset = 0;
  const fragment = document.createDocumentFragment();
  for (const token of source.matchAll(tokens)) {
    fragment.append(source.slice(offset, token.index));
    const span = document.createElement('span');
    span.className = token[1] ? 'comment' : token[2] ? 'string' : token[3] ? 'keyword' : 'literal';
    span.textContent = token[0];
    fragment.append(span);
    offset = token.index + token[0].length;
  }
  fragment.append(source.slice(offset));
  code.replaceChildren(fragment);
}
for (const code of document.querySelectorAll('.study pre code')) {
  const source = code.textContent;
  const kotlin = /^(?:\/\/ \w+\.kt|fun |val |var |data class |println\()/m.test(source);
  if (kotlin) highlight(code, source);
  const pre = code.parentElement;
  const bar = document.createElement('div');
  bar.className = 'code-tools';
  const file = source.match(/^\/\/ (\w+\.kt)/)?.[1];
  bar.append(file || (kotlin ? 'Kotlin' : tr('Text', 'Texte')));
  const copy = document.createElement('button');
  copy.type = 'button';
  copy.textContent = tr('Copy','Copier');
  copy.setAttribute('aria-live', 'polite');
  let reset;
  copy.addEventListener('click', async () => {
    clearTimeout(reset);
    try {
      await navigator.clipboard.writeText(source);
      copy.textContent = tr('✓ Copied','✓ Copié');
    } catch {
      const range = document.createRange();
      range.selectNodeContents(code);
      const selection = window.getSelection();
      selection.removeAllRanges();
      selection.addRange(range);
      copy.textContent = tr('Selected · copy manually','Sélectionné · copie manuelle');
    }
    reset = setTimeout(() => {copy.textContent = tr('Copy','Copier');}, 2500);
  });
  bar.append(copy);
  pre.before(bar);
}
