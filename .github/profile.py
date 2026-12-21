"""Refresh only the marked regions, using public GitHub data."""
import json
import subprocess
import re
from pathlib import Path

query = """
query {
  user(login:"SultanMuqimi") {
    followers { totalCount }
    contributionsCollection {
      totalCommitContributions totalPullRequestContributions totalIssueContributions
    }
    pinnedItems(first:6, types:[REPOSITORY]) {
      nodes { ... on Repository { name url isPrivate description primaryLanguage { name } } }
    }
    repositories(first:40, privacy:PUBLIC, ownerAffiliations:[OWNER],
                 orderBy:{field:PUSHED_AT, direction:DESC}) {
      totalCount
      nodes { name url isPrivate isFork isArchived description primaryLanguage { name } }
    }
  }
}"""
result = subprocess.check_output(['gh','api','graphql','-f','query='+query])
user = json.loads(result)['data']['user']
file = Path('README.md')
doc = file.read_text()

def replace(key, body):
    global doc
    start, end = (f'<!-- {key}:{s} -->' for s in ('start','end'))
    if start in doc and end in doc:
        doc = doc.split(start)[0] + start + '\n' + body + '\n' + end + doc.split(end)[1]

def escape(value):
    return re.sub(r'([^\w ])', lambda m: '&#%d;' % ord(m.group()), ' '.join(value.split()))

repos = user['repositories']
items = []
seen = set()
for repo in user['pinnedItems']['nodes'] + repos['nodes']:
    name, url = repo['name'], repo['url']
    desc = repo['description'] or ''
    if (repo['isPrivate'] or repo.get('isFork') or repo.get('isArchived')
        or url in seen or name.lower() in ('sultanmuqimi','.github')
        or re.search(r'mvsx|qias[.]tech|mlops',name+' '+desc,re.I)):
        continue
    seen.add(url)
    lang = (repo['primaryLanguage'] or {}).get('name','')
    title = f'**[{name}]({url})**' + (' · '+escape(lang) if lang else '')
    items.append(title + ('  \n'+escape(desc[:137]+'…' if len(desc)>140 else desc) if desc else ''))
    if len(items) == 3:
        break
items.append('[All repositories ↗](https://github.com/SultanMuqimi?tab=repositories) · [Portfolio ↗](https://sultanbuilds.vercel.app/)')
replace('projects','\n\n'.join(items))
c = user['contributionsCollection']
replace('stats',f"""| Public repos | Followers | Commits | Pull requests | Issues opened |
| :---: | :---: | :---: | :---: | :---: |
| **{repos['totalCount']}** | **{user['followers']['totalCount']}** | **{c['totalCommitContributions']}** | **{c['totalPullRequestContributions']}** | **{c['totalIssueContributions']}** |

<sub>Commits, pull requests and issues cover the last 12 months.</sub>""")
if all(Path('assets',f).is_file() for f in ['snake.svg','night.svg']):
    replace('snake','''<picture>
  <source media="(prefers-color-scheme: dark)" srcset="./assets/night.svg">
  <img width="100%" alt="An amber snake tracing my GitHub contributions" src="./assets/snake.svg">
</picture>''')
file.write_text(doc)
