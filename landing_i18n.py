"""Japanese, Spanish and French landing pages, used by build_landing.py.

Each language has its page texts here. Pokémon names, counts and type statistics come from the data
files, so they stay right when the data changes. Pages live at /<lang>/<same slug as the English page>/.
"""
import json, re

LANGS = ('ja', 'es', 'fr')
LANG_NAMES = {'en': 'English', 'ja': '日本語', 'es': 'Español', 'fr': 'Français'}
LEGENDS = {1: (150, 151), 2: (249, 250, 251), 3: (382, 383, 384), 4: (483, 484, 493), 5: (643, 644, 646),
           6: (716, 717, 718), 7: (791, 792, 800), 8: (888, 889, 890), 9: (1007, 1008, 1024)}

REGIONS = {
    'ja': ['カントー', 'ジョウト', 'ホウエン', 'シンオウ', 'イッシュ', 'カロス', 'アローラ', 'ガラル・ヒスイ', 'パルデア'],
    'es': ['Kanto', 'Johto', 'Hoenn', 'Sinnoh', 'Teselia', 'Kalos', 'Alola', 'Galar y Hisui', 'Paldea'],
    'fr': ['Kanto', 'Johto', 'Hoenn', 'Sinnoh', 'Unys', 'Kalos', 'Alola', 'Galar et Hisui', 'Paldea'],
}
GAMES = {
    'ja': ['『赤・緑』', '『金・銀』', '『ルビー・サファイア』', '『ダイヤモンド・パール』', '『ブラック・ホワイト』',
           '『X・Y』', '『サン・ムーン』', '『ソード・シールド』', '『スカーレット・バイオレット』'],
    'es': ['Pokémon Rojo, Azul y Amarillo', 'Pokémon Oro, Plata y Cristal', 'Pokémon Rubí, Zafiro y Esmeralda',
           'Pokémon Diamante, Perla y Platino', 'Pokémon Negro y Blanco', 'Pokémon X e Y', 'Pokémon Sol y Luna',
           'Pokémon Espada y Escudo', 'Pokémon Escarlata y Púrpura'],
    'fr': ['Pokémon Rouge, Bleu et Jaune', 'Pokémon Or, Argent et Cristal', 'Pokémon Rubis, Saphir et Émeraude',
           'Pokémon Diamant, Perle et Platine', 'Pokémon Noir et Blanc', 'Pokémon X et Y', 'Pokémon Soleil et Lune',
           'Pokémon Épée et Bouclier', 'Pokémon Écarlate et Violet'],
}
ORDINALS = {
    'es': ['primera', 'segunda', 'tercera', 'cuarta', 'quinta', 'sexta', 'séptima', 'octava', 'novena'],
    'fr': ['première', 'deuxième', 'troisième', 'quatrième', 'cinquième', 'sixième', 'septième', 'huitième', 'neuvième'],
}

# Texts around the page content
UI = {
    'ja': {
        'quizzes': 'クイズ一覧', 'how': '遊び方', 'faq': 'よくある質問', 'more': 'ほかのポケモンクイズ',
        'note': '無料・登録不要。スマホでもパソコンでも遊べます。',
        'brand': 'このクイズは、ポケモン全1025匹の名前を当てる無料ゲーム <a href="/?lang=ja">NameEmAll</a> の一部です。<a href="/?lang=ja">全国図鑑に挑戦する →</a>',
        'home_card': ('ポケモン全1025匹', '全国図鑑をまるごと'),
        'legal': 'NameEmAllはファンが作った無料のクイズで、任天堂、ゲームフリーク、クリーチャーズ、株式会社ポケモンとは関係ありません。ポケモンの名称と画像の権利は各権利者に帰属します。',
        'data': 'データ', 'play': 'NameEmAllで遊ぶ', 'all': 'すべてのクイズ',
        'and': '・', 'last': '・', 'count': '{n}匹',
    },
    'es': {
        'quizzes': 'Quizzes', 'how': 'Cómo se juega', 'faq': 'Preguntas frecuentes', 'more': 'Más quizzes de Pokémon',
        'note': 'Gratis y sin registro. Funciona en el móvil y en el ordenador.',
        'brand': 'Este quiz forma parte de <a href="/?lang=es">NameEmAll</a>, el juego gratuito en el que nombras los 1025 Pokémon. <a href="/?lang=es">Jugar con la Pokédex completa →</a>',
        'home_card': ('Los 1025 Pokémon', 'La Pokédex Nacional completa'),
        'legal': 'NameEmAll es un quiz gratuito hecho por fans. No está afiliado a Nintendo, Game Freak, Creatures ni The Pokémon Company. Los nombres y las imágenes de Pokémon pertenecen a sus respectivos propietarios.',
        'data': 'Datos', 'play': 'Jugar a NameEmAll', 'all': 'Todos los quizzes',
        'and': ', ', 'last': ' y ', 'count': '{n} Pokémon',
    },
    'fr': {
        'quizzes': 'Quiz', 'how': 'Comment jouer', 'faq': 'Questions fréquentes', 'more': "D'autres quiz Pokémon",
        'note': 'Gratuit et sans inscription. Fonctionne sur téléphone et sur ordinateur.',
        'brand': 'Ce quiz fait partie de <a href="/?lang=fr">NameEmAll</a>, le jeu gratuit où tu nommes les 1025 Pokémon. <a href="/?lang=fr">Jouer avec le Pokédex complet →</a>',
        'home_card': ('Les 1025 Pokémon', 'Le Pokédex National complet'),
        'legal': "NameEmAll est un quiz gratuit créé par un fan. Il n'est pas affilié à Nintendo, Game Freak, Creatures ou The Pokémon Company. Les noms et les images des Pokémon appartiennent à leurs propriétaires respectifs.",
        'data': 'Données', 'play': 'Jouer à NameEmAll', 'all': 'Tous les quiz',
        'and': ', ', 'last': ' et ', 'count': '{n} Pokémon',
    },
}

