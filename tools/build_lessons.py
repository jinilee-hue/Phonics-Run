"""FPR K Lessons 1-10 for Phonics Run -> js/lessons.js (+ assets/words/<w>.webp for the pictures the game lacks).

User 2026-12-08: "파닉스 lesson별 게임들은 lesson10까지는 이어서 할수 있게 … 이미지 및 음가는 콘스텔라에서 필요한거 다운받아".
The words come from the shared table phonics-kit/tools/lessons.py (Constella lesson packs in Phonics/공통자료):
  - targets = lessons.lesson(n)['targets'] — every one of them (the pictures to collect);
  - traps   = a hand-picked few of lessons.lesson(n)['others'] (the pictures to jump over): clear pictures of things,
    without the lesson's letter anywhere in the word (cat in a /t/ lesson ends in t, mouse ends in /s/, elephant has /f/)
    and nothing that looks like one of the lesson's own pictures (pat and fat show a cat, nap a sleeping cat, dad a man,
    foot ~ toe, desk ~ table, dog ~ wet puppy). Pictures of actions or colours (sat, see, tap, tan, black …) are left out.
Lesson 1 keeps the game's own 18 m-words, 9 traps, PNG pictures and clips exactly as they were (js/level.js).
A lesson's picture: the PNG the game already has when the pack's picture is the same file as lesson 1's (every word but
moon — the newer packs draw a crescent), else <w>.webp made from that lesson's pack picture (512 px, like sync_pack.py).
Expected phonemes (PhonicsAPI.judge's table): the kit's cache of the server's G2P per pack (cache/ph/<tb_id>.json, filled
by lessonpack.phonemes), else papi.g2p (cache/ph/g2p.json) — read here, never rewritten unless a word is missing.

uv run --with pillow python tools/build_lessons.py
"""
import hashlib, json, pathlib, sys

KIT = pathlib.Path.home() / 'Documents/Jini/2026/Phonics/phonics-kit'
sys.path.insert(0, str(KIT / 'tools'))
import lessons  # noqa: E402
import lessonpack  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parent.parent
WORDS_DIR = ROOT / 'assets' / 'words'

# lesson 1 = the game as it was (js/level.js M_WORDS / OTHER_WORDS)
L1_TARGETS = ['moon', 'map', 'milk', 'mop', 'man', 'meat', 'mat', 'mitt', 'mouse', 'mug', 'mail',
              'monkey', 'mushroom', 'mirror', 'match', 'mice', 'mouth', 'mask']
L1_TRAPS = ['egg', 'lid', 'ten', 'heart', 'fox', 'gift', 'kite', 'gate', 'doll']
# the courses have 9 trap cards: a lesson with fewer traps deals them again in later worlds (never twice in one world)
TRAPS = {
    2: ['bed', 'log', 'milk', 'moon', 'mop', 'nose', 'pin', 'pot', 'swing'],
    3: ['ant', 'apple', 'ball', 'bone', 'can', 'man', 'milk', 'moon', 'mop'],
    4: ['can', 'clock', 'monkey', 'moon', 'rock', 'sink', 'six', 'sock', 'sun'],
    5: ['bus', 'can', 'mat', 'sun', 'ten', 'tent', 'tiger', 'toast', 'tub'],
    6: ['apple', 'map', 'mat', 'mice', 'mitt', 'pie', 'pot'],
    7: ['ant', 'can', 'dog', 'fan', 'flower', 'hat', 'man', 'pan', 'tree'],
    8: ['man', 'map', 'mat', 'nine', 'paint', 'pie', 'pin', 'top'],
    9: ['boot', 'can', 'cow', 'man', 'pan', 'pin', 'sock', 'tooth', 'tub'],
    10: ['cap', 'cat', 'fish', 'map', 'pin', 'pot', 'tent', 'top', 'turtle'],
}


def md5(p):
    return hashlib.md5(pathlib.Path(p).read_bytes()).hexdigest()


