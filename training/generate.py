"""Run from the repository root with Python 3 and Poppler after changing Supports.
Generated HTML is committed so hosting never needs the private source folder.
"""
import csv
import re
import subprocess
import xml.etree.ElementTree as ET
from html import escape
from itertools import groupby
from pathlib import Path
from string import Template

source = Path('Supports')
catalog = (source / 'Sommaire.html').read_text()
numbers = re.findall(r'<strong>([\d.]+) ·', catalog)
minutes = list(map(int, re.findall(r'\((\d+) min\)', catalog)))
assert len(numbers) == len(set(numbers)) == len(minutes) == 62
public = numbers[:10]
assert public[-1] == '1.1.4'
groups = dict(re.findall(r'<h2>([\d.]+) · ([^<]+)', catalog))
english = [
    'First algorithms', 'Logic and functions', 'First steps in Android', 'Kotlin data',
    'Advanced Kotlin', 'Git for teams', 'Compose UI', 'Interactive app',
    'Lifecycle and MVVM', 'Asynchronous programming', 'Advanced Compose',
    'Local storage', 'Quality', 'Networking', 'Authentication', 'Architecture',
    'Android services', 'Delivery'
]
tabs = ['theory', 'exercise', 'quiz', 'errors', 'resume']
icons = ['book', 'code', 'question-circle', 'exclamation-triangle', 'list-alt']


def read_pdf(kind, num, lang):
    path = source / kind / lang / f"{kind}_{num.replace('.', '_')}_{lang}.pdf"
    xml = subprocess.check_output(['pdftohtml', '-q', '-xml', '-i', '-zoom', '1', '-stdout', path])
    doc = ET.fromstring(xml)
    # The supplied ReportLab templates use distinct font sizes for each section.
    rows = []
    for page in doc:
        last = 0
        for line in page.findall('text'):
            top, size = int(line.get('top')), int(line.get('height'))
            if top < 45 or top > 798 or size == 48:
                continue
            if kind == "Cours" and size == 11 and line.find("b") is not None:
                return rows
            value = escape(''.join(line.itertext()), quote=False)
            # A short printed line followed by another line can be deliberate
            # (console output, pseudocode or a list). Keep those newlines.
            if kind != 'Formateur' and size == 10 and int(line.get('width')) < 405:
                value += '\n'
            if value.strip():
                rows.append((size, value, top - last if last else 0))
                last = top
    return rows


def split(rows, sizes):
    parts = [[]]
    for row in rows:
        if row[0] in sizes:
            parts.append([])
        else:
            parts[-1].append(row)
    return parts


def joined(rows):
    return ' '.join(v.strip() for _, v, _ in rows)


def code(rows):
    lines = []
    for _, value, gap in rows:
        if lines and gap > 20:
            lines.append('')
        lines.append(value.rstrip())
    return '<pre class=lesson-code><code>' + '\n'.join(lines) + '</code></pre>'


def workshop_code(rows):
    """Keep each Kotlin source file independently selectable."""
    files = []
    for size, line, gap in rows:
        if re.fullmatch(r'// \w+\.kt', line.strip()):
            files.append((line.strip()[3:], []))
        if not files:
            return code(rows)
        body = files[-1][1]
        # PDF wrapping split the last word of two French line comments.
        if body and body[-1][1].lstrip().startswith('//') and line.strip() in {'résultat.', 'texte.'}:
            font, previous, spacing = body[-1]
            body[-1] = (font, previous.rstrip() + ' ' + line.strip(), spacing)
        else:
            body.append((size, line, gap))
    if len(files) == 1:
        return code(files[0][1])
    return ''.join(f'<h4>{name}</h4>{code(body)}' for name, body in files)


