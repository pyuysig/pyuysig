from collections import Counter
from datetime import datetime, timedelta, timezone
import json
import os
from pathlib import Path
import subprocess
import time


def query(source, **values):
    args = ['gh', 'api', 'graphql', '-f', 'query=' + source]
    for key, value in values.items():
        args.extend(['-f', f'{key}={value}'])
    for delay in (0, 3, 12):
        time.sleep(delay)
        result = subprocess.run(args, capture_output=True, timeout=80)
        if result.returncode == 0:
            response = json.loads(result.stdout)
            if 'errors' not in response:
                return response['data']
    raise RuntimeError


def pages(source, path, **values):
    while True:
        page = query(source, **values)
        for key in path:
            page = page[key]
        yield from page['nodes']
        if not page['pageInfo']['hasNextPage']:
            break
        values['cursor'] = page['pageInfo']['endCursor']


def calendar(counts, today):
    first = today - timedelta(days=364)
    values = [counts[first + timedelta(days=i)] for i in range(365)]
    active = sorted(n for n in values if n)
    limits = [active[(len(active)-1)*i//4] for i in (1, 2, 3)] if active else []
    levels = ''.join(str(1 + sum(n > bound for bound in limits)) if n else '0' for n in values)
    return dict(end=today.isoformat(), total=sum(values), levels=levels)


def aggregate():
    viewer = query('query { viewer { id login } }')['viewer']
    if viewer['login'] != 'pyuysig':
        raise ValueError
    repositories = pages('''query($cursor: String) {
      viewer {
        repositories(first:100, after:$cursor, ownerAffiliations:[OWNER]) {
          pageInfo { hasNextPage endCursor }
          nodes { isFork defaultBranchRef { target { ... on Commit { id } } } }
        }
      }
    }''', ('viewer', 'repositories'))
    seen = set()
    zone = timezone(timedelta(hours=8))
    today = datetime.now(zone).date()
    daily = Counter()
    repos = added = deleted = 0
    for repo in repositories:
        repos += 1
        if repo['isFork'] or repo['defaultBranchRef'] is None:
            continue
        head = repo['defaultBranchRef']['target']['id']
        changes = pages('''query($head:ID!, $user:ID!, $cursor:String) {
          node(id:$head) {
            ... on Commit {
              history(first:100, after:$cursor, author:{id:$user}) {
                pageInfo { hasNextPage endCursor }
                nodes { oid committedDate additions deletions parents(first:2) { totalCount } }
              }
            }
          }
        }''', ('node', 'history'), head=head, user=viewer['id'])
        for change in changes:
            if change['oid'] in seen:
                continue
            seen.add(change['oid'])
            when = datetime.fromisoformat(change['committedDate'].replace('Z', '+00:00'))
            daily[when.astimezone(zone).date()] += 1
            if change['parents']['totalCount'] < 2:
                added += change['additions']
                deleted += change['deletions']
    totals = dict(commits=len(seen), additions=added, deletions=deleted)
    saved = json.loads(Path(__file__).with_name('totals.json').read_text())
    if any(totals[k] < saved[k] for k in totals):
        raise ValueError
    totals.update(repos=repos, activity=calendar(daily, today))
    return totals


if __name__ == '__main__':
    if os.environ.get('GITHUB_ACTIONS') and not os.environ.get('GH_TOKEN'):
        print('Using saved totals.')
    else:
        try:
            totals = aggregate()
            with open(os.environ['GITHUB_OUTPUT'], 'a', encoding='utf-8') as output:
                print('totals=' + json.dumps(totals), file=output)
        except Exception:
            raise SystemExit('Unable to verify complete totals. Check read access and retry.') from None