HOW_TYPE = {
    'ja': ['ポケモンの名前を入力するだけ。正しい名前が完成した瞬間に正解になるので、Enterキーは不要です。',
           'ひらがなでも入力できます。',
           '思い出せないときは「💡 ヒント」でシルエットを表示できます（スコアにヒント使用の印がつきます）。',
           '進み具合はブラウザに保存されるので、あとから続きを遊べます。'],
    'es': ['Escribe nombres de Pokémon: en cuanto el nombre es correcto, se acepta. No hace falta pulsar Intro.',
           'No importan los acentos, las mayúsculas ni los espacios.',
           '¿Te has atascado? Activa 💡 Pista para ver las siluetas (tu puntuación indicará que usaste pistas).',
           'Tu progreso se guarda en el navegador, así que puedes seguir más tarde.'],
    'fr': ["Tape des noms de Pokémon : dès que le nom est correct, il est accepté. Pas besoin d'appuyer sur Entrée.",
           'Les accents, les majuscules et les espaces ne comptent pas.',
           'Tu bloques ? Active 💡 Indice pour voir les silhouettes (ton score indiquera que tu as utilisé des indices).',
           'Ta progression est enregistrée dans le navigateur, tu peux donc reprendre plus tard.'],
}
FREE_FAQ = {
    'ja': ('無料で遊べますか？', 'はい。NameEmAllは無料で、ブラウザですぐに遊べます。登録は必要ありません。'),
    'es': ('¿Es gratis?', 'Sí. NameEmAll es gratis, se juega en el navegador y no necesita cuenta.'),
    'fr': ('Est-ce gratuit ?', "Oui. NameEmAll est gratuit, se joue dans le navigateur et ne demande aucun compte."),
}


def load_names(lang):
    s = open(f'names/{lang}.js', encoding='utf-8').read()
    d = json.JSONDecoder().raw_decode(s[s.index('{'):])[0]
    return {int(k): v[0] for k, v in d['pokemon'].items()}, d['types']


def french_spaces(s):
    """French puts a non-breaking space before ? ! : ; so they never start a line."""
    return re.sub(r' ([?!:;])', '\u00a0\\1', s)


def join(lang, items):
    ui = UI[lang]
    return items[0] if len(items) == 1 else ui['and'].join(items[:-1]) + ui['last'] + items[-1]