# The course uses both numbered sections and unnumbered titles on their own lines.
# Match whole lines so an instruction referring to a heading stays intact.
TOPICS = {
    'Understanding a TaskFlow record', 'Comprendre une fiche TaskFlow',
    'Reading pseudocode', 'Lire le pseudocode',
    'Guided example — Rename a task', 'Exemple guidé — Renommer une tâche',
    'Understanding the supplied Kotlin code', 'Comprendre le code Kotlin fourni',
    'Moving from a range to a list', 'Passer d’un intervalle à une liste',
    'Building text', 'Construire du texte', 'Prepare your algorithm', 'Préparer ton algorithme',
    'Worked example', 'Exemple guidé', 'Worked example — Main.kt', 'Exemple guidé — Main.kt',
    'Preparing the workstation before the lesson', 'Préparation du poste avant la séance',
    'From the console to Android', 'De la console à Android',
    'The development tools', 'Les outils de développement',
    'Three files to locate', 'Trois fichiers à repérer',
    'Guided reading before launch', 'Lecture guidée avant le lancement',
    'From Android back to the Kotlin console', 'De l’application Android à la console Kotlin',
}
SUBHEADS = {
    'Pseudocode', 'Guided solution', 'Résolution guidée', 'Guided explanation', 'Explication guidée',
    'Expected output', 'Résultat attendu', 'Understanding the solution', 'Comprendre la solution',
    'Solution walkthrough', 'Explication du corrigé', 'Observable acceptance criteria',
    'Critères de réussite observables', 'Acceptance criteria', 'Critères de réussite',
    'Deliverable and acceptance criteria', 'Livrable et critères de réussite',
}
OUTPUT = re.compile(r'\d+|---|true|false|DONE|PENDING|INVALID|HIGH|Prepare report|Prepare meeting|'
                    r'Check totals|Buy paper|Book room|Write report|Review report|Task [12]|'
                    r'#\d - .*|\[[x ]\] .*|2/3|Task\(id=.*\)')
STEP = re.compile(r'^(\d+)\. (.+?) \((\d+) min\)(?: — (.*))?$')
INLINE = re.compile(r'(?<![\w.])(?:\w+\.kt|\w+\.txt|val|var|fun|println|copy\(\)|Boolean|Int|Long|'
                    r'String\??|isCompleted|daysRemaining|isUrgent|taskCount|taskStatus|'
                    r'true|false|null|data class|rememberSaveable|compileSdk|minSdk)(?!\w)')


def inline(text):
    return INLINE.sub(r'<code>\g<0></code>', text)


def prose_blocks(rows):
    """Classify PDF lines before joining wrapped text. Keep code and console breaks."""
    blocks = []
    depth = 0
    pseudo_end = None
    explanation = False
    for size, raw, gap in rows:
        t = raw.strip()
        # Two explanatory paragraphs use the code font in the source.
        if gap >= 19 or size != 9:
            explanation = t.startswith(('val indicates ', 'val indique ', 'fun introduces ', 'fun introduit '))
        if t.startswith(('fun makeLabel(', 'val sample = ', 'val label = ', 'println(label)')):
            size = 9
        if (size == 9 and not explanation) or depth:
            if size != 9:
                raw = '    ' * (depth - int(t.startswith('}'))) + t
            depth += t.count('{') - t.count('}')
            blocks.append(('code', (size, raw, gap)))
            continue
        if t.startswith(('FUNCTION ', 'FONCTION ')):
            pseudo_end = ('END FUNCTION', 'FIN FONCTION')
        elif not pseudo_end and t.startswith(('IF the task', 'SI la tâche')):
            pseudo_end = ('END IF', 'FIN SI')
        elif t.startswith(('FOR each number', 'POUR chaque numéro')):
            pseudo_end = ('END FOR', 'FIN POUR')
        if pseudo_end or t in {'INPUT', 'OUTPUT', 'PROCESS', 'RenameTask.txt', 'READ Task',
                                'READ newTitle', 'DISPLAY remaining', 'AFFICHER remaining'} or t.startswith(
                ('OUTPUT BEFORE', 'OUTPUT AFTER', 'SET ', 'DISPLAY Task.', 'DISPLAY title',
                 'DISPLAY isCompleted', 'remaining ←', '!isCompleted &amp;')):
            if pseudo_end and t in pseudo_end:
                pseudo_end = None
            blocks.append(('pseudo', (size, t, gap)))
            continue
        if OUTPUT.fullmatch(t):
            blocks.append(('output', (size, t, gap)))
            continue
        if t.startswith('Module 0.2 —'):
            continue
        if t in TOPICS or (re.match(r'^\d+\. ', t) and len(t) < 70 and not t.endswith('.')):
            blocks.append(('topic', re.sub(r'^\d+\. ', '', t)))
            continue
        label, sep, body = t.partition(' — ')
        if label in {'Prerequisites', 'Prérequis'}:
            blocks.append(('prereq', label))
        elif label in SUBHEADS or label.startswith(('Optional challenge', 'Défi facultatif')):
            blocks.append(('sub', label))
        elif sep and label in {'Worked example', 'Exemple guidé', 'Guided pseudocode example',
                              'Exemple guidé en pseudocode'}:
            blocks.append(('sub', label))
        elif t.startswith(('In Kotlin, fun introduces a function declaration', 'En Kotlin, fun introduit la déclaration')):
            blocks.append(('topic', tr('Declare a Kotlin function', 'Déclarer une fonction Kotlin')))
            body = t
        elif t.startswith(('Think about a meeting', 'Pense à une réunion')):
            blocks.append(('topic', tr('Inputs, processing and output', 'Entrées, traitement et sortie')))
            body = t
        elif t.startswith(('In the previous lesson, you used a loop', 'Dans la leçon précédente, tu as utilisé une boucle')):
            blocks.append(('topic', tr('Parameters and return values', 'Paramètres et valeurs de retour')))
            body = t
        else:
            body = t
        if not body:
            continue
        if body.startswith('• '):
            blocks.append(('ul', body[2:]))
        elif re.match(r'^([a-f]|[1-3])\. ', body):
            blocks.append(('letters' if body[0].isalpha() else 'ol', body[3:]))
        elif blocks and blocks[-1][0] in ('p', 'ul', 'ol', 'letters') and gap < 19:
            kind, previous = blocks[-1]
            if gap or not previous.endswith(('.', '!', '?')):
                blocks[-1] = (kind, previous + ' ' + body)
            else:
                blocks.append(('p', body))
        else:
            blocks.append(('p', body))
    assert not pseudo_end
    return blocks


