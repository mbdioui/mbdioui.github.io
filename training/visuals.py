"""Static, bilingual teaching diagrams. Only the ten public examples belong here."""
from html import escape

# Original line drawings. Their meaning is also given in the adjacent text.
PATHS = {
    'task': 'M14 9H8V42H40V9H34 M17 6H31V13H17Z M15 25L19 29L26 21 M29 25H34 M15 36H33',
    'code': 'M4 8H44V40H4Z M4 15H44 M10 11.5h1m4 0h1 M16 22l-6 5 6 5m16-10 6 5-6 5M27 20l-6 14',
    'terminal': 'M4 8H44V40H4Z M4 16H44 M10 12h1m4 0h1 M12 22l6 5-6 5m10 0h10',
    'device': 'M16 3H32Q37 3 37 8V40Q37 45 32 45H16Q11 45 11 40V8Q11 3 16 3 M20 7H28 M21 41H27 M17 23l5 5 9-10',
    'list': 'M5 8h7v7H5z M19 11h23 M5 21h7v7H5z M19 24h18 M5 34h7v7H5z M19 37h21',
    'layers': 'M3 15L24 5L45 15L24 25Z M4 24L24 34L44 24 M4 33L24 43L44 33',
    'storage': 'M7 12a17 7 0 1 0 34 0a17 7 0 1 0-34 0 M7 12v24a17 7 0 0 0 34 0V12 M7 24a17 7 0 0 0 34 0',
    'cloud': 'M15 37a10 10 0 1 1-2-20a13 13 0 0 1 25 3a9 9 0 0 1-2 17Z M24 19v13m-5-5 5 5 5-5',
    'filter': 'M4 8H44L29 25V37L19 42V25Z M15 14H33',
    'branch': 'M11 37V12 M11 31C11 18 36 29 36 12 M7 8a4 4 0 1 0 8 0a4 4 0 1 0-8 0 M32 8a4 4 0 1 0 8 0a4 4 0 1 0-8 0 M7 41a4 4 0 1 0 8 0a4 4 0 1 0-8 0',
    'time': 'M5 24a19 19 0 1 0 38 0a19 19 0 1 0-38 0 M24 12v12l9 5',
    'tap': 'M14 21a10 10 0 1 1 18 0 M19 31V16a3 3 0 0 1 6 0v9-3a3 3 0 0 1 6 0v4a3 3 0 0 1 6 0v2a3 3 0 0 1 6 0q1 10-5 16H21L9 32q-3-5 2-6Z',
    'edit': 'M7 32L32 7q3-3 6 0l3 3q3 3 0 6L16 41 5 43Z M28 11l9 9 M7 32l9 9 M25 42h18',
    'check': 'M5 24a19 19 0 1 0 38 0a19 19 0 1 0-38 0 M14 24l7 7 14-15',
    'off': 'M5 24a19 19 0 1 0 38 0a19 19 0 1 0-38 0 M17 17l14 14m0-14L17 31',
    'search': 'M5 20a15 15 0 1 0 30 0a15 15 0 1 0-30 0 M31 31l12 12 M14 17h12m-12 6h7',
    'build': 'M5 14L24 4 43 14V35L24 45 5 35Z M5 14l19 10 19-10 M24 24v21 M14 9l19 10v9',
    'lock': 'M9 21H39V42H9Z M15 21V14a9 9 0 0 1 18 0v7 M24 29v5',
    'reload': 'M41 19A18 18 0 0 0 9 13l-3 5 M6 7v11h11 M7 29a18 18 0 0 0 32 6l3-5 M42 41V30H31',
    'calendar': 'M6 10H42V42H6Z M6 19H42 M15 5v10M33 5v10 M15 28h3m8 0h5m-16 7h3',
    'switch': 'M7 9h11v10H7z M30 29h11v10H30z M18 14h18v9m-4-4 4 4 4-4 M30 34H12v-9m-4 4 4-4 4 4',
}


def icon(key):
    return (f'<svg class="dv-icon" viewBox="0 0 48 48" aria-hidden="true">'
            f'<path d="{PATHS[key]}"/></svg>')


