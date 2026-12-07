"""Build atlas/editorials.json and atlas/img/ed/<slug>/*.webp from output/editorials/.

Run from the repo root after editorial_scraper.py:   python3 atlas/tools/editorials.py
Same image treatment as gen_data.py: flatten on white, longest side <= 1400 px, WebP q82.
"""
import json
import os

from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SRC = os.path.join(ROOT, 'output', 'editorials', 'editorials.json')
SITE = os.path.join(ROOT, 'atlas')


def webp(src, slug):
    name = os.path.splitext(os.path.basename(src))[0] + '.webp'
    rel = f'img/ed/{slug}/{name}'
    out = os.path.join(SITE, rel)
    if not os.path.exists(out):
        os.makedirs(os.path.dirname(out), exist_ok=True)
        im = Image.open(src)
        im.seek(0)
        im = im.convert('RGBA')
        bg = Image.new('RGBA', im.size, (255, 255, 255, 255))
        bg.alpha_composite(im)
        im = bg.convert('RGB')
        im.thumbnail((1400, 1400))
        im.save(out, 'WEBP', quality=82)
    w, h = Image.open(out).size
    return {'src': rel, 'w': w, 'h': h}


def main():
    recs = json.load(open(SRC, encoding='utf-8'))
    out, n_img = {}, 0
    for r in recs:
        e = {'number': r.get('number'), 'title': r.get('title'), 'url': r.get('url'), 'status': r['status'], 'figures': []}
        seen = set()
        for f in r.get('figures', []):
            imgs = []
            for im in f['images']:
                p = im.get('path')
                if not p or im['url'] in seen:
                    continue
                seen.add(im['url'])
                try:
                    imgs.append(webp(os.path.join(ROOT, p), r['slug']))
                except Exception as ex:  # unreadable download: skip that frame
                    print('skip', p, ex)
            if imgs:
                e['figures'].append({'approach': f['approach'], 'kind': f['kind'], 'alt': f['alt'], 'imgs': imgs})
                n_img += len(imgs)
        out[r['slug']] = e
    with open(os.path.join(SITE, 'editorials.json'), 'w', encoding='utf-8') as fh:
        json.dump(out, fh, ensure_ascii=False, separators=(',', ':'))
    ok = sum(1 for e in out.values() if e['figures'])
    print(f'{len(out)} problems, {ok} with figures, {n_img} images -> atlas/editorials.json')


if __name__ == '__main__':
    main()