def select():
    """[{n, tb, sound, label, tag, kind, phoneme, targets: [w], traps: [w], entries: {w: lessonpack entry}}] for 1..10"""
    out = []
    for n in lessons.ALL:
        L = lessons.lesson(n)
        ent = {e['w'].lower(): e for e in L['targets'] + L['others']}
        if n == 1:
            pk = lessonpack.load(L['pack'])
            for w in L1_TARGETS + L1_TRAPS:
                ent.setdefault(w, pk['words'].get(w))
            targets, traps = L1_TARGETS, L1_TRAPS
        else:
            targets = [e['w'].lower() for e in L['targets']]
            others = {e['w'].lower() for e in L['others']}
            traps = TRAPS[n]
            bad = [w for w in traps if w not in others]
            assert not bad, f'lesson {n}: traps not among lessons.others: {bad}'
            assert len(targets) >= 4, f'lesson {n}: a world needs 4 different pictures'
        s = L['sound']
        out.append({'n': n, 'tb': L['tb_id'], 'sound': s, 'label': L['label'], 'kind': L['kind'],
                    'tag': s.upper() + s, 'phoneme': L['phoneme'], 'targets': targets, 'traps': traps,
                    'entries': {w: ent[w] for w in targets + traps}})
    return out


def main():
    from PIL import Image
    import papi
    data = select()
    l1 = data[0]['entries']
    ph_all, made = {}, []
    for L in data:
        L['img'] = {}
        cache = {}
        cf = KIT / 'cache' / 'ph' / f"{L['tb']}.json"
        if cf.exists():
            cache = json.loads(cf.read_text())
        for w in L['targets'] + L['traps']:
            e = L['entries'][w]
            png = WORDS_DIR / f'{w}.png'
            same = w in l1 and l1[w] and l1[w]['image'] and md5(l1[w]['image']) == md5(e['image'])
            if L['n'] == 1 or (png.exists() and same):
                L['img'][w] = f'{w}.png'
            else:
                dst = WORDS_DIR / f'{w}.webp'
                if not dst.exists():
                    im = Image.open(e['image']).convert('RGBA')
                    im.thumbnail((512, 512), Image.LANCZOS)
                    im.save(dst, quality=88, method=6)
                    made.append(dst.name)
                L['img'][w] = dst.name
            if L['n'] > 1 and w not in ph_all:
                ph = cache.get(w) if cache.get('_version') else None
                ph_all[w] = ph or papi.g2p([w])[w]
    js = ['/* generated by tools/build_lessons.py — do not edit */',
          '// FPR K Lessons 1-10 (phonics-kit/tools/lessons.py, Constella lesson packs). targets = the pictures to collect',
          '// (the lesson\'s sound), traps = the pictures to jump over; img = the picture file in assets/words/;',
          '// kind \'vowel\' = the sound may be in the middle (cat, fin). Lesson 1 = the game as it was.',
          'export const LESSONS = [']
    for L in data:
        row = {'n': L['n'], 'tb': L['tb'], 'sound': L['sound'], 'tag': L['tag'], 'label': L['label'], 'kind': L['kind'],
               'targets': L['targets'], 'traps': L['traps'], 'img': L['img']}
        js.append('  ' + json.dumps(row, ensure_ascii=False) + ',')
    js.append('];')
    js.append('// expected sounds of the lesson 2-10 words (the server\'s G2P, phonics-kit cache/ph) — PhonicsAPI.judge\'s table')
    js.append('export const LESSON_PHON = ' + json.dumps(ph_all, ensure_ascii=False) + ';')
    (ROOT / 'js' / 'lessons.js').write_text('\n'.join(js) + '\n', encoding='utf-8')
    for L in data:
        print(f"L{L['n']:<2} {L['tag']} {L['kind']:9} targets {len(L['targets']):2}: {' '.join(L['targets'])}")
        print(f"{'':19}traps   {len(L['traps']):2}: {' '.join(L['traps'])}")
    print('new pictures:', len(made), sum((WORDS_DIR / f).stat().st_size for f in made) // 1024, 'KB')


if __name__ == '__main__':
    main()
