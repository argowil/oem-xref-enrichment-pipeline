import csv
import re
import time
from typing import List, Optional, Tuple

import requests
from bs4 import BeautifulSoup

INPUT_CSV = 'data/output/external-lookups/Digikey_PartLookup_Input.csv'
OUTPUT_CSV = 'data/output/external-lookups/NoAccount_Enrichment_Result.csv'

# Public, no-login search endpoints
SEARCH_URLS = [
    ('mouser', 'https://www.mouser.com/c/?q={q}'),
    ('lcsc', 'https://www.lcsc.com/search?q={q}'),
    ('tme', 'https://www.tme.eu/en/katalog/?search={q}'),
    ('rs', 'https://nl.rs-online.com/web/c/?searchTerm={q}'),
    ('farnell', 'https://nl.farnell.com/search?st={q}'),
]

DIRECT_URLS = [
    ('lapp', 'https://www.lapp.com/en/de/search?query={q}'),
    ('helu', 'https://shop.helu.com/de-de/search?query={q}'),
    ('jst', 'https://www.jst.com/?s={q}'),
]

HEADERS = {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 '
                  '(KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36'
}

TIMEOUT = 12


def normalize_token(s: str) -> str:
    return re.sub(r'[^A-Z0-9]', '', s.upper())


def fetch_title(url: str, session: requests.Session) -> Optional[str]:
    try:
        resp = session.get(url, headers=HEADERS, timeout=TIMEOUT, allow_redirects=True)
        if resp.status_code != 200:
            return None
        soup = BeautifulSoup(resp.text, 'lxml')
        title = soup.title.get_text(' ', strip=True) if soup.title else ''
        if not title:
            h1 = soup.find('h1')
            title = h1.get_text(' ', strip=True) if h1 else ''
        return title or None
    except Exception:
        return None


def score_hit(token: str, title: str, hint: str) -> Tuple[int, str]:
    token_n = normalize_token(token)
    title_u = title.upper()
    title_n = normalize_token(title)

    score = 0
    reason = []

    if token_n and token_n in title_n:
        score += 60
        reason.append('TOKEN_IN_TITLE')

    if hint and hint in title_u:
        score += 25
        reason.append('MFR_HINT_MATCH')

    if '-' in token and token.upper() in title_u:
        score += 10
        reason.append('EXACT_DASH_FORMAT')

    if score >= 80:
        conf = 'Hoog'
    elif score >= 55:
        conf = 'Medium'
    elif score >= 35:
        conf = 'Laag'
    else:
        conf = 'Geen'

    return score, conf + ('|' + '+'.join(reason) if reason else '')


def lookup_token(token: str, hint: str, session: requests.Session):
    best = None

    for source, tmpl in SEARCH_URLS:
        url = tmpl.format(q=requests.utils.quote(token))
        title = fetch_title(url, session)
        if not title:
            continue

        score, conf_reason = score_hit(token, title, hint)
        if score < 35:
            continue

        rec = {
            'token': token,
            'hint': hint,
            'source': source,
            'url': url,
            'title': title,
            'score': score,
            'confidence': conf_reason.split('|', 1)[0],
            'reason': conf_reason.split('|', 1)[1] if '|' in conf_reason else '',
        }

        if best is None or rec['score'] > best['score']:
            best = rec

        time.sleep(0.2)

    # Try direct vendor search endpoints as fallback.
    for source, tmpl in DIRECT_URLS:
        url = tmpl.format(q=requests.utils.quote(token))
        title = fetch_title(url, session)
        if not title:
            continue

        score, conf_reason = score_hit(token, title, hint)
        if score < 25:
            continue

        rec = {
            'token': token,
            'hint': hint,
            'source': source,
            'url': url,
            'title': title,
            'score': score,
            'confidence': 'Medium' if score >= 55 else 'Laag',
            'reason': conf_reason.split('|', 1)[1] if '|' in conf_reason else '',
        }

        if best is None or rec['score'] > best['score']:
            best = rec

        time.sleep(0.2)

    return best


def main():
    with open(INPUT_CSV, 'r', encoding='utf-8-sig', newline='') as f:
        reader = csv.DictReader(f)
        rows = list(reader)

    out = []
    misses = 0

    with requests.Session() as session:
        for i, row in enumerate(rows, start=1):
            token = (row.get('query_part') or '').strip()
            hint = (row.get('manufacturer_hint') or '').strip().upper()
            snippet = (row.get('description_snippet') or '').strip()

            if not token:
                continue

            hit = lookup_token(token, hint, session)
            if hit is None:
                misses += 1
                out.append({
                    'query_part': token,
                    'manufacturer_hint': hint,
                    'description_snippet': snippet,
                    'oem_candidate': '',
                    'betrouwbaarheid': 'Laag',
                    'bron': '',
                    'bron_url': '',
                    'bewijs': 'NO_PUBLIC_MATCH'
                })
            else:
                out.append({
                    'query_part': token,
                    'manufacturer_hint': hint,
                    'description_snippet': snippet,
                    'oem_candidate': token,
                    'betrouwbaarheid': hit['confidence'],
                    'bron': hit['source'],
                    'bron_url': hit['url'],
                    'bewijs': hit['reason'] or hit['title'][:140]
                })

            if i % 10 == 0:
                print(f'Processed {i}/{len(rows)}')

    with open(OUTPUT_CSV, 'w', encoding='utf-8', newline='') as f:
        fieldnames = [
            'query_part',
            'manufacturer_hint',
            'description_snippet',
            'oem_candidate',
            'betrouwbaarheid',
            'bron',
            'bron_url',
            'bewijs',
        ]
        w = csv.DictWriter(f, fieldnames=fieldnames)
        w.writeheader()
        w.writerows(out)

    print('Done:', OUTPUT_CSV)
    print('Rows:', len(out), 'Misses:', misses, 'Hits:', len(out) - misses)


if __name__ == '__main__':
    main()
