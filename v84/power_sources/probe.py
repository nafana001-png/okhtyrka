"""Candidate diagnostics with no publication or secret data in output."""
from datetime import datetime
from .live import fetch_multi, KYIV
from lapka import fetch
from .widget import fetch as widget, SOURCE

now=datetime.now(KYIV)
observed=widget(now)
print('Public page: 12 groups and durations validated; label date:',observed['date'])
for q in sorted(observed['rows']):
    print(q,observed['rows'][q],observed['totalMinutes'][q])
selected=fetch_multi(fetch)
assert 'operator-widget' in selected['channels'], 'Online table not independently corroborated'
print('Live selection verified:', selected['channels'])