class Diagram:
    def __init__(self, language):
        self.fr = language.lower() == 'fr'

    def t(self, value):
        parts = value.split('|')
        assert len(parts) <= 2, value
        text = parts[-1] if self.fr else parts[0]
        if self.fr and text.endswith(' ?'):
            text = text[:-2] + '\u202f?'
        return escape(text)

    def figure(self, title, *scenarios):
        """Keep all examples readable in order even without JavaScript."""
        buttons, scenes = [], []
        for i, (label, drawing, note) in enumerate(scenarios):
            buttons.append(f'<button type="button" aria-pressed="{str(i == 0).lower()}">{self.t(label)}</button>')
            scenes.append(f'<div class="dv-scene"><b class="dv-fallback">{self.t(label)}</b>'
                          f'<div class="dv-plot">{drawing}</div><div class="dv-note">{self.t(note)}</div></div>')
        assert 1 < len(set(self.t(item[0]) for item in scenarios)) == len(scenarios)
        prompt = self.t('Change the example|Changer d’exemple')
        return (f'<figure class="tf-diagram" aria-labelledby="dv-heading">'
                f'<figcaption id="dv-heading">{self.t(title)}</figcaption>'
                f'<div class="dv-switch" role="group" aria-label="{prompt}">{"".join(buttons)}</div>'
                f'<div class="dv-live" aria-live="polite" aria-atomic="true">{"".join(scenes)}</div></figure>')

    def node(self, item):
        key, title, text = item
        return (f'<div class="dv-node">{icon(key)}<div><b>{self.t(title)}</b>'
                f'<span>{self.t(text)}</span></div></div>')

    def flow(self, *items):
        assert len(items) == 3
        return '<div class="dv-flow">' + '<i aria-hidden="true"></i>'.join(map(self.node, items)) + '</div>'

    def fork(self, source, paths, active):
        assert 0 <= active < len(paths)
        branches = ''.join(
            f'<div class="dv-option{" dv-on" if i == active else ""}"><b>{self.t(test)}</b>'
            f'<span>{self.t(result)}</span>{"<strong>✓</strong>" if i == active else ""}</div>'
            for i, (test, result) in enumerate(paths))
        return f'<div class="dv-fork">{self.node(source)}<div class="dv-paths">{branches}</div></div>'

    def loop(self, *items):
        assert len(items) == 4
        return '<div class="dv-loop">' + ''.join(map(self.node, items)) + '</div>'

    def bars(self, data, unit='', maximum=None):
        top = maximum or max(value for _, value in data)
        assert top > 0
        rows = ''
        for label, value in data:
            assert 0 <= value <= top
            rows += (f'<div><b>{self.t(label)}</b><svg viewBox="0 0 200 14" preserveAspectRatio="none" aria-hidden="true">'
                     f'<rect width="200" height="14" rx="3"/><rect width="{200*value/top:.3f}" height="14" rx="3"/>'
                     f'</svg><strong>{value}{self.t(unit)}</strong></div>')
        return f'<div class="dv-bars">{rows}</div>'

    def sequence(self, steps):
        return '<div class="dv-seq">' + ''.join(
            f'<div><b>{self.t(k)}</b><span>{self.t(v)}</span></div>' for k, v in steps) + '</div>'

    def record(self, number, title, done):
        return (f'<div class="dv-record"><div>Task <b>#{number}</b></div>'
                f'<strong>{self.t(title)}</strong><span>{"☑ true" if done else "☐ false"}</span></div>')

    def change(self, before, action, after):
        return f'<div class="dv-change">{before}<div class="dv-action">{icon("edit")}{self.t(action)}<i aria-hidden="true"></i></div>{after}</div>'


