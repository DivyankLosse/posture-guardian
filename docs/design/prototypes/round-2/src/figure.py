"""Builds the shaded vector figures from joints and radius profiles. Output: SVG fragments in this folder."""
import math, pathlib
HERE = pathlib.Path(__file__).parent

def smooth(pts, closed=True, k=.5):
    n = len(pts); d = f"M{pts[0][0]:.1f} {pts[0][1]:.1f}"
    for i in range(n if closed else n - 1):
        g = (lambda j: pts[j % n]) if closed else (lambda j: pts[min(max(j, 0), n - 1)])
        a, b, c, e = g(i - 1), g(i), g(i + 1), g(i + 2)
        d += "C%.1f %.1f %.1f %.1f %.1f %.1f" % (b[0] + (c[0] - a[0]) * k / 3, b[1] + (c[1] - a[1]) * k / 3,
                                                c[0] - (e[0] - b[0]) * k / 3, c[1] - (e[1] - b[1]) * k / 3, c[0], c[1])
    return d + ("Z" if closed else "")

def limb(joints, prof):
    """prof: (t along the whole limb, radius left of travel, radius right of travel)."""
    seg = [math.dist(a, b) for a, b in zip(joints, joints[1:])]; tot = sum(seg); L = []; R = []; C = []
    for t, rl, rr in prof:
        s = t * tot; i = 0
        while i < len(seg) - 1 and s > seg[i]: s -= seg[i]; i += 1
        (ax, ay), (bx, by) = joints[i], joints[i + 1]; u = s / seg[i]
        dx, dy = (bx - ax) / seg[i], (by - ay) / seg[i]
        if i + 1 < len(seg) and u > .88 or i and u < .12:
            j = i + 1 if u > .5 else i
            (px, py), (qx, qy), (rx, ry) = joints[j - 1], joints[j], joints[j + 1]
            d1 = ((qx - px) / seg[j - 1], (qy - py) / seg[j - 1]); d2 = ((rx - qx) / seg[j], (ry - qy) / seg[j])
            m = math.hypot(d1[0] + d2[0], d1[1] + d2[1]); dx, dy = (d1[0] + d2[0]) / m, (d1[1] + d2[1]) / m
        x, y = ax + (bx - ax) * u, ay + (by - ay) * u
        L.append((x + dy * rl, y - dx * rl)); R.append((x - dy * rr, y + dx * rr)); C.append((x, y))
    return smooth(L + R[::-1], k=1), smooth(C + R[::-1], k=1), smooth(C + L[::-1], k=1)

TOP, TOPS, TOPL = "#B5522F", "#8E3B22", "#CC6C45"
LEG, LEGS, LEGL = "#4A2758", "#341A41", "#63396F"
SKIN, SKINS = "#A96B48", "#854C31"
out = []
def put(d, fill, extra=""): out.append(f'<path d="{d}" fill="{fill}"{extra}/>')

leg = [(0, 10, 10), (.06, 21, 21), (.15, 29, 29.5), (.3, 25.5, 26.5), (.44, 19, 20), (.5, 17, 17.5), (.56, 16, 17), (.68, 18, 20), (.8, 14, 15), (.93, 9.5, 10), (.985, 9, 9.5), (1, 8, 8.5)]
arm = [(0, 5, 6), (.08, 9, 11), (.17, 13.5, 14.5), (.24, 14, 14.5), (.3, 13, 13.5), (.47, 10.5, 10.5), (.6, 11.5, 11), (.8, 8.5, 8.5), (1, 6.8, 6.8)]

# back leg, then its foot, turned towards the viewer
back = [(10, -6), (103, 80), (184, 160)]
put("M174 152C172 164 164 170 156 176C148 181 146 188 154 189.5C168 192 196 191 206 188C211 185 208 176 203 168C199 162 197 158 196 150Z", SKIN)
put("M186 154C188 166 196 174 196 190C201 189.6 204 189 206 188C211 185 208 176 203 168C199 162 197 158 196 150Z", SKINS)
out.append('<path d="M158 189.6c-1-2.6.6-4.6 2.6-5M165 190.6c-.8-2.6.6-4.6 2.4-5M172 191c-.6-2.4.6-4.2 2.2-4.6" fill="none" stroke="#6E3B25" stroke-width="1.1" stroke-linecap="round"/>')
full, rt, lf = limb(back, leg); put(full, LEG); put(lf, LEGL, ' opacity=".55"'); put(rt, LEGS, ' opacity=".8"')