def prose(rows, *, step=False):
    html = []
    number = 0
    for kind, group in groupby(prose_blocks(rows), lambda block: block[0]):
        values = [value for _, value in group]
        if kind in ('code', 'pseudo', 'output'):
            if kind == 'output' and (not html or not html[-1].endswith(('Expected output</h4>', 'Résultat attendu</h4>'))):
                html.append(f'<h4>{tr("Expected output","Résultat attendu")}</h4>')
            html.append(code(values))
        elif kind in ('ul', 'ol', 'letters'):
            tag = 'ul' if kind == 'ul' else 'ol'
            attr = ' type=a' if kind == 'letters' else ''
            items = ''.join(f'<li>{inline(v)}</li>' for v in values)
            html.append(f'<{tag}{attr}>{items}</{tag}>')
        elif kind == 'topic':
            for value in values:
                number += 1
                html.append(f'<h3 class=topic><span>{number:02}</span>{value}</h3>')
        elif kind == 'prereq':
            html.extend(f'<h3 class=prereq>{v}</h3>' for v in values)
        elif kind == 'sub':
            html.extend(f'<h4>{v}</h4>' for v in values)
        else:
            for v in values:
                # Break long PDF paragraphs at sentence boundaries, never inside code.
                chunks = []
                for sentence in re.split(r'(?<=[.!?]) (?=[A-ZÀÉÈ])', v):
                    if not chunks or len(chunks[-1]) >= 215:
                        chunks.append(sentence)
                    else:
                        chunks[-1] += ' ' + sentence
                html.extend(f'<p class=lesson-text>{inline(chunk)}</p>' for chunk in chunks)
    result = '\n'.join(html)
    if step:
        result = result.replace('<h4>', '<h5>').replace('</h4>', '</h5>')
    return result


# Display a specific action for each step while retaining the PDF timing and body.
step_titles = {num: [] for num in public}
with Path('training/steps.psv').open(encoding='utf-8') as file:
    for lesson_id, en, fr in csv.reader(file, delimiter='|'):
        step_titles[lesson_id].append((en, fr))


def workshop_steps(rows, num):
    tasks = []
    for size, line, gap in rows:
        match = STEP.match(line.strip())
        if match:
            index, _, duration, rest = match.groups()
            assert int(index) == len(tasks) + 1
            tasks.append((int(duration), []))
            if rest:
                tasks[-1][1].append((size, rest, 0))
        else:
            tasks[-1][1].append((size, line, gap))
    total = sum(time for time, _ in tasks)
    assert total == minutes[numbers.index(num)], num
    assert len(tasks) == len(step_titles[num]), num
    html = [f'<div class=practice-plan><h3>{tr("Lesson plan","Déroulé de la leçon")}</h3>'
            f'<span>{len(tasks)} {tr("steps","étapes")} · {total} min</span></div>']
    for i, (duration, body) in enumerate(tasks, 1):
        assert body
        title = escape(tr(*step_titles[num][i-1]))
        html.append(f'''<section class=practice-step>
<h4><span class=step-index>{i}</span><span>{title}</span><span class=step-time>{duration} min</span></h4>
{prose(body, step=True)}
</section>''')
    return '\n'.join(html)


