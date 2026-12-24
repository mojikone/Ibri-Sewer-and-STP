"""W23 manhole spacing rule (engineer 2026-12-24): along a stretch between two fixed manholes, full pieces at the
Table 12 maximum S; only the last two or three pieces share what is left, in round 5 m lengths, the last one taking the
odd metres. 230 m at S = 100 -> 80 + 80 + 70; 430 -> 100 + 100 + 80 + 80 + 70; 172.6 -> 90 + 82.6.
Lengths are straight distances between manholes placed on the street line, so a 100 m pipe measures 100 m."""
import math
import numpy as np

EPS = 0.05                                            # m; a stretch 5 cm over the maximum is not split


def ceil5(v): return 5.0 * math.ceil(v / 5.0 - 1e-9)


def tail(R, S):
    """What to lay next with R metres left: (piece, how many pieces of it before the odd last one); (S, 1) = full piece."""
    if R <= 2 * S + EPS: return min(S, ceil5(R / 2)), 1
    if R < 2.5 * S: return ceil5(R / 3), 2
    return S, 0


class Line:
    def __init__(self, pts):
        self.p = [tuple(map(float, q)) for q in pts]
        self.cum = np.concatenate([[0], np.cumsum([math.dist(a, b) for a, b in zip(self.p[:-1], self.p[1:])])])

    def at(self, s):
        j = min(max(int(np.searchsorted(self.cum, s, side="right") - 1), 0), len(self.p) - 2)
        t = (s - self.cum[j]) / max(self.cum[j + 1] - self.cum[j], 1e-9)
        return (self.p[j][0] + t * (self.p[j + 1][0] - self.p[j][0]), self.p[j][1] + t * (self.p[j + 1][1] - self.p[j][1]))

    def chord(self, s0, L, end):
        """The first chainage after s0 whose straight distance from s0 is L (never past end)."""
        p0 = self.at(s0); lo = s0 + L; hi = lo
        while hi < end and math.dist(p0, self.at(hi)) < L - 1e-9: hi += 1.0
        hi = min(hi, end); lo = max(s0, hi - 1.0) if hi > lo else s0
        for _ in range(60):
            m = (lo + hi) / 2
            if math.dist(p0, self.at(m)) < L: lo = m
            else: hi = m
        return hi


def place(line, a, b, smax_at):
    """Chainages of the manholes to put between a and b (both fixed)."""
    out, pos, left, step = [], a, 0, None
    while math.dist(line.at(pos), line.at(b)) > smax_at(pos) + EPS:
        S = smax_at(pos)
        if left == 0:
            step, left = tail(line.cum_len(pos, b), S)
            full = left == 0
            if full: left = 1
        nx = line.chord(pos, min(step, S), b)
        if nx >= b - 0.5: break
        out.append(nx); pos = nx; left -= 1
    return out


Line.cum_len = lambda self, a, b: b - a

if __name__ == "__main__":
    for L in (72.6, 100.04, 105, 130, 172.6, 205, 230, 250, 260, 430, 572.6, 1000):
        ln = Line([(0, 0), (L, 0)]); s = [0.0] + place(ln, 0.0, L, lambda p: 100.0) + [L]
        d = [round(float(b - a), 2) for a, b in zip(s[:-1], s[1:])]
        assert max(d) <= 100 + EPS and abs(sum(d) - L) < 0.02; print(L, d)
    bent = Line([(0, 0), (60, 0), (150, 9), (260, 0)]); s = [0.0] + place(bent, 0.0, bent.cum[-1], lambda p: 100.0) + [bent.cum[-1]]
    print("bent", [round(math.dist(bent.at(a), bent.at(b)), 3) for a, b in zip(s[:-1], s[1:])])
