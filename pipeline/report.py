"""Growth dashboard and reports (free, no LLM): reads what learn.py already collected and writes plain markdown into state/reports/.

  growth_log.md    one row per day: subscribers, views, videos, the 100K target for that day and the gap
  weekly.md        always the latest week: best and worst videos, views per genre, what to change (a new copy weekly_<date>.md every Monday)
  monthly_<YYYY-MM>.md   copy of the weekly report on the 1st of each month

Goal: 100,000 YouTube subscribers by 2027-12-31, starting from 10 on 2026-12-15 (compounding about 2.1x a month).
Never fabricates: every number comes from state/learning.json; a missing number is left out. Failures are non-fatal.
"""
import time, sys, datetime as dt
from common import STATE, jload, jsave, log
import learn

START, END, S0, S1 = dt.date(2026, 12, 15), dt.date(2027, 12, 31), 10, 100000
OUT = STATE / 'reports'


def target(d):
    days = (d - START).days
    return round(S0 * (S1 / S0) ** (max(0, days) / (END - START).days))


def fmt(n):
    return f'{int(n):,}'


def daily(L, today):
    ch = L.get('channel') or {}
    if not ch:
        return
    OUT.mkdir(parents=True, exist_ok=True)
    rows = jload(OUT / 'growth_log.json', []) or []
    rows = [r for r in rows if r['date'] != str(today)]
    rows.append({'date': str(today), 'subs': ch.get('subs', 0), 'views': ch.get('views', 0), 'videos': ch.get('videos', 0), 'target': target(today)})
    rows = rows[-400:]
    jsave(OUT / 'growth_log.json', rows)
    lines = ['# Growth log: road to 100,000 subscribers by 2027-12-31', '',
             'Target = 10 subscribers on 2026-12-15 growing about 2.1 times a month. Numbers come from the YouTube API each run.', '',
             '| Date | Subscribers | Target | Gap | Views | Videos |', '| --- | --- | --- | --- | --- | --- |']
    for r in reversed(rows[-120:]):
        lines.append(f"| {r['date']} | {fmt(r['subs'])} | {fmt(r['target'])} | {fmt(r['subs'] - r['target'])} | {fmt(r['views'])} | {r['videos']} |")
    (OUT / 'growth_log.md').write_text('\n'.join(lines) + '\n')


def weekly(L, today):
    vids = [dict(v, id=k) for k, v in (L.get('videos') or {}).items() if v.get('views') is not None and v.get('title')]
    if not vids:
        return None
    now = time.time()
    week = [v for v in vids if now - v.get('pub', 0) <= 7 * 86400] or [v for v in vids if now - v.get('pub', 0) <= 14 * 86400] or vids[:10]
    ch = L.get('channel') or {}
    hist = L.get('subs_history') or []
    old = [h for h in hist if now - h['t'] >= 7 * 86400]
    gained = (ch.get('subs', 0) - old[-1]['subs']) if old else None
    by = {}
    for v in vids:
        by.setdefault(learn.genre_of(v['title']), []).append(v)
    gen = sorted(((g, sum(v.get('views', 0) for v in vs) / len(vs), len(vs)) for g, vs in by.items()), key=lambda x: -x[1])
    best = sorted(week, key=lambda v: -v.get('views', 0))[:5]
    worst = sorted(week, key=lambda v: v.get('views', 0))[:3]
    tgt = target(today)
    L1 = [f'# Weekly report, week ending {today}', '',
          f"Subscribers {fmt(ch.get('subs', 0))} against a target of {fmt(tgt)} today ({fmt(ch.get('subs', 0) - tgt)}). Views {fmt(ch.get('views', 0))}, videos {ch.get('videos', 0)}."
          + (f' Subscribers gained in 7 days: {gained}.' if gained is not None else ''), '',
          '## Best videos this week', '', '| Views | Views per day | Retention % | Title |', '| --- | --- | --- | --- |']
    for v in best:
        L1.append(f"| {fmt(v.get('views', 0))} | {v.get('vpd', 0):.0f} | {round(v['ret_pct'], 1) if v.get('ret_pct') else ''} | {v['title']} |")
    L1 += ['', '## Weakest videos this week', '']
    L1 += [f"- {fmt(v.get('views', 0))} views: {v['title']}" for v in worst]
    L1 += ['', '## Average views per video by genre (all tracked videos)', '', '| Genre | Average views | Videos |', '| --- | --- | --- |']
    L1 += [f'| {g} | {fmt(a)} | {n} |' for g, a, n in gen]
    L1 += ['', '## Self-review: what changes next week', '']
    if gen:
        L1.append(f'- Lean toward "{gen[0][0]}" (average {fmt(gen[0][1])} views); trim "{gen[-1][0]}" unless its newest videos improve.')
    if gained is not None and gained < max(1, (tgt - (ch.get('subs', 0) - gained)) * 0.5):
        L1.append('- Subscriber growth is below the target path: change the format (hook, topic mix, closing question), not the number of videos.')
    ret = [v for v in week if v.get('ret_pct')]
    if ret:
        w = min(ret, key=lambda v: v['ret_pct'])
        L1.append(f"- Lowest retention: {w['ret_pct']}% on \"{w['title']}\": study its first 3 seconds.")
    return '\n'.join(L1) + '\n'


def main():
    L = jload(STATE / 'learning.json', {}) or {}
    today = dt.datetime.now(dt.timezone.utc).date()
    daily(L, today)
    w = weekly(L, today)
    if w:
        OUT.mkdir(parents=True, exist_ok=True)
        (OUT / 'weekly.md').write_text(w)
        if today.weekday() == 0:
            (OUT / f'weekly_{today}.md').write_text(w)
        if today.day == 1:
            (OUT / f'monthly_{today:%Y-%m}.md').write_text(w)
    log('growth reports written to state/reports')


if __name__ == '__main__':
    try:
        main()
    except Exception as e:
        log('report skipped:', repr(e)[:160])
    sys.exit(0)
