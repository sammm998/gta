"""Utryckningsfordon: ambulans (av skåpbilen) och brandbil (av lastbilen). Egna märken, inga verkliga emblem."""
import numpy as np; from car import *; import car_list as L
from car_list import rbox, tube, text, badge, plate, wipers, cabin, seat, rot, MARK
SIDE = lambda s: rot('y', s * np.pi / 2 * -1)
def bar(y, z, w=1.24, d=.30, h=.09):
    """Blåljusramp tvärs över taket."""
    return [rbox((0, y + .018, z), (w, .035, d), .014, 'trim', 1)] + [rbox((s * w * .265, y + .035 + h / 2, z), (w * .45, h, d * .9), .035, 'bar', 3) for s in (1, -1)] + [rbox((0, y + .035 + h / 2, z), (w * .08, h * .95, d * .86), .02, 'white', 1)]
def ambulans():
    S = L.skap(); o = S['one']; S.update(label='Brask Medic', kind='skap', price=0, mass=3350, power=205); S['two'] = dict(f=lambda M: np.abs(M.P[:, 1] - 1.06) - .115)
    def one(S, sx):
        c = S['c']; roof = lambda z: float(c['yc'](z)); q = o(S, sx) + bar(roof(.62) - .012, .62, 1.36) + bar(roof(-2.72) - .012, -2.72, 1.36, .20)
        for s in (1, -1): # vita och bernstensfärgade lampor högt på sidan, text, dörrhandtag och steg
            q += [rbox((s * (sx(z, 2.38) + .004), 2.38, z), (.03, .10, .26), .012, 'bar' if i % 2 == 0 else 'white', 2) for i, z in enumerate((-.35, -1.4, -2.5))]
            q += [text(s * (sx(-1.5, 1.72) + .012), 1.74, -1.42, 1.95, .27, 26, SIDE(s)), rbox((s * .97, .37, .95), (.16, .05, .80), .015, 'chrome', 1)]
        q += [text(0, 2.38, S['rear'] - .012, 1.3, .17, 26), rbox((0, .40, S['rear'] + .02), (1.7, .07, .24), .02, 'chrome', 1), rbox((0, roof(-1.1) + .06, -1.1), (.72, .14, .62), .05, 'white', 2)] # taklucka och fläkt
        return q
    S['one'] = one; return S
