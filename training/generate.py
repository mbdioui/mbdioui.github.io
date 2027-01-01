"""Run from the repository root with Python 3 and Poppler after changing Supports.
Generated HTML is committed so hosting never needs the private source folder.
"""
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


def prose(rows):
    # In two guided examples the PDF switches back to body type mid-function.
    depth = 0
    for i, (size, value, gap) in enumerate(rows):
        if size == 9 or depth:
            if size != 9:
                indent = depth - int(value.startswith('}'))
                rows[i] = (9, '    ' * indent + value.strip(), gap)
            depth += value.count('{') - value.count('}')
    html = ''
    for mono, run in groupby(rows, lambda r: r[0] == 9):
        if mono:
            html += code(run)
            continue
        paragraphs = []
        for _, value, gap in run:
            if not paragraphs or gap >= 19 or re.match(r'^(•|\d+\.|[A-Z]+$)', value):
                paragraphs.append(value)
            else:
                paragraphs[-1] += ('' if paragraphs[-1].endswith('\n') else ' ') + value
        html += '\n'.join(f'<p class=lesson-text>{p.strip()}</p>' for p in paragraphs)
    return html


def quiz(rows, answers):
    keys = re.split(r'(?m)^[123] ([ABCD]) ', '\n'.join(r[1] for r in answers))[1:]
    questions = [list(run) for _, run in groupby(rows, lambda r: r[0])]
    assert len(keys) == len(questions) == 6
    html = '<div class=lesson-quiz>'
    for i in range(0, 6, 2):
        question = joined(questions[i]).split('. ', 1)[1]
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


def full_lesson(num, theory, analogy, summary, onward):
    intro, instructions, start, hints, questions = split(read_pdf('Atelier', num, lang), {15, 22})
    _, _, solution, answers, mistakes, _ = split(read_pdf('Formateur', num, lang), {15, 22})
    title = joined([r for r in intro if r[0] == 21])
    context = prose([r for r in intro if r[0] != 21])
    theory_html = prose(theory) + f'''<div class=lesson-analogie>
<span class=lesson-analogie__label>{tr("An analogy","Une image pour comprendre")}</span>{prose(analogy)}</div>'''
    exercise = f'''<h3 class=detail-block__title>{title}</h3>{context}
<h3 class=detail-block__title>{tr("Your turn","À toi de jouer")}</h3>{prose(instructions)}
<span class=lesson-code-label>{tr("Starting point","Point de départ")}</span>{code(start)}
<h3 class=lesson-hints__title>{tr("Hints","Indices")}</h3>{prose(hints)}
<details><summary>{tr("Solution","Corrigé")}</summary>{code(solution)}</details>'''
    errors = ''
    blocks = [joined(run) for _, run in groupby(mistakes, lambda r: r[0])]
    assert len(blocks) == 6
    for i in range(0, 6, 2):
        errors += f'''<div class=lesson-error><div class=lesson-error__icon><i class="fa fa-exclamation-triangle"></i></div>
<div class=lesson-error__body><h4 class=lesson-error__title>{blocks[i]}</h4>
<p class=lesson-error__why>{blocks[i+1]}</p></div></div>'''
    points = joined(summary)
    return [theory_html, exercise, quiz(questions, answers), errors,
            f'<div class=lesson-resume>{points}</div>{onward}']


def tr(en, fr):
    return en if lang == 'EN' else fr


def url(num):
    return f"/lecon-{num.replace('.', '-')}{suffix}.html"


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
    label = tr('Open lesson','Ouvrir la leçon') if free else tr('Preview','Aperçu')
    card = f'''<a href="{url(num)}" class=lesson-card data-module="{group}">
  <div class=lesson-card__top><span class=lesson-card__num>{lesson} {num}</span>
    <span class=lesson-card__duration><i class="fa fa-clock-o"></i>{duration}</span></div>
  <span class="lesson-card__badge lesson-card__badge--{'free' if free else 'locked'}"><i class="fa fa-{lock}"></i>{access}</span>
  <h3 class=lesson-card__title>{heading}</h3>
  <p class=lesson-card__objectif>{goal}</p>
  <div class=lesson-card__footer><span>{label} →</span><span class=lesson-card__module-tag>{module}</span></div>
</a>'''
    if free:
        action = '<a href="#tab-quiz" class="btn btn--primary">Quiz</a>'
        labels = tr(['Theory','Exercise','Quiz','Common errors','Summary'],
                    ['Théorie','Exercice','Quiz','Erreurs courantes','Résumé'])
        links = [f'<a class="lesson-tabs__btn" href="#tab-{key}"><i class="fa fa-{icon}" aria-hidden=true></i> {name}</a>'
                 for key, icon, name in zip(tabs, icons, labels)]
        nav = '<nav class=lesson-tabs>' + '\n'.join(links) + '</nav>'
        nxt = numbers[index+1]
        onward = f'<a class=lesson-next href="{url(nxt)}">{tr("Next lesson","Leçon suivante")} · {nxt} →</a>'
        content = full_lesson(num, theory, analogy, summary, onward)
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
    <h2 class=section-title>{tr("Program","Programme")}</h2>
    <div class=formation-filter>
      <label class=formation-filter__label for=module>{tr("Filter by module","Filtrer par module")}</label>
      <select id=module class=formation-filter__btn><option value="">{tr("All modules","Tous les modules")}</option>{options}</select>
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