# far arm (viewer's right)
put("M182 -144C190 -147 202 -147 213 -144C222 -142 229 -140 229 -138C229 -136 220 -135 212 -134C202 -131 190 -131 182 -132Z", SKIN)
put("M182 -138L227 -137C220 -135 212 -134 212 -134C202 -131 190 -131 182 -132Z", SKINS, ' opacity=".75"')
full, rt, lf = limb([(22, -131), (115, -137), (184, -138)], arm); put(full, TOP); put(rt, TOPS, ' opacity=".85"')

# front leg: thigh nearly level, shin vertical
put("M-137 156C-139 166 -148 171 -162 174C-176 177 -188 179 -189 183C-189 186 -184 186 -176 186L-122 186C-117 186 -115 182 -116 176C-117 168 -118 162 -118 155Z", SKIN)
put("M-189 183C-189 186 -184 186 -176 186L-122 186C-117 186 -115 182 -116 176C-128 181 -160 183 -189 183Z", SKINS)
front = [(u, l * (.62 if .4 < u < .6 else 1), r_) for u, l, r_ in leg]
full, rt, lf = limb([(-6, -4), (-126, 46), (-128, 160)], front); put(full, LEG); put(lf, LEGS, ' opacity=".8"')
put(smooth([(-30, -20), (-70, -2), (-112, 24), (-124, 30), (-110, 36), (-70, 18), (-30, 2)], k=1), LEGL, ' opacity=".55"')

# pelvis and torso
put("M-42 -22C-47 -4 -46 16 -36 28C-20 38 -8 33 0 31C10 34 26 38 40 26C48 14 48 -4 42 -22Z", LEG)
put("M8 -22C12 0 8 20 0 31C10 34 26 38 40 26C48 14 48 -4 42 -22Z", LEGS, ' opacity=".8"')
torso = "M-17 -157C-30 -152 -46 -150 -52 -139C-54 -128 -46 -118 -41 -106C-38 -88 -37 -78 -33 -62C-32 -44 -41 -32 -44 -14C-20 -6 22 -6 44 -14C41 -32 32 -44 33 -62C37 -78 38 -88 41 -106C46 -118 54 -128 52 -139C46 -150 30 -152 17 -157C8 -151 -8 -151 -17 -157Z"
put(torso, TOP)
put("M14 -155C20 -130 24 -104 14 -80C8 -56 18 -32 20 -9C30 -10 38 -12 44 -14C41 -32 32 -44 33 -62C37 -78 38 -88 41 -106C46 -118 54 -128 52 -139C46 -150 30 -152 17 -157Z", TOPS, ' opacity=".85"')
put("M-38 -110C-28 -100 -12 -99 -2 -106C-12 -94 -30 -93 -38 -110Z", TOPS, ' opacity=".5"')
out.append('<path d="M-32 -60C-18 -54 -8 -54 2 -58M-36 -40C-22 -33 -8 -33 6 -37" fill="none" stroke="#8E3B22" stroke-width="1.6" stroke-linecap="round" opacity=".55"/>')

# near arm (viewer's left)
put("M-182 -144C-190 -147 -202 -147 -213 -144C-222 -142 -229 -140 -229 -138C-229 -136 -220 -135 -212 -134C-206 -131 -203 -128 -198 -127C-195 -127 -196 -130 -194 -132L-182 -131Z", SKIN)
put("M-227 -138L-182 -138L-182 -131L-194 -132C-196 -130 -195 -127 -198 -127C-203 -128 -206 -131 -212 -134C-218 -135 -224 -136 -227 -138Z", SKINS, ' opacity=".75"')
full, rt, lf = limb([(-22, -131), (-115, -137), (-184, -138)], arm); put(full, TOP); put(lf, TOPS, ' opacity=".85"')
# the cuff marks the instructor's own left wrist; the figure faces the viewer, so it is at positive x
put("M186 -146.5L171 -147.5L171 -129L186 -130Z", "#F6E9D2"); put("M186 -138L171 -138L171 -129L186 -130Z", "#D9C3A0")