def public_diagram(num, language):
    d = Diagram(language)
    fig, flow, fork, seq, record = d.figure, d.flow, d.fork, d.sequence, d.record
    if num == '0.1.1':
        return fig('Which field changes?|Quel champ change ?',
            ('Complete|Terminer', d.change(record(101, 'Prepare meeting', False), 'isCompleted ← true', record(101, 'Prepare meeting', True)),
             'The status changes. The identifier and title stay the same.|Seul le statut change. L’identifiant et le titre restent les mêmes.'),
            ('Rename|Renommer', d.change(record(102, 'Buy supplies', False), 'title ← newTitle', record(102, 'Buy paper', False)),
             'The output reads the new title. The task is still open.|La sortie affiche le nouveau titre. La tâche reste à faire.'))
    if num == '0.1.2':
        return fig('Two snapshots of the console|Deux instantanés de la console',
            ('First read|Première lecture', flow(('task','Book room','val title'),('code','var isCompleted','false'),('terminal','println','false')),
             'The first read sees the initial Boolean value.|La première lecture donne la valeur initiale du booléen.'),
            ('After assignment|Après affectation', flow(('task','Book room','val title'),('edit','isCompleted','false → true'),('terminal','println','true')),
             'The next line shows the new value. The earlier line stays in the console.|La ligne suivante affiche la nouvelle valeur. La ligne précédente reste dans la console.'))
    if num == '0.1.3':
        paths = [('isCompleted','DONE'),('daysRemaining ≤ 0','NOW'),('else','LATER')]
        return fig('Which branch runs first?|Quelle branche s’exécute en premier ?',
            ('Due today|Aujourd’hui', fork(('calendar','0 days|0 jour','isCompleted = false'), paths, 1),
             'The first test fails. Zero days satisfies the second test.|Le premier test échoue. Zéro jour satisfait le deuxième test.'),
            ('Done today|Terminée', fork(('check','0 days|0 jour','isCompleted = true'), paths, 0),
             'The first match ends the chain, even on the deadline.|La première condition vraie met fin au choix, même le jour de l’échéance.'),
            ('Tomorrow|Demain', fork(('calendar','1 day|1 jour','isCompleted = false'), paths, 2),
             'Both tests fail. The final branch handles the remaining case.|Les deux tests échouent. La dernière branche traite le cas restant.'))
    if num == '0.2.1':
        return fig('Which value appears on each pass?|Quelle valeur à chaque passage ?',
            ('1..5',seq([(str(i),f'n = {i}') for i in range(1,6)]),
             'The loop prints both endpoints, from 1 through 5.|La boucle affiche les deux bornes, de 1 à 5.'),
            ('5 downTo 1',seq([(str(i),f'n = {6-i}') for i in range(1,6)]),
             'Five passes again. Only the order changes.|Toujours cinq passages. Seul l’ordre change.'),
            ('1..0',flow(('code','1..0','1 > 0'),('off','0 passes|0 passage','for'),('terminal','Separator|Séparateur','---')),
             'The range is empty. The separator outside the loop still prints.|L’intervalle est vide. Le séparateur placé hors de la boucle s’affiche tout de même.'))
    if num == '0.2.2':
        cases = []
        for a,b in [(1,0),(0,1),(1,1),(0,0)]:
            label = ', '.join('true' if x else 'false' for x in (a,b))
            draw = seq([('count','0'),('Task 1','+1' if a else '+0'),('Task 2','+1' if b else '+0'),('return',str(a+b))])
            cases.append((label,draw,f'Each argument contributes independently. The function returns {a+b}.|Chaque argument compte séparément. La fonction renvoie {a+b}.'))
        return fig('How do two inputs produce one count?|Comment compter à partir de deux valeurs ?',*cases)
    if num == '0.2.3':
        return fig('How does the total grow?|Comment le total évolue-t-il ?',
            ('Running count|Cumul',d.bars([('☑ Read',1),('☐ Write',1),('☑ Review',2)],maximum=3),
             'Each bar shows the count so far. Write leaves it at one. Review brings it to two out of three.|Chaque barre indique le cumul. Write le laisse à un. Review le porte à deux sur trois.'),
            ('Empty list|Liste vide',flow(('list','tasks','[ ]'),('off','0 passes|0 passage','count = 0'),('terminal','println','0/0')),
             'The two zeros form a text label. The program performs no division.|Les deux zéros forment un libellé. Le programme ne fait aucune division.'))
    if num == '1.1.1':
        return fig('From the editor to the emulator|De l’éditeur à l’émulateur',
            ('Build|Compiler',flow(('code','Android Studio','MainActivity.kt'),('layers','Android SDK','compileSdk'),('build','Gradle','app')),
             'Gradle builds the app with the selected SDK platform.|Gradle compile l’application avec la plateforme du SDK choisie.'),
            ('Run|Exécuter',flow(('code','MainActivity.kt','TaskFlow'),('build','Run','app'),('device','Emulator|Émulateur','Hello TaskFlow!')),
             'Run deploys the app to the virtual device. Check the message on its screen.|Run installe l’application sur l’appareil virtuel. Vérifie le message à l’écran.'))
    if num == '1.1.2':
        def formatted(n,title,desc):
            return flow(('task',f'#{n} · {title}',desc),('code','formatTask','Task → String'),('terminal','println',f'#{n} - {title}'))
        return fig('What makes it into the label?|Que contient le libellé ?',
            ('Read',formatted(1,'Read','Chapter 1'),
             'The description stays in the model. The label uses the ID and title.|La description reste dans le modèle. Le libellé reprend l’identifiant et le titre.'),
            ('Walk',formatted(2,'Walk','null'),
             'The same formatter works when the description is absent.|La même fonction accepte une description absente.'))
    if num == '1.1.3':
        regular = [('title.isBlank()','ADD_TITLE'),('isCompleted','REOPEN'),('else','COMPLETE')]
        task = ('task','"   "','isCompleted = true')
        return fig('Two true conditions, one result|Deux conditions vraies, un résultat',
            ('Title first|Titre en premier',fork(task,regular,0),
             'Spaces count as blank. The first branch asks for a title.|Un titre composé d’espaces est vide. La première branche demande un titre.'),
            ('Status first|Statut en premier',fork(task,[regular[1],regular[0],regular[2]],0),
             'Switching the checks reopens the task before the title is examined.|En inversant les tests, on rouvre la tâche avant de vérifier son titre.'))
    if num == '1.1.4':
        return fig('What does copy() keep?|Que conserve copy() ?',
            ('Change status|Changer le statut',d.change(record(101,'Prepare meeting',False),'copy(isCompleted = true)',record(101,'Prepare meeting',True)),
             'The original stays open. The copy keeps the ID and title.|L’original reste à faire. La copie garde l’identifiant et le titre.'),
            ('Change title|Changer le titre',d.change(record(7,'Write report',False),'copy(title = …)',record(7,'Review report',False)),
             'Both versions have ID 7. Their titles differ, so == returns false.|Les deux versions ont l’identifiant 7. Leurs titres diffèrent, donc == renvoie false.'))
    raise ValueError(num)
