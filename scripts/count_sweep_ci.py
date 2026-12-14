#!/usr/bin/env python3
"""Public-safe count sweep for the GitHub Action (SOP 15). No secrets, no member data: it only reads numbers.json
in this checkout and public pages of creatoraccessnetwork.com.

usage: count_sweep_ci.py <old_numbers.json> <new_numbers.json> [--out report.md] [--sleep 0.6]
Exit 0 always (the Action reports, it never blocks a deploy). Prints a markdown report listing every public page
where the OLD partner count or OLD savings display string still appears, so a person knows which Kajabi blocks to edit.
"""
import sys, re, json, time, urllib.request
SITE = 'https://www.creatoraccessnetwork.com'
URLS = ['/', '/discounts', '/networks', '/start', '/start-thank-you', '/setup-thank-you', '/newsletter-thank-you',
        '/branddeals-thank-you', '/vidsummit-deal', '/students', '/syracuse', '/reach', '/lifetime', '/setup', '/blog']
UA = 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120 Safari/537.36'


def fetch(url):
    req = urllib.request.Request(url + ('&' if '?' in url else '?') + 'cb=' + str(int(time.time())), headers={'User-Agent': UA})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read().decode('utf8', 'replace')


def patterns(count, display):
    c = str(count)
    pats = [r'\b%s partner', r'\b%s top', r'\b%s Creator', r'\bof %s\b', r'\b%s companies', r'\+ ?%s more', r'\bof our %s\b', r'cbCount[^>]*>%s<']
    rx = [re.compile(p % c, re.I) for p in pats]
    if display:
        rx.append(re.compile(re.escape(display)))
    return rx


def main(a):
    old, new = json.load(open(a[0])), json.load(open(a[1]))
    out = a[a.index('--out') + 1] if '--out' in a else None
    sleep = float(a[a.index('--sleep') + 1]) if '--sleep' in a else 0.6
    oc, nc = old.get('partner_count'), new.get('partner_count')
    od, nd = old.get('total_value'), new.get('total_value')
    lines = [f'# Count sweep: numbers.json changed', '', f'| | before | after |', '|---|---|---|',
             f'| partner_count | {oc} | {nc} |', f'| total_value | {od} | {nd} |', f'| updated | {old.get("updated")} | {new.get("updated")} |', '']
    if oc == nc and od == nd:
        lines.append('Count and display string unchanged; nothing on the site needs editing.')
    else:
        rx = patterns(oc, od if od != nd else None)
        total = 0
        for path in URLS:
            try:
                h = fetch(SITE + path)
            except Exception as e:
                lines.append(f'- `{path}`: fetch failed ({e})'); continue
            hits = []
            for r in rx:
                for m in r.finditer(h):
                    hits.append(re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', ' ', h[max(0, m.start() - 70):m.end() + 70])).strip())
            if hits:
                total += len(hits)
                lines.append(f'- `{path}`: **{len(hits)} stale spot(s)**')
                for x in hits[:6]: lines.append(f'    - ...{x}...')
            else:
                lines.append(f'- `{path}`: clean')
            time.sleep(sleep)
        lines += ['', f'**{total} occurrence(s) of the old count or savings string across {len(URLS)} pages.**',
                  'Dynamic spots (#cbCount, data-can-count, the /discounts browser count) fix themselves within about 10 minutes of the Pages deploy.',
                  'Static spots are edited by hand per SOP 15 (block ids in the surface map); co-brand checkouts, segment landers and blog posts are not fetched here.']
    rep = '\n'.join(lines)
    print(rep)
    if out: open(out, 'w').write(rep)


if __name__ == '__main__':
    main(sys.argv[1:])
