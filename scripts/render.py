from calendar import month_abbr, monthrange
from datetime import date, datetime, timezone
from html import escape
from html.parser import HTMLParser
import json
import os
from pathlib import Path
import re
from urllib.request import Request, urlopen
import subprocess

ROOT = Path(__file__).resolve().parents[1]
USER = 'pyuysig'
CVE_TOTAL = '100+'
API = f'https://api.github.com/users/{USER}'
BG, TEXT, DIM, KEY, VALUE, CORAL = '#161b22', '#c9d1d9', '#647487', '#ff7900', '#a5d6ff', '#e17d59'
FONT = "ui-monospace,'SFMono-Regular',Menlo,Consolas,'Liberation Mono','Courier New',monospace"


def fetch(url):
    request = Request(url, headers={'User-Agent': f'{USER}-profile-readme', 'Accept-Language': 'en'})
    with urlopen(request, timeout=25) as response:
        return response.read().decode('utf-8')


class Calendar(HTMLParser):
    def __init__(self):
        super().__init__()
        self.days = {}

    def handle_starttag(self, tag, attrs):
        fields = dict(attrs)
        if tag == 'td' and 'data-date' in fields:
            self.days[date.fromisoformat(fields['data-date'])] = int(fields['data-level'])


def public_stats():
    if os.getenv('GITHUB_ACTIONS'):
        data = subprocess.check_output(['gh', 'api', f'users/{USER}', '--jq', '{created_at,followers,public_repos}'])
        profile = json.loads(data)
    else:
        profile = json.loads(fetch(API))
    source = fetch(f'https://github.com/users/{USER}/contributions')
    calendar = Calendar()
    calendar.feed(source)
    total = re.search(r'([\d,]+)\s+contributions?\s+in the last year', source)
    if not total or not 350 <= len(calendar.days) <= 371:
        raise ValueError('Incomplete public contribution calendar')
    return profile, calendar.days, total[1]