def hint_list(rows):
    hints = re.split(r'(?m)^[123]\. ', '\n'.join(line.strip() for _, line, _ in rows))[1:]
    assert len(hints) == 3
    return ''.join(f'<details><summary>{tr("Hint","Indice")} {i}</summary>'
                   f'<p class=lesson-text>{inline(" ".join(hint.split()))}</p></details>'
                   for i, hint in enumerate(hints, 1))


def quiz(rows, answers):
    keys = re.split(r'(?m)^[123] ([ABCD]) ', '\n'.join(r[1] for r in answers))[1:]
    questions = [list(run) for _, run in groupby(rows, lambda r: r[0])]
    assert len(keys) == len(questions) == 6
    html = '<div class=lesson-quiz>'
    for i in range(0, 6, 2):
        question = joined(questions[i]).split('. ', 1)[1]
        # Keep distinct statements and when branches on separate lines.
        prompt, sep, snippet = question.partition('? ')
        if sep and snippet.startswith(('var isCompleted:', 'val isCompleted =', 'when {')):
            snippet = re.sub(r' (?=println\(|isCompleted = true|val status =)', '\n', snippet)
            if snippet.startswith('when {'):
                snippet = re.sub(r' (?=title\.isBlank|isCompleted -|else -)', '\n    ', snippet)
                snippet = snippet.replace(' }', '\n}')
            question = prompt + '?<code class=quiz-snippet>' + snippet + '</code>'
        options = re.split(r'(?m)^[ABCD] ', '\n'.join(r[1] for r in questions[i+1]))[1:]
        assert len(options) == 4
        html += f'''<div class=quiz-question>
<h4 class=quiz-question__title><span class=quiz-question__num>{i//2+1}</span><span>{question}</span></h4>
<div class=quiz-question__options>'''
        for letter, option in zip('ABCD', options):
            correct = str(letter == keys[i]).lower()
            html += f'''<button class=quiz-option data-correct={correct} type=button>
<span class=quiz-option-letter>{letter}</span><span>{option.strip()}</span></button>'''
        html += f'''</div><div class=quiz-explanation aria-live=polite>
<p class=quiz-explanation__text>{keys[i+1].strip()}</p></div></div>'''
    return html + '</div>'


def full_lesson(num, theory, analogy, summary, onward, workshop_rows):
    intro, instructions, start, hints, questions = split(workshop_rows, {15, 22})
    _, _, solution, answers, mistakes, _ = split(read_pdf('Formateur', num, lang), {15, 22})
    title = joined([r for r in intro if r[0] == 21])
    context = prose([r for r in intro if r[0] != 21])
    # In 1.1.2 the guided example follows the analogy in the same PDF section.
    boundary = next((i for i, (_, text, _) in enumerate(analogy)
                     if text.startswith(('Worked example —', 'Exemple guidé —'))), len(analogy))
    example = prose(analogy[boundary:]).replace('<h4>', '<h3>').replace('</h4>', '</h3>')
    lead = escape(cards_by_id[num][lang.lower()])
    theory_html = f'''<div class=study>
<h2>{lead}</h2>
{prose(theory)}
<aside class=lesson-analogie><h3>{tr("An analogy","Une image pour comprendre")}</h3>{prose(analogy[:boundary])}</aside>{example}
<a class=lesson-next href="#tab-exercise">{tr("Start the exercise","Passer à l’exercice")} →</a>
</div>'''
    exercise = f'''<div class=study>
<h2>{title}</h2>{context}
<details class=starter open><summary>{tr("Starting point","Point de départ")}</summary>{workshop_code(start)}</details>
{workshop_steps(instructions, num)}
<h3>{tr("Hints","Indices")}</h3>{hint_list(hints)}
<details class=solution><summary>{tr("Solution","Corrigé")}</summary>{workshop_code(solution)}</details>
<a class=lesson-next href="#tab-quiz">{tr("Take the quiz","Passer au quiz")} →</a>
</div>'''
    errors = ''
    blocks = [joined(run) for _, run in groupby(mistakes, lambda r: r[0])]
    assert len(blocks) == 6
    for i in range(0, 6, 2):
        errors += f'''<div class=lesson-error><div class=lesson-error__icon><i class="fa fa-exclamation-triangle"></i></div>
<div class=lesson-error__body><h4 class=lesson-error__title>{blocks[i]}</h4>
<p class=lesson-error__why>{blocks[i+1]}</p></div></div>'''
    points = joined(summary)
    if num == '0.1.3':
        # The PDF generator treats | as a line break, including Kotlin's OR operator.
        assert '||' in joined(theory)
        pair = tr('&amp;&amp; and ', '&amp;&amp; et ')
        points = points.replace(pair, pair + '|| ') if '||' not in points else points
    return [theory_html, exercise, quiz(questions, answers), errors,
            f'<div class=lesson-resume>{points}</div>{onward}']