def gen_page(lang, g, mons, starters, types, nm):
    """One generation quiz. types: [(type name, count)], the most common first."""
    n, region, games = len(mons), REGIONS[lang][g - 1], GAMES[lang][g - 1]
    first, last = mons[0]['id'], mons[-1]['id']
    st, lg = join(lang, [nm[i] for i in starters]), join(lang, [nm[i] for i in LEGENDS[g]])
    if lang == 'ja':
        gen = f'第{g}世代'
        year = [1996, 1999, 2002, 2006, 2010, 2013, 2016, 2019, 2022][g - 1]
        tl = '、'.join(f'{a}タイプ（{c}匹）' for a, c in types)
        title = f'初代ポケモン151匹、全部言える？名前当てクイズ【{region}】' if g == 1 else f'{gen}ポケモン{n}匹、全部言える？名前当てクイズ【{region}】'
        return {
            'title': title,
            'description': f'{gen}（{region}地方）のポケモン全{n}匹の名前を当てる無料クイズ。{nm[first]}から{nm[last]}まで、いくつ言えるかな？登録不要、スマホ対応。',
            'h1': f'{"初代（第1世代）" if g == 1 else gen}ポケモン名前当てクイズ：全{n}匹',
            'play_label': f'▶ {gen}クイズを始める',
            'intro': [f'{gen}では、{year}年発売の{games}の舞台、{region}地方で{n}匹のポケモンが登場しました。何も見ずに、いくつ名前を言えますか？',
                      f'名前を入力すると、そのポケモンのカードが開きます。出題範囲は図鑑番号{first}の{nm[first]}から{last}の{nm[last]}まで。最初のパートナーの{st}や、{lg}も含まれます。'],
            'faq': [(f'{gen}のポケモンは何匹いますか？', f'{n}匹です。全国図鑑の{first}番から{last}番までが{gen}（{region}地方）のポケモンです。'),
                    (f'{gen}の御三家は？', f'{st}です。'),
                    (f'{gen}に多いタイプは？', f'多い順に{tl}です。2つのタイプを持つポケモンは両方に数えています。'),
                    FREE_FAQ[lang]],
            'list_label': f'{gen}のポケモン全{n}匹を見る（ネタバレ注意）',
            'card': (f'{gen}：{region}', f'{n}匹'),
        }
    o = ORDINALS[lang][g - 1]
    if lang == 'es':
        tl = join(lang, [f'{a} ({c})' for a, c in types])
        return {
            'title': f'Quiz Pokémon {o} generación: ¿puedes nombrar los {n}?',
            'description': f'Quiz gratis de la {o} generación: nombra los {n} Pokémon de {region}, de {nm[first]} a {nm[last]}. Sin registro, en el móvil o el ordenador.',
            'h1': f'Quiz de la {o} generación: nombra los {n} Pokémon de {region}',
            'play_label': f'▶ Empezar el quiz de la {o} generación',
            'intro': [f'La {o} generación trajo {n} Pokémon nuevos a la región de {region} en {games}. ¿Cuántos puedes nombrar de memoria?',
                      f'Escribe el nombre de un Pokémon y su carta se descubre. El quiz va del n.º {first}, {nm[first]}, al n.º {last}, {nm[last]}, e incluye a los iniciales {st} y a legendarios y singulares como {lg}.'],
            'faq': [(f'¿Cuántos Pokémon hay en la {o} generación?', f'Hay {n}, del n.º {first} al n.º {last} de la Pokédex Nacional.'),
                    (f'¿Cuáles son los iniciales de la {o} generación?', f'Los Pokémon iniciales de {region} son {st}.'),
                    (f'¿Qué tipos abundan más en la {o} generación?', f'Los más frecuentes son {tl}. Los Pokémon con dos tipos cuentan en ambos.'),
                    FREE_FAQ[lang]],
            'list_label': f'Ver los {n} Pokémon de la {o} generación (¡spoilers!)',
            'card': (f'Gen {g}: {region}', f'{n} Pokémon'),
        }
    tl = join(lang, [f'{a} ({c})' for a, c in types])
    return {
        'title': f'Quiz Pokémon {o} génération : trouve les {n} !',
        'description': f'Quiz gratuit de la {o} génération : trouve les {n} Pokémon de {region}, de {nm[first]} à {nm[last]}. Sans inscription, sur téléphone ou ordinateur.',
        'h1': f'Quiz {o} génération : trouve les {n} Pokémon de {region}',
        'play_label': f'▶ Lancer le quiz {o} génération',
        'intro': [f'La {o} génération a ajouté {n} Pokémon dans la région de {region}, avec {games}. Combien peux-tu en citer de mémoire ?',
                  f"Tape le nom d'un Pokémon et sa carte se dévoile. Le quiz va du n° {first}, {nm[first]}, au n° {last}, {nm[last]}, avec les Pokémon de départ {st} et des légendaires ou fabuleux comme {lg}."],
        'faq': [(f'Combien y a-t-il de Pokémon dans la {o} génération ?', f'Il y en a {n}, du n° {first} au n° {last} du Pokédex National.'),
                (f'Quels sont les Pokémon de départ de la {o} génération ?', f'Les Pokémon de départ de {region} sont {st}.'),
                (f'Quels types sont les plus fréquents dans la {o} génération ?', f'Les plus fréquents sont {tl}. Les Pokémon à deux types comptent dans les deux.'),
                FREE_FAQ[lang]],
        'list_label': f'Voir les {n} Pokémon de la {o} génération (spoilers !)',
        'card': (f'Gen {g} : {region}', f'{n} Pokémon'),
    }


