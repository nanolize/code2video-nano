import sys, math, numpy as np
import game as G
from arena import World
w = World()
for seed in [int(s) for s in sys.argv[1:]]:
    g = G.Game(seed, w).run()
    F = np.stack(g.frames)
    T0 = G.T_COMBAT
    print('=== seed', seed, 'digest', g.digest(), 'end', round(g.end_t - T0, 2))
    for e in g.events:
        if e['type'] in ('death', 'last_stand', 'tank_explode', 'overheat', 'shield_break', 'match_end'):
            print('  %6.2f %-12s %s' % (e['t'] - T0, e['type'], {k: (v if not isinstance(v, tuple) else tuple(round(x, 1) for x in v)) for k, v in e.items() if k not in ('t', 'type')}))
    print('  t    ' + '  '.join('%-18s' % G.ROSTER[i][3] for i in range(4)))
    for t in np.arange(0, g.end_t - T0 + 0.01, 3.0):
        k = int((t + T0) / G.DT)
        print('  %4.0f ' % t + '  '.join('hp%3.0f sh%2.0f ht%3.0f %s' % (F[k, i, 9], F[k, i, 10], F[k, i, 11], G.MODES[int(F[k, i, 22])][:3]) for i in range(4)))
    last = [e for e in g.events if e['type'] == 'death'][-1]
    fires = [e for e in g.events if e['type'] == 'fire' and e['weapon'] == 'charged']
    for f in fires:
        print('  charged fire t=%.2f by %d' % (f['t'] - T0, f['mech']))
    k = int(last['t'] / G.DT)
    kl, v = last['killer'], last['victim']
    print('  final kill dist %.1f' % math.hypot(F[k, kl, 0] - F[k, v, 0], F[k, kl, 2] - F[k, v, 2]), 'killer pos', F[k, kl, :3].round(1), 'victim pos', F[k, v, :3].round(1), 'victim y-vel', F[k, v, 4].round(1))
    from collections import Counter
    c = Counter((e['type'], e.get('mech', e.get('victim'))) for e in g.events if e['type'] in ('dash', 'jump'))
    print('  ', dict(c))