def tr(en, fr):
    return en if lang == 'EN' else fr


def url(num):
    return f"/lecon-{num.replace('.', '-')}{suffix}.html"


# The short bilingual summaries are edited separately from the full PDF objectives.
with Path('training/cards.psv').open(encoding='utf-8') as file:
    rows = list(csv.DictReader(file, delimiter='|'))
cards_by_id = {row['id']: row for row in rows}
assert len(rows) == len(cards_by_id) and set(cards_by_id) == set(numbers)
module_names = dict(zip(groups, english, strict=True))
symbols = {
    '0.1': 'M3 3h7v5H3z M14 16h7v5h-7z M6 8v5h12v3 M15 10l3 3-3 3',
    '0.2': 'M3 10a9 9 0 0 1 16-4l2 3m0-6v6h-6 M21 14a9 9 0 0 1-16 4l-2-3m0 6v-6h6',
    '1.1': 'M6 2h12v20H6z M10 18h4 M9 6h6',
    '1.2': 'M3 5h18v14H3z M3 10h18 M3 15h18 M9 5v14',
    '1.5': 'M8 5l-6 7 6 7 M16 5l6 7-6 7 M14 3l-4 18',
    '1.6': 'M6 3v12 M6 15a3 3 0 1 0 .1 0 M18 4a3 3 0 1 0 .1 0 M18 10q0 7-9 7',
    '1.3': 'M3 3h18v6H3z M3 13h7v8H3z M14 13h7v8h-7z',
    '1.4': 'M6 5l5 16 3-7 7-3z M6 1v1 M1 5h2 M11 3l2-2 M3 10l-2 2',
    '2.1': 'M2 7l10-5 10 5-10 5z M2 12l10 5 10-5 M2 17l10 5 10-5',
    '2.2': 'M2 12h5l3-9 4 18 3-9h5',
    '2.3': 'M4 6a8 3 0 1 0 16 0 8 3 0 1 0-16 0v12a8 3 0 0 0 16 0V6 M4 12a8 3 0 0 0 16 0',
    '2.4': 'M21 12a9 9 0 1 1-6-8 M8 11l4 4 10-11',
    '2.5': 'M12 2l3 7 7 3-7 3-3 7-3-7-7-3 7-3z M19 2v4 M17 4h4',
    '3.1': 'M3 12a9 9 0 1 0 18 0 9 9 0 1 0-18 0h18 M12 3q-8 9 0 18 8-9 0-18',
    '3.2': 'M9 2h6v6H9z M2 16h6v6H2z M16 16h6v6h-6z M12 8v4 M5 16v-4h14v4',
    '3.3': 'M4 5h16 M4 12h16 M4 19h16 M8 3v4 M16 10v4 M11 17v4',
    '3.4': 'M4 14v7h16v-7 M12 16V3 M6 9l6-6 6 6',
    '3.5': 'M5 10h14v11H5z M8 10V7a4 4 0 0 1 8 0v3 M12 14v3',
}


def symbol(path):
    return f'<svg aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="{path}"/></svg>'


# Emphasize API names in context instead of repeating them in a tag row.
terms = re.compile(
    r'(?<!\w)(?:collectAsStateWithLifecycle\(\)|copy\(\)|@Singleton|String\?|'
    r'println|val|var|downTo|main|when|UiState|StateFlow|Flow|LazyColumn|'
    r'Modifier|LaunchedEffect|DisposableEffect|derivedStateOf|rememberSaveable|'
    r'remember|ViewModel|DataStore|WorkManager|Task\.kt)(?!\w)'
)