def brandbil():
    S = L.lastbil(); S.update(label='Brask Engine', price=0, mass=13800, power=330, top=3.28, eye=[.50, 2.02, 2.05])
    def side(s):
        X = s * 1.215; q = []
        for z0, z1, y0, y1 in ((-.62, -1.86, .62, 2.30), (-1.94, -3.26, 1.28, 2.30), (-3.34, -4.60, .62, 2.30)): # jalusier av aluminium framför skåpen
            q += [rbox((X, (y0 + y1) / 2, (z0 + z1) / 2), (.03, y1 - y0, z0 - z1), .008, 'gap', 1)] + [rbox((X + s * .010, y, (z0 + z1) / 2), (.022, .062, z0 - z1 - .06), .010, 'rim', 1) for y in np.arange(y0 + .06, y1 - .02, .070)] + [rbox((X + s * .03, y0 + .10, (z0 + z1) / 2), (.03, .035, .42), .012, 'chrome', 2)]
        q += [rbox((X, 1.60, .02), (.03, 1.62, .98), .01, 'chrome', 1)] # pumppanelen med mätare, ratt och slanguttag
        for i in range(3):
            for k in range(2): q += [lathe([(.001, .012), (.055, .012), (.068, .006), (.070, -.01)][::-1], 18, 'white', (X + s * .012, 2.18 - k * .19, .26 - i * .24), rot('z', 0 if s > 0 else np.pi))]
        for i in range(2): q += [lathe([(.001, .10), (.050, .10), (.056, .06), (.075, .05), (.080, .0), (.085, -.01)][::-1], 16, 'chrome', (X + s * .01, 1.18 - i * .28, .16), rot('z', 0 if s > 0 else np.pi)), lathe([(.001, .13), (.075, .13), (.082, .07), (.10, .06), (.104, -.01)][::-1], 16, 'chrome', (X + s * .01, 1.10 - i * .02, -.22 + i * .0), rot('z', 0 if s > 0 else np.pi))]
        q += [rbox((X, 2.62, -2.1), (.012, .15, 5.0), .004, 'white', 1), text(X + s * .010, 2.625, -.55, 1.15, .135, 27, SIDE(s))] # reflexband
        q += [rbox((s * 1.20, 2.80, z), (.05, .11, .30), .02, 'bar', 2) for z in (-.75, -4.35)]
        return q
    def one(S, sx):
        c = S['c']; roof = float(c['yc'](2.0)); q = cabin(S, sx, y0=.75, bench=False) + plate(.80, -4.86, 0) + wipers(S) + [badge(0, 1.12, 3.65, .20, .20, MARK['brask'] + 10, 0, True)] + bar(roof - .01, 2.05, 1.70, .34, .13)
        # manskapshytten bakom föraren
        q += [rbox((0, 1.86, .84), (2.40, 2.36, .58), .06, 'paint', 3), rbox((0, 1.60, -2.05), (2.42, 1.10, 5.40), .03, 'paint', 2), rbox((0, 2.40, -2.05), (2.42, .92, 5.40), .05, 'paint', 2), rbox((0, .92, -.75), (2.40, .74, 2.35), .03, 'paint', 2), rbox((0, .92, -4.02), (2.40, .74, 1.42), .03, 'paint', 2)]
        for s in (1, -1): q += side(s) + [rbox((s * 1.203, 2.42, .84), (.012, .60, .40), .004, 'glass', 2), rbox((s * 1.203, 2.62, .84), (.010, .15, .50), .004, 'white', 1), rbox((s * 1.06, .655, .84), (.36, .05, .56), .015, 'chrome', 1)]
        # stegen på taket, slangarna i bädden och vattenkanonen
        for x, y in ((-.62, 2.98), (-.12, 2.98), (-.57, 3.10), (-.17, 3.10)): q += [tube([(x, y, .35), (x, y, -4.75)], .026, 'rim', 8)]
        for z in np.arange(-4.6, .3, .33): q += [tube([(-.62, 2.98, z), (-.12, 2.98, z)], .017, 'rim', 6), tube([(-.57, 3.10, z), (-.17, 3.10, z)], .017, 'rim', 6)]
        q += [rbox((.60, 2.90, -2.6), (.86, .10, 3.6), .03, 'trim', 1)] + [rbox((.60 + (i % 3 - 1) * .27, 2.975, -2.6), (.24, .09, 3.45), .04, 'white' if i % 2 else 'topper', 2) for i in range(3)] + [lathe([(.001, .30), (.05, .30), (.06, .0), (.11, -.02), (.12, -.10)][::-1], 14, 'chrome', (.55, 2.98, .15), rot('z', np.pi / 2)), tube([(.55, 3.15, .15), (.55, 3.22, .5), (.55, 3.26, .95)], .05, 'chrome', 10)]
        # bak: steg, lampor, handtag och skåp. Fram: kraftig kromad stötfångare
        q += [rbox((0, 1.55, -4.775), (1.10, 1.50, .02), .008, 'gap', 1)] + [rbox((0, y, -4.79), (1.02, .062, .022), .010, 'rim', 1) for y in np.arange(.88, 2.28, .070)] + [rbox((0, .53, -4.85), (2.36, .07, .34), .02, 'chrome', 1), rbox((0, 2.66, -4.77), (2.2, .14, .02), .006, 'white', 1)]
        for s in (1, -1): q += [rbox((s * .98, y, -4.785), (.17, .17, .05), .03, m, 2) for y, m in ((1.05, 'tail'), (1.27, 'amber'), (1.49, 'rev'), (2.45, 'bar'))] + [tube([(s * .74, .9, -4.79), (s * .74, .9, -4.85), (s * .74, 2.3, -4.85), (s * .74, 2.3, -4.79)], .017, 'chrome', 6)]
        q += [rbox((0, .60, 3.60), (2.42, .32, .44), .07, 'chrome', 3), rbox((0, .775, 3.60), (2.2, .02, .36), .005, 'trim', 1)] + [rbox((s * .86, .60, 3.825), (.22, .13, .03), .02, 'bar', 2) for s in (1, -1)]
        return q
    S['one'] = one; h = S['half']; S['half'] = lambda S, sx: L.mirror_(S, sx, 2.62, .26, 'trim', (.20, .44, .13)) + L.handles(S, sx, [1.36], 1.36, 'trim', .17) + [rbox((.40, .62, -1.6), (.09, .22, 5.9), .02, 'under', 1), rbox((1.02, 1.17, -2.6), (.42, .05, 1.3), .02, 'under', 1)]
    S['post'] = lambda S, M: (S.update(rear=-5.02, front=3.84), M)[1]; return S
CARS = dict(ambulans=ambulans, brandbil=brandbil)