def uptime(start, end):
    months = (end.year - start.year) * 12 + end.month - start.month - (end.day < start.day)
    year, month = divmod(start.month - 1 + months, 12)
    year += start.year
    anchor = date(year, month + 1, min(start.day, monthrange(year, month + 1)[1]))
    def unit(n, name):
        return f"{n} {name}{'' if n == 1 else 's'}"
    return ', '.join([unit(months // 12, 'year'), unit(months % 12, 'month'), unit((end - anchor).days, 'day')])


def svg(width, height, title, content):
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" width="{width}" height="{height}" role="img">
<title>{escape(title)}</title>
<rect width="100%" height="100%" rx="14" fill="{BG}"/>
<g font-family="{FONT}" font-variant-ligatures="none">
{content}
</g>
</svg>
'''


def text(x, y, value, color=TEXT, size=16, extra=''):
    return f'<text x="{x:g}" y="{y:g}" fill="{color}" font-size="{size}" {extra}>{escape(str(value))}</text>'


def portrait(x, y, width):
    lines = (ROOT / 'scripts/portrait.txt').read_text().splitlines()
    column = width / max(map(len, lines))
    rows = []
    for n, line in enumerate(lines):
        line = line.replace(' ', '\u00a0')
        row = ''.join(f'<tspan fill="#df794e">{part}</tspan>' if part[0] in '.:+' else part
                      for part in re.findall(r'[.:+]+|[^.:+]+', line))
        rows.append(f'<text x="0" y="{(n+0.8)*width/len(lines):.2f}" textLength="{len(line)*column:.2f}" lengthAdjust="spacingAndGlyphs">{row}</text>')
    return f'<g transform="translate({x} {y})" font-size="{column/0.602:.3f}" fill="{TEXT}" xml:space="preserve">' + '\n'.join(rows) + '</g>'


def terminal(profile, stats, today, mobile):
    start = date.fromisoformat(profile['created_at'][:10])
    if mobile:
        width, left, y, size, step = 440, 16, 215, 14.5, 20
        items = [portrait(135, 15, 170)]
    else:
        width, left, y, size, step = 960, 416, 30, 15.2, 19.2
        items = [portrait(14, 108, 382)]
    right = width - 17
    cw = size * .605

    def heading(label, first=False):
        nonlocal y
        if not first:
            label = '─ ' + label
        style = 'font-weight="bold"' if first else ''
        items.append(text(left, y, label, KEY if first else TEXT, size, style))
        items.append(f'<path d="M{left+(len(label)+1)*cw:g} {y-size*.32:g}H{right}" stroke="{TEXT}" stroke-width="1.4"/>')
        y += step

    def field(label, value, x=left, edge=right):
        items.append(text(x, y, label, KEY, size))
        items.append(text(x + len(label)*cw, y, ':', TEXT, size))
        if label == 'CVEs':
            items.append(text(edge, y, value, '#56d364', size+2, 'text-anchor="end" font-weight="bold"'))
        else:
            items.append(text(edge, y, value, VALUE, size, 'text-anchor="end"'))
        a = x + (len(label)+2.3)*cw
        b = edge - (len(str(value))+1.2)*cw
        if b > a:
            items.append(f'<path d="M{a:g} {y-1.4:g}H{b:g}" stroke="{DIM}" stroke-width="2.8" stroke-dasharray="2.8 {cw-2.8:g}"/>')

    def row(label='', value='', second=None):
        nonlocal y
        items.append(text(left, y, '.', DIM, size, 'font-weight="bold"'))
        if label:
            if second:
                mid = (left + right) / 2
                field(label, value, left + 2*cw, mid - 1.6*cw)
                items.append(text(mid, y, '|', TEXT, size, 'text-anchor="middle"'))
                field(*second, mid + 1.6*cw, right)
            else:
                field(label, value, left + 2*cw)
        y += step

    heading(f"ryx2zvn0@{USER}", True)
    row('OS', 'macOS')
    row('Uptime', uptime(start, today))
    row('Host', 'github.com/pyuysig')
    row('Kernel', 'Security Researcher & Developer')
    row('CVEs', CVE_TOTAL)
    row()
    row('Programming' if mobile else 'Languages.Programming', 'TypeScript, Go, Python, C++')
    row('Web & Data' if mobile else 'Languages.Computer', 'HTML, CSS, SQL, YAML, GraphQL')
    row()
    row('Focus.Code', 'Secure Code Review')
    row('Focus.Research', 'Vulnerability Discovery')
    row('Focus.AI', 'LLM Agent Security')
    row('Focus.Defense', 'Cyber Deception & Honeypots')
    row('Focus.Threats', 'Malware Analysis')
    row('Focus.Testing', 'Penetration Testing')
    row('Focus.Ops', 'Red & Blue Team Exercises')
    row()
    row('Dev.AI', 'AI Agents & Automation')
    row('Dev.Tools', 'Open Source Security Tools')
    row('Dev.OffSec', 'Malware Dev & AV Evasion' if mobile else 'Malware Development & AV Evasion')
    row()
    heading('Contact')
    row('Email', 'yu4ys@outlook.com')
    row()
    row('Repos', profile['public_repos'])
    row('Commits', f"{stats['commits']:,}", ('Followers', f"{profile['followers']:,}"))
    added, deleted = stats['additions'], stats['deletions']
    net = f'{added-deleted:,}'
    delta = f'({added:,}++, {deleted:,}--)'
    if mobile or len(net+delta) > 36:
        row('Lines of Code', net)
        row()
        y -= step
        prefix = ''
    else:
        field('Lines of Code', '', left+2*cw, right-(len(net+delta)+1)*cw)
        items.append(text(left, y, '.', DIM, size))
        prefix = net+' '
    items.append(f'<text x="{right}" y="{y:g}" text-anchor="end" font-size="{size}" fill="{TEXT}">'
                 f'<tspan fill="{VALUE}">{prefix}</tspan>(<tspan fill="#39c45a">{added:,}++</tspan>, '
                 f'<tspan fill="#ff6057">{deleted:,}--</tspan>)</text>')
    y += step
    y += step * .85
    items.append(text(left, y, '>', KEY, size, 'font-weight="bold"'))
    items.append(f'<rect x="{left+2*cw:g}" y="{y-2:g}" width="{cw:g}" height="2.5" fill="{KEY}"/>')
    return svg(width, round(y+22), f"{USER} · {CVE_TOTAL} CVEs · Security Researcher & Developer", '\n'.join(items))


def convoy(x, y, pitch, columns):
    travel = round((columns - 1) * pitch, 2)
    size = pitch / 10.5
    sprites = [
        ['  #     #  ', '   #   #   ', '  #######  ', ' ##..#..## ', '###..#..###', '# ####### #', '  #     #  ', ' ##     ## '],
        ['   #####   ', '  #######  ', ' ##..#..## ', '###..#..###', ' ######### ', ' ## ### ## ', ' #       # ', '  ##   ##  '],
        ['     #     ', '     #     ', '  #######  ', ' ##..#..## ', '###..#..###', ' ######### ', '   #   #   ', '  ##   ##  '],
        ['    ###      ', '     ###     ', '   #######   ', ' # ####oo### ', '########o####', ' # ######### ', '   #######   ', '     ###     ', '    ###      '],
    ]
    out = [f'''<style>
@keyframes flight {{from {{transform:translateX(-12px)}} to {{transform:translateX({travel + pitch*11:g}px)}}}}
@media (prefers-reduced-motion:no-preference) {{.flight {{animation:flight 17s steps({columns * 4 + 44}) -8.5s infinite}}}}
</style>
<clipPath id="strip"><rect x="{x-pitch/2:g}" y="{y-pitch:g}" width="{columns*pitch:g}" height="{pitch*2:g}"/></clipPath>
<g clip-path="url(#strip)"><g transform="translate({x:g} {y:g})"><g class="flight" style="transform:translateX({(columns+9)*pitch/2:g}px)">''']
    for i, rows in enumerate(sprites):
        dx = (i-3)*3*pitch
        out.append(f'<g transform="translate({dx:g},0) scale({size:g}) translate({-len(rows[0])/2:g},{-len(rows)/2:g})">')
        for letter, color in [('#', KEY if i==3 else CORAL), ('o', VALUE), ('.', BG)]:
            path = ''.join(f'M{m.start()} {r}h{len(m[0])}v1h-{len(m[0])}Z'
                           for r, row in enumerate(rows) for m in re.finditer(re.escape(letter)+'+', row))
            if path:
                out.append(f'<path fill="{color}" d="{path}"/>')
        out.append('</g>')
    return '\n'.join(out) + '</g></g></g>'


def activity(days, total, mobile):
    title = f"{total} contribution{'' if total == '1' else 's'} in the last year"
    colors = ['#292f37', '#4d535c', '#737b85', '#9da6b0', TEXT]
    first = min(days)
    offset = (first.weekday()+1) % 7
    def cell(d):
        return divmod((d-first).days+offset, 7)
    weeks = cell(max(days))[0]+1
    width, height = (420, 326) if mobile else (960, 212)
    cols = (weeks+1)//2 if mobile else weeks
    left = 42 if mobile else 50
    pitch = (width-left-12)/cols
    side = pitch-3.3
    top = 56 if mobile else 59
    out = [text(15, 27, title, TEXT, 14)]
    def block(x, y, level):
        return f'<rect x="{x:.2f}" y="{y:.2f}" width="{side:.2f}" height="{side:.2f}" rx="2.5" fill="{colors[level]}"/>'
    for panel in range(2 if mobile else 1):
        origin = top+panel*134
        for i, day in [(1, 'Mon'), (3, 'Wed'), (5, 'Fri')]:
            out.append(text(13, origin+pitch*i+side*.84, day, '#8090a3', 11.5))
        last_label = -3
        last_month = None
        for day, level in sorted(days.items()):
            col, row = cell(day)
            if col//cols != panel:
                continue
            col %= cols
            x = left+col*pitch
            if day.month != last_month:
                if col-last_label >= 2 and col <= cols-2 and (col != 0 or day.day <= 21):
                    out.append(text(x, origin-8, month_abbr[day.month], '#8090a3', 11.5))
                    last_label = col
                last_month = day.month
            out.append(block(x, origin+row*pitch, level))
    legend = width-53-5*pitch
    out.append(text(legend-37, height-15, 'Less', '#8090a3', 11.5))
    for n in range(5):
        out.append(block(legend+n*pitch, height-19-side/2, n))
    out.append(text(width-47, height-15, 'More', '#8090a3', 11.5))
    active_rows = {cell(day)[1] for day, level in days.items() if level}
    lane = next((i for i in [3, 4, 2, 5, 1, 6, 0] if i not in active_rows), 3)
    out.append(convoy(left+side/2, top+pitch*lane+side/2, pitch, cols))
    return svg(width, height, title, '\n'.join(out))


def main():
    profile, days, total = public_stats()
    path = ROOT / 'scripts/totals.json'
    stats = json.loads(os.environ.get('TOTALS') or path.read_text())
    if set(stats) != {'commits', 'additions', 'deletions'} or any(type(n) is not int or n < 0 for n in stats.values()):
        raise ValueError('Invalid totals')
    path.write_text(json.dumps(stats, indent=2)+'\n')
    today = datetime.now(timezone.utc).date()
    for mobile in (False, True):
        suffix = '-mobile' if mobile else ''
        for name, data in [
            ('terminal', terminal(profile, stats, today, mobile)),
            ('contributions', activity(days, total, mobile)),
        ]:
            (ROOT/'assets'/f'{name}{suffix}.svg').write_text(data, encoding='utf-8')


if __name__ == '__main__':
    main()