def key_point(text):
    return terms.sub(r'<code>\g<0></code>', escape(text))


def lesson_card(num, group, heading, duration, workshop):
    row = cards_by_id[num]
    key = lang.lower()
    points = ''.join(f'<li><span>{key_point(row[key+str(i)])}</span></li>' for i in range(1, 4))
    topic = escape(tr(module_names[group], groups[group]))
    free = num in public
    access = tr('Free', 'Accès libre') if free else tr('Private', 'Privé')
    verb = tr('Open lesson', 'Commencer la leçon') if free else tr('View preview', 'Voir l’aperçu')
    lock = '' if free else symbol(symbols['3.5'])
    clock = symbol('M3 12a9 9 0 1 0 18 0 9 9 0 1 0-18 0 M12 7v5l3 2')
    arrow = symbol('M4 12h16 M14 6l6 6-6 6')
    return f'''<a href="{url(num)}" class=lesson-card data-module="{group}" data-stage="{num[0]}" aria-label="{verb} · {num} · {escape(heading)}">
  <div class=lesson-card__top>
    <span class=subject-icon>{symbol(symbols[group])}</span>
    <div><span class=lesson-card__num>{tr("Lesson","Leçon")} {num}</span><strong class=subject-name>{topic}</strong></div>
    <span class=lesson-card__duration>{clock}{duration}</span>
  </div>
  <h3 class=lesson-card__title>{heading}</h3>
  <p class=lesson-card__objectif>{escape(row[key])}</p>
  <div class=outcomes><strong>{tr("What you’ll learn","Au programme")}</strong><ul>{points}</ul></div>
  <div class=workshop><strong>{tr("Workshop","Atelier pratique")}</strong>{workshop}</div>
  <div class=lesson-card__footer>
    <span class="lesson-card__badge lesson-card__badge--{'free' if free else 'locked'}">{lock}{access}</span>
    <span class=card-action>{verb}{arrow}</span>
  </div>
</a>'''


def render_lesson(index, num, duration):
    title, objective, theory, analogy, summary = split(read_pdf('Cours', num, lang), {15})
    heading = joined(title).removeprefix(num + ' — ')
    goal = joined(objective).replace('"', '&quot;')
    assert heading and goal and not heading.startswith(num)
    group = num.rsplit('.', 1)[0]
    lesson = tr('Lesson', 'Leçon')
    module = f'Module {group}'
    free = num in public
    access = tr('Free', 'Offert') if free else tr('Private', 'Privé')
    lock = 'unlock' if free else 'lock'
    workshop_rows = read_pdf('Atelier', num, lang)
    workshop = joined(r for r in workshop_rows if r[0] == 21)
    assert workshop, num
    card = lesson_card(num, group, heading, duration, workshop)
    if free:
        prereq = tr('Prerequisites', 'Prérequis') + ' — '
        if prereq in goal:
            goal, requirements = goal.split(prereq, 1)
            goal = goal.rstrip()
            theory.insert(0, (10, prereq + requirements, 22))
        action = '<a href="#tab-quiz" class="btn btn--primary">Quiz</a>'
        labels = tr(['Theory','Exercise','Quiz','Common errors','Summary'],
                    ['Théorie','Exercice','Quiz','Erreurs courantes','Résumé'])
        links = [f'<a class="lesson-tabs__btn" href="#tab-{key}"><i class="fa fa-{icon}" aria-hidden=true></i> {name}</a>'
                 for key, icon, name in zip(tabs, icons, labels)]
        nav = '<div class=study-nav><nav class=lesson-tabs>' + '\n'.join(links) + '</nav></div>'
        nxt = numbers[index+1]
        onward = f'<a class=lesson-next href="{url(nxt)}">{tr("Next lesson","Leçon suivante")} · {nxt} →</a>'
        content = full_lesson(num, theory, analogy, summary, onward, workshop_rows)
        panels = '\n'.join(f'<section id=tab-{key} class="lesson-panel{" is-active" if key=="theory" else ""}">{body}</section>'
                           for key, body in zip(tabs, content))
    else:
        nav = ''
        action = f'<a href="/index{suffix}.html#contact" class="btn btn--primary">{tr("Request access","Demander l’accès")}</a>'
        panels = f'''<div class=formation-access><span class=formation-access__icon><i class="fa fa-lock"></i></span>
<div class=formation-access__body><h3 class=formation-access__title>{tr("Private lesson","Leçon privée")}</h3>
<p class=formation-access__text>{tr("Contact me for access to this lesson.","Contacte-moi pour accéder à cette leçon.")}</p>
<div class=formation-access__actions>{action}</div></div></div>'''
    main = template.substitute(locals(), tabs=nav, suffix=suffix,
        back=tr('Back to all lessons','Retour aux leçons'), duration_label=tr('Duration','Durée'),
        access_label=tr('Access','Accès'), number_label=tr('Number','Numéro'))
    Path(url(num)[1:]).write_text(layout.substitute(main=main, title=f'{num} · {heading}', goal=goal))
    return card


