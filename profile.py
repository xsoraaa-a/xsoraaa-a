"""Render a contribution calendar from GitHub's public GraphQL response."""
import json
import sys
from collections import Counter
from itertools import groupby
from pathlib import Path
from html import escape

user = json.load(sys.stdin)['data']['user']
calendar = user['contributionsCollection']['contributionCalendar']
weeks = [w['contributionDays'] for w in calendar['weeks']]
counts = [d['contributionCount'] for week in weeks for d in week]
active = [n > 0 for n in counts]
runs = [len(list(group)) for yes, group in groupby(active) if yes]
current = 0
for yes in reversed(active if active[-1] else active[:-1]):
    if not yes:
        break
    current += 1
repos = user['repositories']
languages = Counter(r['primaryLanguage']['name'] for r in repos['nodes'] if r['primaryLanguage'])
svg = ['''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 960 320" width="960" height="320">
<rect width="960" height="320" rx="16" fill="#0e1931"/>
<style>text{font:18px sans-serif;fill:#b5c9ee}.value{font:bold 34px monospace;fill:#66e1ff}
@media(prefers-reduced-motion:reduce){.snake{display:none}}</style>''']
for i, (label, value) in enumerate([
        ('Contributions', calendar['totalContributions']), ('Current streak', f'{current}d'),
        ('Best in period', f'{max(runs, default=0)}d'), ('Public non-forks', repos['totalCount'])]):
    x = 32 + i * 232
    svg.append(f'<text x="{x}" y="37">{label}</text><text class="value" x="{x}" y="78">{value}</text>')
top = '   ·   '.join(escape(name) for name, _ in languages.most_common(4))
if top:
    svg.append(f'<text x="32" y="115">Primary languages · public repos only   /   {top}</text>')
points = []
peak = max(1, max(counts))
for row in range(7):
    for col in (range(len(weeks)) if row % 2 == 0 else reversed(range(len(weeks)))):
        if row >= len(weeks[col]):
            continue
        n = weeks[col][row]['contributionCount']
        color = ['#223354', '#474eaa', '#7063eb', '#369fe4', '#5eeafa'][0 if not n else 1 + int(3*(n/peak)**0.5)]
        x, y = 32 + col * 17, 141 + row * 17
        svg.append(f'<rect x="{x}" y="{y}" width="14" height="14" rx="3" fill="{color}"/>')
        points.append(f'{x+7},{y+7}')
path = 'M' + ' L'.join(points)
svg.append('<g class="snake">')
for i in reversed(range(7)):
    svg.append(f'<circle r="{7-i*0.55}" fill="#f8fcff" opacity="{1-i*0.1:.1f}"><animateMotion dur="32s" begin="{-1+i*0.086:.3f}s" repeatCount="indefinite" path="{path}"/></circle>')
svg.append(f'</g><text x="32" y="294">{weeks[0][0]["date"]}  —  {weeks[-1][-1]["date"]}</text></svg>')
Path('assets/activity.svg').write_text('\n'.join(svg))
readme = Path('README.md')
start, end = '<!-- activity:start -->', '<!-- activity:end -->'
prefix, marker, rest = readme.read_text().partition(start)
_, closing, suffix = rest.partition(end)
if not marker or not closing:
    raise ValueError('Activity markers missing')
card = '![GitHub contributions, streaks and languages](./assets/activity.svg)'
readme.write_text(f'{prefix}{start}\n{card}\n{end}{suffix}')