# neck and head, looking along the front hand
put("M-13 -182C-12 -170 -14 -162 -19 -156C-8 -148 10 -148 19 -156C15 -163 14 -172 16 -186Z", SKINS)
put("M-13 -180C-12 -170 -14 -162 -19 -156C-12 -151 -4 -150 2 -150C-2 -164 -2 -176 0 -186Z", SKIN)
face = "M-18 -236C-24 -231 -27 -224 -26.5 -217C-27 -214 -28 -212 -31 -207.5C-32.5 -205 -32 -203.6 -28.6 -203C-28.4 -201.6 -28.2 -200.6 -29.6 -199C-30 -197.6 -29 -197 -28.2 -196.4C-29 -195.6 -29 -194.4 -28 -193.4C-27.6 -190 -28.4 -187.6 -26 -184.6C-23 -181.6 -17 -181.6 -11 -183.6C-3 -186 4 -191 8 -198L16 -214L10 -236Z"
out.append('<g transform="translate(1 9)">')
put("M-12 -186L14 -196L15.5 -184L-8 -180Z", SKINS)
put(face, SKIN)
put("M-11 -183.6C-3 -186 4 -191 8 -198L16 -214L10 -230C2 -226 0 -216 -1 -207C-3 -197 -8 -190 -22 -181.8C-18 -181.6 -14 -182.6 -11 -183.6Z", SKINS, ' opacity=".8"')
out.append('<path d="M-25.5 -216.6C-22 -219.4 -18 -219.4 -15 -217.4" fill="none" stroke="#2A1713" stroke-width="2.2" stroke-linecap="round"/><path d="M-24 -211.4C-21.6 -213 -18.6 -212.8 -16.4 -211" fill="none" stroke="#2A1713" stroke-width="1.7" stroke-linecap="round"/><path d="M-28.6 -196.5C-26 -196.4 -24 -196.6 -21.6 -197.6" fill="none" stroke="#6B2E20" stroke-width="1.5" stroke-linecap="round"/>')
hair = [(-23, -229, 8), (-18, -238, 10), (-7, -244, 11), (5, -243, 12), (16, -236, 12), (23, -225, 12), (25, -212, 11.5), (21, -200, 10.5), (13, -193, 8), (4, -232, 14), (12, -218, 14), (9, -206, 8)]
out.append('<g fill="#231418">' + "".join(f'<circle cx="{x}" cy="{y}" r="{r}"/>' for x, y, r in hair) + '</g>')
out.append('<g fill="none" stroke="#4A2F31" stroke-width="1.7" stroke-linecap="round"><path d="M-10 -247c5-3 11-1 12 4M4 -247c6-2 11 1 11 6M15 -238c6 0 9 5 7 10M20 -224c5 2 7 7 4 11M18 -210c4 3 4 8 0 11M0 -236c5-2 10 1 10 6M8 -222c5 0 8 4 7 9"/></g>')
out.append('<path d="M-22 -232c2-7 8-12 15-14M-17 -229c2-6 7-10 13-12" fill="none" stroke="#CBBDB2" stroke-width="2.6" stroke-linecap="round"/>')
put("M-1 -214C4 -218 9 -214 8 -208C7 -202 3 -199 0 -202C-1 -206 -2 -210 -1 -214Z", SKINS)
out.append('</g>')
svg = "\n".join(out)
(HERE / "warrior.svgfrag").write_text(svg)
(HERE / "_warrior_preview.svg").write_text(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="-260 -275 520 490" width="1040" height="980"><rect x="-260" y="-275" width="520" height="490" fill="#F6DFC0"/><ellipse cx="10" cy="187" rx="215" ry="9" fill="#D9B48E"/>{svg}</svg>')