def program():
    cards = '\n'.join(render_lesson(i, n, f'{m} min') for i, (n, m) in enumerate(zip(numbers, minutes)))
    options = ''.join(f'<option value="{g}">{g} · {escape(name)}</option>'
                      for g, name in zip(groups, tr(english, groups.values())))
    stats = [(len(numbers), tr('Lessons','Leçons')), (len(groups),'Modules'),
             (f'{sum(minutes)//60} h',tr('Duration','Durée')), (len(public),tr('Free lessons','Leçons offertes'))]
    figures = ''.join(f'<div class=formation-stats__item><span class=formation-stats__number>{n}</span><span class=formation-stats__label>{label}</span></div>' for n,label in stats)
    title = tr('Android Training','Formation Android')
    goal = tr('The first 10 lessons are free. Request access for the remaining 52.',
              'Les 10 premières leçons sont offertes. Demande l’accès aux 52 suivantes.')
    main = f'''<main id=top>
<section class=hero>
  <div class=hero__bg></div><div class=hero__grid></div>
  <div class=hero__content>
    <div class=hero__intro>
      <span class=hero__eyebrow><i class="fa fa-graduation-cap"></i>{title}</span>
      <h1 class=hero__title>TaskFlow<br><span class=gradient-text>Kotlin &amp; Jetpack Compose</span></h1>
      <p class=hero__desc>{goal}</p>
      <div class=hero__actions>
        <a href=#program class="btn btn--primary">{tr("See the program","Voir le programme")}</a>
        <a href="/index{suffix}.html#contact" class="btn btn--outline">{tr("Request access","Demander l’accès")}</a>
      </div>
    </div>
    <div class="hero__visual hero__visual--formation" aria-hidden=true>
      <div class="hero__card hero__card--formation"><img src=/taskflow.svg alt="" class=formation-hero__img></div>
    </div>
  </div>
</section>
<section id=access class=formation-stats><div class=container><div class=formation-stats__grid>{figures}</div></div></section>
<section id=program class="formation-program section-padding">
  <div class=container>
    <div class=catalog-heading>
    <h2 class=section-title>{tr("Program","Programme")}</h2>
    <div class=formation-filter>
      <label class=formation-filter__label for=module>{tr("Filter by module","Filtrer par module")}</label>
      <select id=module class=formation-filter__btn><option value="">{tr("All modules","Tous les modules")}</option>{options}</select>
    </div>
    </div>
    <div class=formation-grid id=formationGrid>{cards}</div>
  </div>
</section>
</main>'''
    Path(f'formation{suffix}.html').write_text(layout.substitute(title='TaskFlow · '+title, goal=goal, main=main))
    # Keep old bookmarks working, including their tab fragments.
    for i, num in enumerate(numbers[:22]):
        old = f'1-{i+1}' if i < 20 else f'2-{i-19}'
        Path(f'lecon-{old}{suffix}.html').write_text(f'''<!doctype html><html lang={lang.lower()}><meta charset=utf-8>
<title>TaskFlow · {num}</title><link rel=canonical href="{url(num)}">
<script>location.replace("{url(num)}" + location.hash)</script>
<a href="{url(num)}">TaskFlow · {num}</a></html>\n''')


template = Template(Path('training/lesson.html').read_text())
for lang, suffix in [('EN','-us'), ('FR','')]:
    layout = Template(Path(f'training/layout{suffix}.html').read_text())
    program()
