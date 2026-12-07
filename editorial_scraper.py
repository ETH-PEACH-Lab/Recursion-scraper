"""
Scrape the official LeetCode Editorial for a fixed list of problems.

The main scraper only visits problems tagged `recursion` and only reads community
solutions. The taxonomy page (atlas/taxonomy/) cites problems outside that tag
(e.g. 140 Word Break II), and the editorials often carry the clearest recursion
figures. This script fetches, for each problem slug:
  - the editorial markdown (saved as output/editorials/<slug>.md)
  - every figure: standalone images ![..](../Figures/..) and slideshows
    !?!../Documents/..json:w,h!?! (each slide image), downloaded to
    output/editorials/img/<slug>/
and writes output/editorials/editorials.json with the approach heading each figure
belongs to.

Usage:  venv/bin/python editorial_scraper.py [slug ...]
        (no slugs: every problem cited in atlas/taxonomy/index.html)
"""
import json
import os
import re
import sys
import time
from urllib.parse import urljoin

import requests

import config
from utils import logger

OUT = os.path.join(config.OUTPUT_DIR, 'editorials')
DELAY = max(1.0, float(config.DELAY_BETWEEN_REQUESTS))

QUERY = """query officialSolution($titleSlug: String!) {
  question(titleSlug: $titleSlug) {
    questionFrontendId title titleSlug
    solution { id title content paidOnly hasVideoSolution canSeeDetail }
  }
}"""


def taxonomy_slugs():
    """Problem number -> slug, as cited by the taxonomy page."""
    html = open(os.path.join('atlas', 'taxonomy', 'index.html'), encoding='utf-8').read()
    block = html[html.index('const LC={'):]
    block = block[:block.index('};')]
    return {n: slug for n, slug in re.findall(r"'([\d.]+)':\['([a-z0-9-]+)'", block)}


def session():
    s = requests.Session()
    s.headers.update(config.HEADERS)
    s.headers['Content-Type'] = 'application/json'
    if config.LEETCODE_SESSION:
        s.cookies.set('LEETCODE_SESSION', config.LEETCODE_SESSION, domain='.leetcode.com')
    if config.CSRF_TOKEN:
        s.cookies.set('csrftoken', config.CSRF_TOKEN, domain='.leetcode.com')
        s.headers['x-csrftoken'] = config.CSRF_TOKEN
    return s


def get(s, url, **kw):
    for attempt in range(config.MAX_RETRIES):
        try:
            r = s.get(url, timeout=config.TIMEOUT, **kw)
            if r.status_code == 200:
                return r
            logger.warning(f'{r.status_code} {url}')
            if r.status_code in (403, 404):
                return None
        except requests.RequestException as e:
            logger.warning(f'{e} ({url})')
        time.sleep(DELAY * (attempt + 1))
    return None


def figures(content, base):
    """Yield (heading, kind, alt, ref) in document order."""
    heading = ''
    pat = re.compile(r'^(#{2,4})\s+(.*)$|!\?!([^!]+?)!\?!|!\[([^\]]*)\]\(([^)\s]+)[^)]*\)', re.M)
    for m in pat.finditer(content):
        if m.group(1):
            h = m.group(2).strip()
            if not re.match(r'(Solution|Overview|Complexity Analysis|Algorithm|Intuition|Implementation)\b', h):
                heading = h
        elif m.group(3):
            ref = m.group(3).split(':')[0]
            yield heading, 'slides', '', urljoin(base, ref)
        else:
            yield heading, 'image', m.group(4), urljoin(base, m.group(5))


def save(s, url, folder):
    os.makedirs(folder, exist_ok=True)
    name = re.sub(r'[^A-Za-z0-9._-]', '_', url.split('/')[-1].split('?')[0]) or 'img'
    path = os.path.join(folder, name)
    if os.path.exists(path) and os.path.getsize(path) > 0:
        return path
    r = get(s, url)
    time.sleep(DELAY / 2)
    if not r:
        return None
    with open(path, 'wb') as f:
        f.write(r.content)
    return path


def scrape(s, number, slug):
    base = f'https://leetcode.com/problems/{slug}/editorial/'
    r = s.post(config.LEETCODE_API_URL, json={'query': QUERY, 'variables': {'titleSlug': slug}},
               headers={'Referer': base}, timeout=config.TIMEOUT)
    time.sleep(DELAY)
    q = (r.json().get('data') or {}).get('question') if r.ok else None
    rec = {'number': number, 'slug': slug, 'url': base, 'title': (q or {}).get('title'), 'status': 'missing', 'figures': []}
    sol = (q or {}).get('solution')
    if not q:
        rec['status'] = 'no question'
        return rec
    if not sol:
        rec['status'] = 'no editorial'
        return rec
    rec.update(paidOnly=sol.get('paidOnly'), canSeeDetail=sol.get('canSeeDetail'))
    content = sol.get('content') or ''
    if not content.strip():
        rec['status'] = 'locked' if sol.get('paidOnly') else 'empty'
        return rec
    rec['status'] = 'ok'
    with open(os.path.join(OUT, f'{slug}.md'), 'w', encoding='utf-8') as f:
        f.write(content)
    folder = os.path.join(OUT, 'img', slug)
    for heading, kind, alt, url in figures(content, base):
        fig = {'approach': heading, 'kind': kind, 'alt': alt, 'source': url, 'images': []}
        if kind == 'image':
            urls = [url]
        else:
            j = get(s, url)
            time.sleep(DELAY / 2)
            try:
                urls = [urljoin(base, t['image']) for t in (j.json().get('timeline') or [])] if j else []
            except ValueError:
                urls = []
        for u in urls:
            p = save(s, u, folder)
            fig['images'].append({'url': u, 'path': p})
        rec['figures'].append(fig)
    return rec


def main():
    os.makedirs(OUT, exist_ok=True)
    nums = taxonomy_slugs()
    wanted = sys.argv[1:] or list(nums.values())
    by_slug = {v: k for k, v in nums.items()}
    index_path = os.path.join(OUT, 'editorials.json')
    done = {}
    if os.path.exists(index_path):
        done = {r['slug']: r for r in json.load(open(index_path, encoding='utf-8'))}
    s = session()
    logger.info(f'Editorials for {len(wanted)} problems (authenticated: {bool(config.LEETCODE_SESSION)})')
    for slug in wanted:
        try:
            rec = scrape(s, by_slug.get(slug, ''), slug)
        except Exception as e:  # keep going; record the failure
            rec = {'slug': slug, 'number': by_slug.get(slug, ''), 'status': f'error: {e}', 'figures': []}
        done[slug] = rec
        n_img = sum(len(f['images']) for f in rec['figures'])
        logger.info(f"{rec.get('number', ''):>5} {slug}: {rec['status']}, {len(rec['figures'])} figures, {n_img} images")
        with open(index_path, 'w', encoding='utf-8') as f:
            json.dump(list(done.values()), f, ensure_ascii=False, indent=1)
    logger.info(f'Wrote {index_path}')


if __name__ == '__main__':
    main()
