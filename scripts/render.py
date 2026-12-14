from calendar import month_abbr, monthrange
from datetime import date, datetime, timedelta, timezone
from html import escape
import json
import os
from pathlib import Path
import re
from urllib.request import Request, urlopen
import subprocess

ROOT = Path(__file__).resolve().parents[1]
USER = 'pyuysig'
VULNERABILITY_TOTAL = '100+'
API = f'https://api.github.com/users/{USER}'
BG, TEXT, DIM, KEY, VALUE, CORAL = '#161b22', '#c9d1d9', '#647487', '#ff7900', '#a5d6ff', '#e17d59'
FONT = "ui-monospace,'SFMono-Regular',Menlo,Consolas,'Liberation Mono','Courier New',monospace"


def fetch(url):
    request = Request(url, headers={'User-Agent': f'{USER}-profile-readme', 'Accept-Language': 'en'})
    with urlopen(request, timeout=25) as response:
        return response.read().decode('utf-8')


def public_stats():
    if os.getenv('GITHUB_ACTIONS'):
        data = subprocess.check_output(['gh', 'api', f'users/{USER}', '--jq', '{created_at,followers}'])
        return json.loads(data)
    return json.loads(fetch(API))


def activity_days(stats):
    graph = stats['activity']
    if set(graph) != {'end', 'total', 'levels'} or not re.fullmatch('[0-4]{365}', graph['levels']):
        raise ValueError('Invalid activity snapshot')
    if type(graph['total']) is not int or not 0 <= graph['total'] <= stats['commits']:
        raise ValueError('Invalid commit count')
    first = date.fromisoformat(graph['end']) - timedelta(days=364)
    return {first + timedelta(days=i): int(level) for i, level in enumerate(graph['levels'])}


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
        items = [portrait(14, 93, 382)]
    right = width - 17
    cw = size * .605

    def heading(label):
        nonlocal y
        items.append(text(left, y, label, KEY, size, 'font-weight="bold"'))
        items.append(f'<path d="M{left+(len(label)+1)*cw:g} {y-size*.32:g}H{right}" stroke="{TEXT}" stroke-width="1.4"/>')
        y += step

    def field(label, value, x=left, edge=right):
        items.append(text(x, y, label, KEY, size))
        items.append(text(x + len(label)*cw, y, ':', TEXT, size))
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

    heading(f"ryx2zvn0@{USER}")
    row('OS', 'Windows, Linux, Android')
    row('Uptime', uptime(start, today))
    row('Host', 'github.com/pyuysig')
    row('Kernel', 'Security Researcher & Developer')
    row('Vulnerabilities Discovered', VULNERABILITY_TOTAL)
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
    row('Email', 'yu4ys@outlook.com')
    row('Repos', stats['repos'])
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
    items.append('<style>@keyframes blink{0%{opacity:1}50%,100%{opacity:0}}'
                 '@media(prefers-reduced-motion:no-preference){.cursor{animation:blink 1.06s steps(1,end) infinite}}</style>')
    items.append(f'<rect class="cursor" x="{left+2*cw:g}" y="{y-size*.84:g}" width="{cw:g}" height="{size:g}" fill="{VALUE}"/>')
    return svg(width, round(y+22), f"{USER} · {VULNERABILITY_TOTAL} vulnerabilities discovered · Security Researcher & Developer", '\n'.join(items))


