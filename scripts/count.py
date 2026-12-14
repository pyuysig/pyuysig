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


def aggregate():
    viewer = query('query { viewer { id login } }')['viewer']
    if viewer['login'] != 'pyuysig':
        raise ValueError
    repositories = pages('''query($cursor: String) {
      viewer {
        repositories(first:100, after:$cursor, ownerAffiliations:[OWNER], isFork:false) {
          pageInfo { hasNextPage endCursor }
          nodes { defaultBranchRef { target { ... on Commit { id } } } }
        }
      }
    }''', ('viewer', 'repositories'))
    seen = set()
    added = deleted = 0
    for repo in repositories:
        if repo['defaultBranchRef'] is None:
            continue
        head = repo['defaultBranchRef']['target']['id']
        changes = pages('''query($head:ID!, $user:ID!, $cursor:String) {
          node(id:$head) {
            ... on Commit {
              history(first:100, after:$cursor, author:{id:$user}) {
                pageInfo { hasNextPage endCursor }
                nodes { oid additions deletions parents(first:2) { totalCount } }
              }
            }
          }
        }''', ('node', 'history'), head=head, user=viewer['id'])
        for change in changes:
            if change['oid'] in seen:
                continue
            seen.add(change['oid'])
            if change['parents']['totalCount'] < 2:
                added += change['additions']
                deleted += change['deletions']
    totals = dict(commits=len(seen), additions=added, deletions=deleted)
    saved = json.loads(Path(__file__).with_name('totals.json').read_text())
    if any(totals[k] < saved[k] for k in totals):
        raise ValueError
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
