"""Seed search: play many matches with the same rules/AI and rank them by how well they
tell the story (entrance -> probing fire -> EMBER loses one -> 1v2 comeback -> decisive shot).
Usage: python search.py <first_seed> <count>
"""
import sys
import json
import multiprocessing as mp
from collections import Counter
import game
from arena import World

W = None


def play(seed):
    global W
    if W is None:
        W = World()
    g = game.Game(seed, W).run(post=1.0)
    deaths = [e for e in g.events if e['type'] == 'death']
    T0 = game.T_COMBAT
    info = dict(seed=seed, winner=g.winner, end=g.end_t, digest=g.digest(),
                deaths=[(round(e['t'] - T0, 2), e['victim'], e['killer'], e['weapon']) for e in deaths],
                hp=[round(m.hp, 1) for m in g.mechs],
                cnt=dict(Counter(e['type'] for e in g.events)))
    score = -1e9
    if g.winner == 0 and len(deaths) == 3 and g.mechs[deaths[0]['victim']].team == 0:
        t1, t2, t3 = (e['t'] - T0 for e in deaths)
        surv = [m for m in g.mechs if m.alive][0]
        # state of play when the first EMBER mech fell
        k = int(round(deaths[0]['t'] / game.DT))
        fr = g.frames[min(k, len(g.frames) - 1)]
        foe_hp = float(fr[2, 9] + fr[3, 9]) / (g.mechs[2].maxhp + g.mechs[3].maxhp)
        my_hp = float(fr[surv.id, 9]) / surv.maxhp
        score = 0.0
        score -= abs(t1 - 21.0) * 0.25                 # first kill ~21 s into the fight
        score -= abs(t3 - 47.0) * 0.25                 # match lasts ~47 s
        score -= max(0.0, 9.0 - (t2 - t1)) * 0.5       # room for the 1v2 phase
        score -= max(0.0, 7.0 - (t3 - t2)) * 0.5       # room for the final duel
        score -= max(0.0, (t3 - t2) - 15.0) * 0.3      # ...but not a slog
        score += 2.5 * (deaths[2]['weapon'] == 'charged') + 1.0 * (deaths[2]['weapon'] == 'lance')
        score += 2.0 * foe_hp                           # a real deficit to overcome
        score -= 3.0 * max(0.0, surv.hp / surv.maxhp - 0.45)   # win on a knife edge
        score += 0.6 * (deaths[1]['weapon'] != 'blast') + 0.5 * (surv.id == 0)
        c = info['cnt']
        score += 0.04 * min(c.get('dash', 0), 30) + 0.05 * min(c.get('jump', 0), 16) + 0.3 * min(c.get('tank_explode', 0), 3)
        info.update(t=(round(t1, 1), round(t2, 1), round(t3, 1)), foe_hp=round(foe_hp, 2), my_hp=round(my_hp, 2),
                    surv=surv.id, surv_hp=round(surv.hp / surv.maxhp, 2))
    info['score'] = round(score, 2)
    return info


if __name__ == '__main__':
    s0, n = int(sys.argv[1]), int(sys.argv[2])
    with mp.Pool(7) as pool:
        res = pool.map(play, range(s0, s0 + n), chunksize=4)
    ends = sorted(r['end'] - game.T_COMBAT for r in res if r['end'])
    first = sorted(r['deaths'][0][0] for r in res if r['deaths'])
    print('games', len(res), 'end-time quartiles', [round(ends[int(len(ends) * q)], 1) for q in (0.1, 0.25, 0.5, 0.75, 0.9)])
    print('first-death quartiles', [round(first[int(len(first) * q)], 1) for q in (0.1, 0.25, 0.5, 0.75, 0.9)])
    print('winner', Counter(r['winner'] for r in res), 'comebacks', sum(1 for r in res if r['score'] > -1e8))
    tot = Counter()
    for r in res:
        tot.update(r['cnt'])
    print('avg events', {k: round(v / len(res), 1) for k, v in tot.items()})
    print('kill weapons', Counter(d[3] for r in res for d in r['deaths']))
    res.sort(key=lambda r: -r['score'])
    for r in res[:25]:
        print(json.dumps({k: r[k] for k in ('seed', 'score', 't', 'foe_hp', 'my_hp', 'surv', 'surv_hp', 'deaths', 'digest') if k in r}))
    json.dump(res[:60], open('../build/search_top_%d.json' % s0, 'w'))