def chase(x, y, pitch, columns, mobile, tiles, empty):
    rows = 14 if mobile else 7
    scale = pitch / 12
    points = []
    for row in range(rows):
        start, end = (0, columns - 1) if row % 2 == 0 else (columns - 1, 0)
        line = y + (row % 7) * pitch + (row // 7) * 134
        points.extend(((x + start*pitch, line, 0 if start == 0 else 180),
                       (x + end*pitch, line, 90)))
    last_x, last_y, _ = points[-1]
    direction = -1 if mobile else 1
    points.insert(0, (x-13*pitch, y, 0))
    points[-1] = (last_x, last_y, 180 if mobile else 0)
    points.append((last_x+direction*14*pitch, last_y, 0))
    length = sum(abs(b[0]-a[0])+abs(b[1]-a[1]) for a,b in zip(points, points[1:]))
    position, facing, arrivals = [], [], {}
    distance = 0
    px, py, _ = points[0]
    for i, (xx, yy, angle) in enumerate(points):
        distance += abs(xx-px) + abs(yy-py)
        if i % 2 == 1 and i <= 2*rows:
            row = i // 2
            for col in range(columns):
                steps = col if row % 2 == 0 else columns-1-col
                arrivals[row, col] = (distance + steps*pitch) / length
        t = f'{100*distance/length:.4f}%'
        position.append(f'{t}{{transform:translate({xx:.2f}px,{yy:.2f}px)}}')
        facing.append(f'{t}{{transform:rotate({angle}deg)}}')
        px, py = xx, yy
    duration = length/pitch * .083
    css = [
        '@keyframes route {' + ''.join(position) + '}',
        '@keyframes turn {' + ''.join(facing) + '}',
        '@keyframes swap {0%{opacity:1}50%,100%{opacity:0}}',
        '.frame2{opacity:0}',
        *[f'@keyframes {name}{{{arrivals[cell]*100:.4f}%,100%{{fill:{empty}}}}}' for cell, name in tiles.items()],
        '@media(prefers-reduced-motion:reduce){.runner{display:none}}',
        '@media(prefers-reduced-motion:no-preference){',
        f'.lit{{animation:var(--hit) {duration:.4f}s step-end infinite}}',
        f'.runner{{animation:route {duration:.4f}s linear infinite backwards}}',
        f'.head{{animation:turn {duration:.4f}s steps(1,end) infinite}}',
        '.frame1,.frame2{animation:swap .30s steps(1,end) infinite}',
        '.frame2{animation-delay:-.15s}',
        '}'
    ]
    clip = ''.join(f'<rect x="{x-pitch/2:g}" y="{y+i*134-pitch/2:g}" width="{columns*pitch:g}" height="{7*pitch:g}"/>'
                   for i in range(2 if mobile else 1))
    out = ['<style>'+''.join(css)+'</style>', f'<clipPath id="grid">{clip}</clipPath>', '<g clip-path="url(#grid)">']
    for i in range(4):
        lag = (0, 5, 8, 11)[i]
        out.append(f'<g class="runner" style="animation-delay:{lag*.083:.4f}s">')
        if i == 0:
            out.append(f'<g class="head"><g transform="scale({scale:g})" fill="{KEY}">'
                       '<path class="frame1" d="M-3-6H3V-5H5V-4H6V-3H3V-2H1V-1H-1V1H1V2H3V3H6V4H5V5H3V6H-3V5H-5V3H-6V-3H-5V-5H-3Z"/>'
                       '<path class="frame2" d="M-3-6H3V-5H5V-3H6V3H5V5H3V6H-3V5H-5V3H-6V-3H-5V-5H-3Z"/>'
                       '</g></g>')
        else:
            a, b = ('frame1', 'frame2') if i%2 else ('frame2', 'frame1')
            out.append(f'<g transform="scale({scale:g})" fill="{CORAL}">'
                       '<path d="M-6-5H6V3H-6Z"/>'
                       f'<path class="{a}" d="M-8-1h2v2h-2zM6-1h2v2H6zM-6 3h2v3h-2zM-3 3h2v1h-2zM1 3h2v1H1zM4 3h2v3H4z"/>'
                       f'<path class="{b}" d="M-8-3h2v2h-2zM6-3h2v2H6zM-6 3h2v1h-2zM-3 3h2v3h-2zM1 3h2v3H1zM4 3h2v1H4z"/>'
                       f'<path fill="{BG}" d="M-5-3h2v1.5h-2zM3-3h2v1.5H3z"/></g>')
        out.append('</g>')
    return '\n'.join(out) + '</g>'


def activity(days, total, mobile):
    title = f"{total:,} commit{'' if total == 1 else 's'} in the last year"
    colors = ['#282d34', '#4c5259', '#70767e', '#979ea6', '#c8d1d9']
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
    tiles = {}
    def block(x, y, level, cell=None):
        animation = ''
        if cell is not None and level:
            name = f'eat{len(tiles)}'
            tiles[cell] = name
            animation = f' class="lit" style="--hit:{name}"'
        return f'<rect x="{x:.2f}" y="{y:.2f}" width="{side:.2f}" height="{side:.2f}" rx="2.5" fill="{colors[level]}"{animation}/>'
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
            out.append(block(x, origin+row*pitch, level, (panel*7+row, col)))
    legend = width-53-5*pitch
    out.append(text(legend-37, height-15, 'Less', '#8090a3', 11.5))
    for n in range(5):
        out.append(block(legend+n*pitch, height-19-side/2, n))
    out.append(text(width-47, height-15, 'More', '#8090a3', 11.5))
    out.append(chase(left+side/2, top+side/2, pitch, cols, mobile, tiles, colors[0]))
    return svg(width, height, title, '\n'.join(out))


def main():
    profile = public_stats()
    path = ROOT / 'scripts/totals.json'
    stats = json.loads(os.environ.get('TOTALS') or path.read_text())
    fields = {'commits', 'additions', 'deletions', 'repos'}
    if set(stats) != fields | {'activity'} or any(type(stats[k]) is not int or stats[k] < 0 for k in fields):
        raise ValueError('Invalid totals')
    days = activity_days(stats)
    total = stats['activity']['total']
    path.write_text(json.dumps(stats, indent=2)+'\n')
    today = datetime.now(timezone(timedelta(hours=8))).date()
    for mobile in (False, True):
        suffix = '-mobile' if mobile else ''
        for name, data in [
            ('terminal', terminal(profile, stats, today, mobile)),
            ('contributions', activity(days, total, mobile)),
        ]:
            (ROOT/'assets'/f'{name}{suffix}.svg').write_text(data, encoding='utf-8')


if __name__ == '__main__':
    main()