# The other pages. {starters} and {legendary} are the sizes of those quizzes.
PAGES = {
    'ja': {
        'pokemon-silhouette-quiz': {
            'title': 'ポケモンシルエットクイズ：影だけで全1025匹わかる？',
            'description': '「だーれだ？」でおなじみ、影を見てポケモンの名前を当てる無料のシルエットクイズ。全1025匹から出題、世代を選んで遊ぶこともできます。',
            'h1': 'ポケモンシルエットクイズ', 'play_label': '▶ シルエットクイズを始める',
            'intro': ['どのポケモンも、最初は黒いシルエットだけ。形を見て名前を入力すると、カラーの姿が現れます。',
                      '全1025匹のシルエットが1つのボードに並びます。得意な世代だけで遊びたいときは「カスタムゲーム」で世代を選んでください。'],
            'how': ['シルエットは最初から表示されています。', '名前が完成した瞬間に正解になります。Enterキーは不要です。',
                    '難易度「むずかしい」にすると、シルエットなしの記憶勝負になります。', '進み具合はブラウザに保存されます。'],
            'faq': [('1つの世代だけで遊べますか？', 'はい。「カスタムゲーム」で好きな世代を選び、ヒントでシルエットを表示してください。'),
                    ('スマホでも遊べますか？', 'はい。スマホ、タブレット、パソコンのブラウザで遊べます。'), FREE_FAQ['ja']],
            'card': ('シルエットクイズ', '影だけで名前を当てる'),
        },
        'daily-pokemon-game': {
            'title': '毎日ポケモンクイズ：今日のポケモン、全部言える？',
            'description': '毎日新しい問題が出る無料のポケモンクイズ。5匹の「ミニ」と30匹の「ミディ」に挑戦して、連続記録をのばそう。',
            'h1': '毎日遊べるポケモンクイズ「デイリー」', 'play_label': '▶ 今日のデイリーを遊ぶ',
            'intro': ['毎日、世界中のプレイヤーに同じポケモンが出題されます。シルエットを見て全員の名前を当てましょう。',
                      'すぐ終わる「ミニ」は5匹、じっくり挑戦したい人向けの「ミディ」は30匹。結果は友だちにシェアできます。'],
            'how': ['ミニは5匹、ミディは30匹。新しい問題は、お住まいの地域の午前0時に出ます。', 'ミニとミディにはそれぞれ🔥連続記録があり、全問正解した日だけのびます。',
                    'リンクを送って、友だちに同じ問題で挑戦できます。', '遊びそびれた日は「過去のデイリー」で遊べます。'],
            'faq': [('新しい問題はいつ出ますか？', '毎日、お住まいの地域の午前0時です。'),
                    ('連続記録はどうすればのびますか？', 'その日のポケモンを全員当てるとのびます。ギブアップするとリセットされます。'),
                    ('過去の問題も遊べますか？', 'はい。デイリー画面の「過去のデイリーをプレイ」から選べます。'), FREE_FAQ['ja']],
            'card': ('毎日のデイリー', 'ミニ5匹・ミディ30匹'),
        },
        'pokemon-quiz-with-friends': {
            'title': '友だちと対戦できるポケモンクイズ：対戦・協力プレイ',
            'description': '友だちとオンラインで遊べる無料のポケモン名前当てクイズ。リアルタイムの対戦か、協力して図鑑を完成。リンクを送るだけで始められます。',
            'h1': '友だちと遊ぶポケモンクイズ', 'play_label': '▶ 友だちと遊ぶ',
            'intro': ['ポケモンにくわしいのはどっち？部屋を作ってリンクを送れば、リアルタイムで一緒に遊べます。登録もダウンロードも不要です。',
                      '⚔️「対戦」では相手より先に名前を入力。🤝「協力」では2人で力を合わせて図鑑を埋めます。'],
            'how': ['「対戦」か「協力」の部屋を作り、リンクか部屋コードを友だちに送ります。', '友だちが入るまで、ゲームのページを開いたままにしてください。',
                    '出題する世代は、始める前に選べます。', '入力した名前は、すぐに2人の画面に反映されます。'],
            'faq': [('何人で遊べますか？', '対戦も協力も2人用です。大人数のときは、全員で同じデイリーに挑戦して結果を比べるのがおすすめです。'),
                    ('離れた場所にいても遊べますか？', 'はい、インターネットがあれば遊べます。つながらないときは、同じWi-Fiかモバイル通信を試してください。'), FREE_FAQ['ja']],
            'card': ('友だちと遊ぶ', 'リアルタイム対戦と協力'),
        },
        'starter-pokemon-quiz': {
            'title': '御三家ポケモンクイズ：歴代の最初の3匹、全部言える？',
            'description': '歴代の御三家{starters}匹の名前を当てる無料クイズ。カントーの3匹から、発表されたばかりの第10世代まで。登録不要、スマホ対応。',
            'h1': '御三家ポケモンクイズ：全{starters}匹', 'play_label': '▶ 御三家クイズを始める',
            'intro': ['冒険の始まりに選ぶ3匹。フシギダネ・ヒトカゲ・ゼニガメから、第10世代のハブロウ・ポムケン・ミオリーまで、全{starters}匹の名前を言えますか？'],
            'faq': [('どのポケモンが出ますか？', '各世代の最初に選べる、くさ・ほのお・みずタイプのポケモン（進化前）です。発表済みの第10世代の3匹も含みます。'), FREE_FAQ['ja']],
            'list_label': '御三家{starters}匹を見る（ネタバレ注意）', 'card': ('御三家', '{starters}匹'),
        },
        'legendary-pokemon-quiz': {
            'title': '伝説のポケモンクイズ：全{legendary}匹、言えるかな？',
            'description': '伝説のポケモン{legendary}匹の名前を当てる無料クイズ。カントーの鳥ポケモンからコライドン・ミライドン・テラパゴスまで。登録不要、スマホ対応。',
            'h1': '伝説のポケモンクイズ：全{legendary}匹', 'play_label': '▶ 伝説のポケモンクイズを始める',
            'intro': ['フリーザー・サンダー・ファイヤーから、コライドン・ミライドン・テラパゴスまで。伝説のポケモン{legendary}匹のうち、いくつ名前を言えますか？'],
            'faq': [('どのポケモンが出ますか？', 'カプ・コケコやチオンジェンなども含めた、伝説のポケモン{legendary}匹です。ミュウなどの幻のポケモンは含みません。'), FREE_FAQ['ja']],
            'list_label': '伝説のポケモン{legendary}匹を見る（ネタバレ注意）', 'card': ('伝説のポケモン', '{legendary}匹'),
        },
        'pokemon-quizzes': {
            'title': 'ポケモンクイズ一覧：世代別・シルエット・毎日の問題',
            'description': '無料で遊べるポケモンクイズのまとめ。第1世代から第9世代までの名前当て、シルエット、御三家、伝説、毎日の問題、友だちとの対戦。',
            'h1': 'ポケモンクイズ一覧',
            'intro': ['世代別の名前当てから、シルエット、毎日の問題、友だちとの対戦まで。好きなクイズを選んでください。すべて無料で、ブラウザですぐに遊べます。'],
        },
    },
    'es': {
        'pokemon-silhouette-quiz': {
            'title': '¿Quién es ese Pokémon? Quiz de siluetas con los 1025',
            'description': 'Adivina el Pokémon por su silueta. Quiz gratis con los 1025 Pokémon en sombra: escribe el nombre correcto y se descubre. Sin registro.',
            'h1': 'Adivina el Pokémon por su silueta', 'play_label': '▶ Empezar el quiz de siluetas',
            'intro': ['¿Quién es ese Pokémon? Todos empiezan como una silueta oscura. Reconoce la forma, escribe el nombre y el Pokémon aparece a todo color.',
                      'Verás las siluetas de los 1025 en un solo tablero. Si prefieres solo algunas generaciones, elígelas en «Partida personalizada».'],
            'how': ['Las siluetas se ven desde el principio.', 'En cuanto el nombre es correcto, se acepta. No hace falta pulsar Intro.',
                    '¿Quieres más reto? Elige la dificultad Difícil y juega de memoria, sin siluetas.', 'Tu progreso se guarda en el navegador.'],
            'faq': [('¿Puedo jugar con una sola generación?', 'Sí. Abre «Partida personalizada», elige las generaciones y activa las siluetas en las pistas.'),
                    ('¿Funciona en el móvil?', 'Sí, funciona en el navegador del móvil, la tableta y el ordenador.'), FREE_FAQ['es']],
            'card': ('Quiz de siluetas', 'Adivina cada Pokémon por su sombra'),
        },
        'daily-pokemon-game': {
            'title': 'Juego diario de Pokémon: un quiz nuevo cada día',
            'description': 'Juego diario de Pokémon gratis. Cada día hay Pokémon nuevos que adivinar: Mini (5) y Midi (30). Mantén tu racha y reta a tus amigos.',
            'h1': 'El juego diario de Pokémon', 'play_label': '▶ Jugar el Diario de hoy',
            'intro': ['Cada día salen los mismos Pokémon para todos los jugadores del mundo. Mira las siluetas y nómbralos todos.',
                      'Elige Mini, con 5 Pokémon para una partida rápida, o Midi, con 30 para un reto de verdad. Al terminar puedes compartir tu resultado.'],
            'how': ['Mini: 5 Pokémon. Midi: 30 Pokémon. Hay un Diario nuevo a medianoche, en tu zona horaria.', 'Cada modo tiene su propia racha 🔥, que solo crece si los aciertas todos.',
                    'Envía un enlace para retar a un amigo con los mismos Pokémon.', '¿Te perdiste un día? Puedes jugar los retos anteriores.'],
            'faq': [('¿Cuándo cambia el Diario?', 'Cada día a medianoche, en tu zona horaria.'),
                    ('¿Cómo funciona la racha?', 'Crece cuando aciertas todos los Pokémon del día. Si te rindes, vuelve a cero.'),
                    ('¿Puedo jugar días anteriores?', 'Sí. Abre «Jugar retos anteriores» en la pestaña Diario.'), FREE_FAQ['es']],
            'card': ('Juego diario', 'Mini (5) y Midi (30), cada día'),
        },
        'pokemon-quiz-with-friends': {
            'title': 'Quiz Pokémon con amigos: duelo o cooperativo online',
            'description': 'Juega a un quiz de Pokémon online con un amigo. Duelo en tiempo real o modo cooperativo para completar la Pokédex. Gratis: solo comparte un enlace.',
            'h1': 'Quiz Pokémon para jugar con amigos', 'play_label': '▶ Jugar con amigos',
            'intro': ['¿Quién sabe más de Pokémon, tú o tu amigo? Crea una sala, comparte el enlace y jugad juntos en tiempo real. Sin cuentas ni descargas.',
                      'En ⚔️ Duelo compites por nombrar cada Pokémon antes que tu rival. En 🤝 Cooperativo completáis la Pokédex en equipo.'],
            'how': ['Crea una sala de Duelo o Cooperativo y envía el enlace o el código.', 'Deja abierta la página del juego hasta que tu amigo entre.',
                    'Elige las generaciones antes de empezar.', 'Cada nombre que escribes aparece al instante en las dos pantallas.'],
            'faq': [('¿Cuántas personas pueden jugar?', 'Duelo y Cooperativo son para dos. Si sois más, jugad todos el mismo Diario y comparad los resultados.'),
                    ('¿Hay que estar en el mismo sitio?', 'No, se juega por internet. Si no conecta, probad la misma Wi-Fi o los datos móviles.'), FREE_FAQ['es']],
            'card': ('Jugar con amigos', 'Duelo en tiempo real y cooperativo'),
        },
        'starter-pokemon-quiz': {
            'title': 'Quiz de Pokémon iniciales: ¿puedes nombrar los {starters}?',
            'description': 'Quiz gratis de los Pokémon iniciales: nombra los {starters}, de Bulbasaur, Charmander y Squirtle a los de la décima generación. Sin registro.',
            'h1': 'Quiz de los {starters} Pokémon iniciales', 'play_label': '▶ Empezar el quiz de iniciales',
            'intro': ['Toda aventura empieza eligiendo entre tres. ¿Puedes nombrar los {starters} Pokémon iniciales, de Bulbasaur, Charmander y Squirtle a Browt, Pombon y Gecqua, los de la décima generación?'],
            'faq': [('¿Qué Pokémon incluye?', 'Los iniciales de planta, fuego y agua de cada generación, en su primera etapa, incluidos los tres ya presentados de la décima.'), FREE_FAQ['es']],
            'list_label': 'Ver los {starters} iniciales (¡spoilers!)', 'card': ('Iniciales', '{starters} Pokémon'),
        },
        'legendary-pokemon-quiz': {
            'title': 'Quiz de Pokémon legendarios: ¿puedes nombrar los {legendary}?',
            'description': 'Quiz gratis de Pokémon legendarios: nombra los {legendary}, de las aves de Kanto a Koraidon, Miraidon y Terapagos. Sin registro, en móvil u ordenador.',
            'h1': 'Quiz de los {legendary} Pokémon legendarios', 'play_label': '▶ Empezar el quiz de legendarios',
            'intro': ['De Articuno, Zapdos y Moltres a Koraidon, Miraidon y Terapagos: ¿cuántos de los {legendary} Pokémon legendarios puedes nombrar de memoria?'],
            'faq': [('¿Qué Pokémon incluye?', 'Los {legendary} legendarios, también Tapu Koko o Wo-Chien. Los singulares, como Mew, no entran en este quiz.'), FREE_FAQ['es']],
            'list_label': 'Ver los {legendary} legendarios (¡spoilers!)', 'card': ('Legendarios', '{legendary} Pokémon'),
        },
        'pokemon-quizzes': {
            'title': 'Quizzes de Pokémon: por generación, siluetas y reto diario',
            'description': 'Todos los quizzes de Pokémon gratis en español: las nueve generaciones, siluetas, iniciales, legendarios, el reto diario y partidas con amigos.',
            'h1': 'Quizzes de Pokémon en español',
            'intro': ['Elige una generación, adivina siluetas, juega el reto diario o desafía a un amigo. Todos los quizzes son gratis y se juegan en el navegador.'],
        },
    },
    'fr': {
        'pokemon-silhouette-quiz': {
            'title': 'Quel est ce Pokémon ? Quiz silhouette avec les 1025',
            'description': "Devine le Pokémon grâce à sa silhouette. Quiz gratuit avec les 1025 Pokémon dans l'ombre : tape le bon nom pour le dévoiler. Sans inscription.",
            'h1': 'Quiz silhouette : quel est ce Pokémon ?', 'play_label': '▶ Lancer le quiz silhouette',
            'intro': ["Quel est ce Pokémon ? Au début, chacun n'est qu'une ombre. Reconnais la forme, tape le nom, et le Pokémon apparaît en couleur.",
                      'Les silhouettes des 1025 Pokémon sont réunies sur un seul plateau. Pour choisir tes générations, ouvre « Partie personnalisée ».'],
            'how': ['Les silhouettes sont visibles dès le départ.', "Dès que le nom est correct, il est accepté. Pas besoin d'appuyer sur Entrée.",
                    'Envie de plus de défi ? Choisis la difficulté Difficile et joue de mémoire, sans silhouettes.', 'Ta progression est enregistrée dans le navigateur.'],
            'faq': [('Puis-je jouer avec une seule génération ?', 'Oui. Ouvre « Partie personnalisée », choisis tes générations et active les silhouettes dans les indices.'),
                    ('Est-ce que ça marche sur téléphone ?', 'Oui, dans le navigateur du téléphone, de la tablette ou de l\'ordinateur.'), FREE_FAQ['fr']],
            'card': ('Quiz silhouette', 'Reconnais chaque Pokémon à son ombre'),
        },
        'daily-pokemon-game': {
            'title': 'Jeu Pokémon du jour : un nouveau quiz chaque jour',
            'description': "Le jeu Pokémon du jour, gratuit. Chaque jour, de nouveaux Pokémon à deviner : Mini (5) et Midi (30). Garde ta série et défie tes amis.",
            'h1': 'Le jeu Pokémon du jour', 'play_label': '▶ Jouer au Défi du jour',
            'intro': ['Chaque jour, les mêmes Pokémon attendent tous les joueurs du monde. Observe les silhouettes et nomme-les tous.',
                      'Choisis Mini, 5 Pokémon pour une partie rapide, ou Midi, 30 Pokémon pour un vrai défi. À la fin, tu peux partager ton résultat.'],
            'how': ['Mini : 5 Pokémon. Midi : 30 Pokémon. Un nouveau défi arrive à minuit, dans ton fuseau horaire.', 'Chaque mode a sa propre série 🔥, qui ne grandit que si tu les trouves tous.',
                    'Envoie un lien pour défier un ami avec les mêmes Pokémon.', 'Tu as raté un jour ? Les défis précédents restent jouables.'],
            'faq': [('Quand le défi change-t-il ?', 'Chaque jour à minuit, dans ton fuseau horaire.'),
                    ('Comment fonctionne la série ?', 'Elle grandit quand tu trouves tous les Pokémon du jour. Si tu abandonnes, elle repart à zéro.'),
                    ('Puis-je jouer aux jours passés ?', "Oui. Ouvre « Jouer aux défis précédents » dans l'onglet Défi du jour."), FREE_FAQ['fr']],
            'card': ('Défi du jour', 'Mini (5) et Midi (30), chaque jour'),
        },
        'pokemon-quiz-with-friends': {
            'title': 'Quiz Pokémon entre amis : duel ou coop en ligne',
            'description': "Joue à un quiz Pokémon en ligne avec un ami. Duel en temps réel ou mode coop pour remplir le Pokédex. Gratuit : il suffit de partager un lien.",
            'h1': 'Quiz Pokémon entre amis', 'play_label': '▶ Jouer entre amis',
            'intro': ["Qui connaît le plus de Pokémon, toi ou ton ami ? Crée une salle, partage le lien et jouez ensemble en temps réel. Sans compte ni téléchargement.",
                      "En ⚔️ Duel, nomme chaque Pokémon avant ton adversaire. En 🤝 Coop, remplissez le Pokédex en équipe."],
            'how': ['Crée une salle Duel ou Coop et envoie le lien ou le code.', "Garde la page du jeu ouverte jusqu'à l'arrivée de ton ami.",
                    'Choisis les générations avant de commencer.', "Chaque nom tapé s'affiche aussitôt sur les deux écrans."],
            'faq': [('À combien peut-on jouer ?', 'Duel et Coop se jouent à deux. Si vous êtes plus nombreux, faites tous le même Défi du jour et comparez vos résultats.'),
                    ('Faut-il être au même endroit ?', 'Non, le jeu se fait par internet. Si la connexion échoue, essayez le même Wi-Fi ou les données mobiles.'), FREE_FAQ['fr']],
            'card': ('Jouer entre amis', 'Duel en temps réel et coop'),
        },
        'starter-pokemon-quiz': {
            'title': 'Quiz Pokémon de départ : trouve les {starters} starters !',
            'description': 'Quiz gratuit sur les starters : trouve les {starters} Pokémon de départ, de Bulbizarre, Salamèche et Carapuce à ceux de la dixième génération. Sans inscription.',
            'h1': 'Quiz des starters : les {starters} Pokémon de départ', 'play_label': '▶ Lancer le quiz des starters',
            'intro': ["Toute aventure commence par un choix entre trois Pokémon. Peux-tu citer les {starters} starters, de Bulbizarre, Salamèche et Carapuce à Broussatif, Caloulou et Ogéko, ceux de la dixième génération ?"],
            'faq': [('Quels Pokémon sont inclus ?', 'Les Pokémon de départ Plante, Feu et Eau de chaque génération, à leur premier stade, avec les trois déjà annoncés de la dixième.'), FREE_FAQ['fr']],
            'list_label': 'Voir les {starters} starters (spoilers !)', 'card': ('Starters', '{starters} Pokémon'),
        },
        'legendary-pokemon-quiz': {
            'title': 'Quiz Pokémon légendaires : trouve les {legendary} !',
            'description': 'Quiz gratuit sur les Pokémon légendaires : trouve les {legendary}, des oiseaux de Kanto à Koraidon, Miraidon et Terapagos. Sans inscription.',
            'h1': 'Quiz des {legendary} Pokémon légendaires', 'play_label': '▶ Lancer le quiz des légendaires',
            'intro': ["D'Artikodin, Électhor et Sulfura à Koraidon, Miraidon et Terapagos : combien des {legendary} Pokémon légendaires peux-tu citer de mémoire ?"],
            'faq': [('Quels Pokémon sont inclus ?', 'Les {legendary} légendaires, y compris Tokorico ou Chongjian. Les fabuleux, comme Mew, ne font pas partie de ce quiz.'), FREE_FAQ['fr']],
            'list_label': 'Voir les {legendary} légendaires (spoilers !)', 'card': ('Légendaires', '{legendary} Pokémon'),
        },
        'pokemon-quizzes': {
            'title': 'Tous les quiz Pokémon : générations, silhouettes, défi du jour',
            'description': 'Tous les quiz Pokémon gratuits en français : les neuf générations, les silhouettes, les starters, les légendaires, le défi du jour et le jeu entre amis.',
            'h1': 'Tous les quiz Pokémon en français',
            'intro': ['Choisis une génération, devine des silhouettes, relève le défi du jour ou affronte un ami. Tous les quiz sont gratuits et se jouent dans le navigateur.'],
        },
    },
}


def fill(v, **kw):
    """Put the counts into every text of a page."""
    if isinstance(v, str):
        for k, x in kw.items():
            v = v.replace('{' + k + '}', str(x))
        return v
    if isinstance(v, dict):
        return {k: fill(x, **kw) for k, x in v.items()}
    return type(v)(fill(x, **kw) for x in v)


def localize(lang, v):
    """Last typographic pass for a whole page."""
    if lang != 'fr':
        return v
    if isinstance(v, str):
        return french_spaces(v)
    if isinstance(v, dict):
        return {k: localize(lang, x) for k, x in v.items()}
    if isinstance(v, (list, tuple)):
        return type(v)(localize(lang, x) for x in v)
    return v
