#!/usr/bin/env python3
"""Noodles in Orbit: Corgi Slurps First, Gravity Later.

100% stdlib (math/struct/zlib/os). Deterministic 1024x1024 PNG.
Scene: cheerful corgi astronaut floating before a huge Earth window,
slurping ramen whose noodles escaped into a spiral orbit around its helmet,
with broth spheres, narutomaki and egg drifting in zero gravity.
"""
import math, os, struct, zlib

W = H = 1024
SS = 2                      # supersample factor for smooth edges
CW, CH = W * SS, H * SS
px = bytearray(CW * CH * 3)

def C(hexs):
    return (int(hexs[1:3], 16), int(hexs[3:5], 16), int(hexs[5:7], 16))

def put(x, y, col, a=1.0):
    if 0 <= x < CW and 0 <= y < CH:
        i = (y * CW + x) * 3
        if a >= 1.0:
            px[i], px[i+1], px[i+2] = col
        else:
            px[i]   = int(px[i]   * (1-a) + col[0] * a)
            px[i+1] = int(px[i+1] * (1-a) + col[1] * a)
            px[i+2] = int(px[i+2] * (1-a) + col[2] * a)

def bbox(x0, y0, x1, y1):
    return (max(0, int(x0*SS)), max(0, int(y0*SS)),
            min(CW-1, int(x1*SS)), min(CH-1, int(y1*SS)))

def rect(x0, y0, x1, y1, col, a=1.0):
    X0, Y0, X1, Y1 = bbox(x0, y0, x1, y1)
    if a >= 1.0:
        row = bytes(col) * (X1-X0+1)
        for y in range(Y0, Y1+1):
            i = (y*CW + X0) * 3
            px[i:i+len(row)] = row
        return
    for y in range(Y0, Y1+1):
        for x in range(X0, X1+1):
            put(x, y, col, a)

def _span(y, fx0, fx1, col):
    X0 = max(0, int(math.ceil(fx0*SS - 0.5)))
    X1 = min(CW-1, int(math.floor(fx1*SS - 0.5)))
    if X1 < X0 or y < 0 or y >= CH:
        return
    i = (y*CW + X0) * 3
    px[i:i+(X1-X0+1)*3] = bytes(col) * (X1-X0+1)

def ellipse(cx, cy, rx, ry, col, a=1.0, rot=0.0):
    if a < 1.0:
        r = max(rx, ry)
        X0, Y0, X1, Y1 = bbox(cx-r, cy-r, cx+r, cy+r)
        cs, sn = math.cos(rot), math.sin(rot)
        for y in range(Y0, Y1+1):
            dy = (y+0.5)/SS - cy
            for x in range(X0, X1+1):
                dx = (x+0.5)/SS - cx
                u = (dx*cs + dy*sn) / rx
                v = (-dx*sn + dy*cs) / ry
                if u*u + v*v <= 1.0:
                    put(x, y, col, a)
        return
    cs, sn = math.cos(rot), math.sin(rot)
    r = max(rx, ry)
    Y0, Y1 = max(0, int((cy-r)*SS)), min(CH-1, int((cy+r)*SS))
    A = (cs/rx)**2 + (sn/ry)**2
    for y in range(Y0, Y1+1):
        dy = (y+0.5)/SS - cy
        B = 2*dy*cs*sn*(1/rx**2 - 1/ry**2)
        Cc = (dy*sn/rx)**2 + (dy*cs/ry)**2 - 1
        disc = B*B - 4*A*Cc
        if disc < 0:
            continue
        sq = math.sqrt(disc)
        _span(y, cx + (-B-sq)/(2*A), cx + (-B+sq)/(2*A), col)

def circle(cx, cy, r, col, a=1.0):
    ellipse(cx, cy, r, r, col, a)

def ring(cx, cy, r, thick, col, a=1.0, a0=0.0, a1=6.2832):
    # scanline annulus: per row, outer span minus inner span
    ro, ri = r + thick/2, max(0.0, r - thick/2)
    Y0, Y1 = max(0, int((cy-ro)*SS)), min(CH-1, int((cy+ro)*SS))
    for y in range(Y0, Y1+1):
        dy = (y+0.5)/SS - cy
        if abs(dy) >= ro:
            continue
        dxo = math.sqrt(ro*ro - dy*dy)
        spans = [(cx-dxo, cx+dxo)]
        if abs(dy) < ri:
            dxi = math.sqrt(ri*ri - dy*dy)
            spans = [(cx-dxo, cx-dxi), (cx+dxi, cx+dxo)]
        for fx0, fx1 in spans:
            if a >= 1.0:
                _span(y, fx0, fx1, col)
            else:
                X0 = max(0, int(fx0*SS)); X1 = min(CW-1, int(fx1*SS))
                for x in range(X0, X1+1):
                    put(x, y, col, a)

def poly(pts, col, a=1.0):
    ys = [p[1] for p in pts]
    Y0, Y1 = max(0, int(min(ys)*SS)), min(CH-1, int(max(ys)*SS))
    n = len(pts)
    for y in range(Y0, Y1+1):
        fy = (y+0.5)/SS
        nodes = []
        j = n - 1
        for i in range(n):
            xi, yi = pts[i]; xj, yj = pts[j]
            if (yi > fy) != (yj > fy):
                nodes.append((xj-xi) * (fy-yi) / (yj-yi) + xi)
            j = i
        nodes.sort()
        for k in range(0, len(nodes)-1, 2):
            if a >= 1.0:
                _span(y, nodes[k], nodes[k+1], col)
            else:
                X0, X1 = int(nodes[k]*SS), int(nodes[k+1]*SS)
                for x in range(max(0,X0), min(CW-1,X1)+1):
                    put(x, y, col, a)

def capsule(x0, y0, x1, y1, thick, col, a=1.0):
    if a >= 1.0:
        dist = math.hypot(x1-x0, y1-y0)
        steps = max(1, int(dist / max(2.0, thick*0.32)))
        for i in range(steps+1):
            t = i/steps
            circle(x0+(x1-x0)*t, y0+(y1-y0)*t, thick/2, col)
        return
    r = thick/2
    X0, Y0, X1, Y1 = bbox(min(x0,x1)-r, min(y0,y1)-r, max(x0,x1)+r, max(y0,y1)+r)
    dx, dy = x1-x0, y1-y0
    L2 = dx*dx + dy*dy or 1.0
    for y in range(Y0, Y1+1):
        fy = (y+0.5)/SS
        for x in range(X0, X1+1):
            fx = (x+0.5)/SS
            t = max(0.0, min(1.0, ((fx-x0)*dx + (fy-y0)*dy) / L2))
            if math.hypot(fx-(x0+t*dx), fy-(y0+t*dy)) <= r:
                put(x, y, col, a)

def path(pts, thick, col, a=1.0):
    for i in range(len(pts)-1):
        capsule(pts[i][0], pts[i][1], pts[i+1][0], pts[i+1][1], thick, col, a)

def bezier(p0, p1, p2, p3, thick, col, a=1.0, steps=60):
    pts = []
    for i in range(steps+1):
        t = i/steps; u = 1-t
        pts.append((u*u*u*p0[0] + 3*u*u*t*p1[0] + 3*u*t*t*p2[0] + t*t*t*p3[0],
                    u*u*u*p0[1] + 3*u*u*t*p1[1] + 3*u*t*t*p2[1] + t*t*t*p3[1]))
    path(pts, thick, col, a)

def rrect(x0, y0, x1, y1, r, col, a=1.0):
    rect(x0+r, y0, x1-r, y1, col, a)
    rect(x0, y0+r, x1, y1-r, col, a)
    for cx, cy in ((x0+r,y0+r),(x1-r,y0+r),(x0+r,y1-r),(x1-r,y1-r)):
        circle(cx, cy, r, col, a)

def outline_ellipse(cx, cy, rx, ry, thick, col, rot=0.0):
    # stroke by sampling points along the ellipse
    pts = []
    cs, sn = math.cos(rot), math.sin(rot)
    for i in range(97):
        t = i/96 * 6.2832
        ex, ey = rx*math.cos(t), ry*math.sin(t)
        pts.append((cx + ex*cs - ey*sn, cy + ex*sn + ey*cs))
    path(pts, thick, col)

# ---- tiny 5x7 bitmap font (only glyphs we need) ----
FONT = {
 'A':[14,17,17,31,17,17,17],'B':[30,17,17,30,17,17,30],'C':[14,17,16,16,16,17,14],
 'D':[30,17,17,17,17,17,30],'E':[31,16,16,30,16,16,31],'F':[31,16,16,30,16,16,16],
 'G':[14,17,16,23,17,17,15],'H':[17,17,17,31,17,17,17],'I':[14,4,4,4,4,4,14],
 'J':[7,2,2,2,2,18,12],'K':[17,18,20,24,20,18,17],'L':[16,16,16,16,16,16,31],
 'M':[17,27,21,21,17,17,17],'N':[17,25,21,19,17,17,17],'O':[14,17,17,17,17,17,14],
 'P':[30,17,17,30,16,16,16],'R':[30,17,17,30,20,18,17],'S':[15,16,16,14,1,1,30],
 'T':[31,4,4,4,4,4,4],'U':[17,17,17,17,17,17,14],'V':[17,17,17,17,17,10,4],
 'W':[17,17,17,21,21,27,17],'Y':[17,17,10,4,4,4,4],'Z':[31,1,2,4,8,16,31],
 '0':[14,17,19,21,25,17,14],'1':[4,12,4,4,4,4,14],'2':[14,17,1,6,8,16,31],
 '3':[31,2,4,2,1,17,14],'4':[2,6,10,18,31,2,2],'5':[31,16,30,1,1,17,14],
 '6':[6,8,16,30,17,17,14],'7':[31,1,2,4,8,8,8],'8':[14,17,17,14,17,17,14],
 '9':[14,17,17,15,1,2,12],' ':[0,0,0,0,0,0,0],'.':[0,0,0,0,0,12,12],
 '!':[4,4,4,4,4,0,4],':':[0,12,12,0,12,12,0],'-':[0,0,0,31,0,0,0],
 '/':[1,1,2,4,8,16,16],"'":[4,4,8,0,0,0,0],
}
def text(s, cx, cy, scale, col):
    w = len(s) * 6 * scale - scale
    x = cx - w/2; y = cy - 3.5*scale
    for ch in s.upper():
        g = FONT.get(ch, FONT[' '])
        for r in range(7):
            for c in range(5):
                if g[r] >> (4-c) & 1:
                    rect(x+c*scale, y+r*scale, x+(c+1)*scale, y+(r+1)*scale, col)
        x += 6*scale

def star(x, y, r, col):
    poly([(x,y-r),(x+r*0.28,y-r*0.28),(x+r,y),(x+r*0.28,y+r*0.28),
          (x,y+r),(x-r*0.28,y+r*0.28),(x-r,y),(x-r*0.28,y-r*0.28)], col)

# ================= BACKGROUND: cabin wall + huge Earth window =================
def background():
    top, bot = C('#1B2447'), C('#0D1230')
    for y in range(H):
        t = y / H
        col = tuple(int(top[i]*(1-t) + bot[i]*t) for i in range(3))
        rect(0, y, W, y+1, col)
    # cabin panels
    for x in (64, 960):
        rect(x-3, 0, x+3, H, C('#26305E'))
    for y in (70, 954):
        rect(0, y-3, W, y+3, C('#26305E'))
    for (x, y) in [(64,70),(960,70),(64,954),(960,954),(64,512),(960,512)]:
        circle(x, y, 9, C('#3D4A85')); circle(x-2, y-2, 3, C('#8FA3E8'))
    # blinking cabin lights
    for (x, y, c) in [(120,120,'#FFD166'),(904,120,'#7CFFB2'),(120,904,'#FF8FA3'),
                      (904,904,'#FFD166')]:
        circle(x, y, 16, C(c), 0.25); circle(x, y, 8, C(c))

    # window: outer rim, glass, Earth
    wx, wy, wr = 512, 462, 402
    circle(wx, wy, wr+26, C('#2A3568'))
    circle(wx, wy, wr+14, C('#C7D2F5'))
    circle(wx, wy, wr+4,  C('#5B6DB0'))
    circle(wx, wy, wr,    C('#070D2B'))            # space inside window
    # stars inside window (deterministic pseudo-random)
    seed = 12345
    for _ in range(150):
        seed = (seed * 1103515245 + 12345) % 2147483648
        sx = wx - wr + (seed % (2*wr))
        seed = (seed * 1103515245 + 12345) % 2147483648
        sy = wy - wr + (seed % (2*wr))
        if math.hypot(sx-wx, sy-wy) < wr-14:
            r = 1.6 + (seed % 3)
            circle(sx, sy, r, C('#FFFFFF'), 0.85)
    for (x, y) in [(210,180),(820,210),(760,120),(280,300)]:
        star(x, y, 13, C('#FFF3B0'))
    # Earth: big blue limb rising from bottom of window
    ex, ey, er = 512, 1010, 660
    # atmosphere glow rings clipped by window circle: draw then re-mask rim later
    for rr, cc, aa in [(er+26,'#3E8BFF',0.30),(er+13,'#6FB7FF',0.45)]:
        # only the arc inside the window: sample capsules
        pts = []
        for i in range(121):
            t = math.pi + i/120 * math.pi
            X, Y = ex + rr*math.cos(t), ey + rr*math.sin(t)
            if math.hypot(X-wx, Y-wy) < wr-4:
                pts.append((X, Y))
        if len(pts) > 1:
            path(pts, 16, C(cc), aa)
    # earth disc clipped to window (scanline span intersection)
    ocean_t, ocean_b = C('#2E9BFF'), C('#1557C8')
    Y0, Y1 = max(0, int((wy-wr)*SS)), min(CH-1, int((wy+wr)*SS))
    for y in range(Y0, Y1+1):
        fy = (y+0.5)/SS
        t = max(0.0, min(1.0, (fy-(ey-er)) / 420))
        col = tuple(int(ocean_t[i]*(1-t)+ocean_b[i]*t) for i in range(3))
        spans = []
        for (ccx, ccy, rr) in [(ex, ey, er), (wx, wy, wr)]:
            dy = fy - ccy
            if abs(dy) >= rr:
                spans = None; break
            dx = math.sqrt(rr*rr - dy*dy)
            spans.append((ccx-dx, ccx+dx))
        if spans:
            _span(y, max(s[0] for s in spans), min(s[1] for s in spans), col)
    # continents + clouds, hard-clipped to Earth disc AND window circle
    def clipped_blob(cx, cy, rx, ry, col, rot=0.0, a=1.0):
        cs, sn = math.cos(rot), math.sin(rot)
        r = max(rx, ry)
        Y0, Y1 = max(0, int((cy-r)*SS)), min(CH-1, int((cy+r)*SS))
        A = (cs/rx)**2 + (sn/ry)**2
        for y in range(Y0, Y1+1):
            fy = (y+0.5)/SS
            dy = fy - cy
            B = 2*dy*cs*sn*(1/rx**2 - 1/ry**2)
            Cc = (dy*sn/rx)**2 + (dy*cs/ry)**2 - 1
            disc = B*B - 4*A*Cc
            if disc < 0:
                continue
            sq = math.sqrt(disc)
            fx0, fx1 = cx + (-B-sq)/(2*A), cx + (-B+sq)/(2*A)
            for (ccx, ccy, rr) in [(ex, ey, er-6), (wx, wy, wr-4)]:
                ddy = fy - ccy
                if abs(ddy) >= rr:
                    fx0, fx1 = 1, 0; break
                dx = math.sqrt(rr*rr - ddy*ddy)
                fx0, fx1 = max(fx0, ccx-dx), min(fx1, ccx+dx)
            if fx1 < fx0:
                continue
            if a >= 1.0:
                _span(y, fx0, fx1, col)
            else:
                X0 = max(0, int(fx0*SS)); X1 = min(CW-1, int(fx1*SS))
                for x in range(X0, X1+1):
                    put(x, y, col, a)
    for (cx, cy, rx, ry, rot) in [(268,668,128,54,-0.45),(452,606,104,44,0.2),
                                  (688,648,138,56,0.35),(836,728,96,44,-0.3),
                                  (356,776,118,50,0.15),(632,788,132,52,-0.15),
                                  (512,700,86,38,-0.2)]:
        clipped_blob(cx, cy, rx, ry, C('#2FBF5F'), rot)
        clipped_blob(cx-16, cy-12, rx*0.62, ry*0.6, C('#69E58C'), rot)
        clipped_blob(cx+rx*0.45, cy+ry*0.4, rx*0.4, ry*0.55, C('#2FBF5F'), rot)
    for (cx, cy, rx, ry) in [(240,622,104,22),(540,566,132,26),(800,612,112,22),
                             (420,716,150,26),(712,742,132,24),(300,812,124,22),
                             (600,838,140,24)]:
        clipped_blob(cx, cy, rx, ry, C('#FFFFFF'), 0.0, 0.92)
        clipped_blob(cx+rx*0.4, cy-13, rx*0.55, ry*0.9, C('#FFFFFF'), 0.0, 0.92)
    # re-draw window rim cleanly over earth edges + bolts
    ring(wx, wy, wr+9, 18, C('#C7D2F5'))
    ring(wx, wy, wr+20, 6, C('#5B6DB0'))
    for i in range(16):
        t = i/16 * 6.2832
        bx, by = wx + (wr+9)*math.cos(t), wy + (wr+9)*math.sin(t)
        circle(bx, by, 8, C('#44538F')); circle(bx-2, by-2, 3, C('#DCE6FF'))
    # glass sheen
    bezier((250,300),(340,170),(520,120),(700,150), 26, C('#BFE3FF'), 0.20)
    bezier((300,360),(380,250),(520,200),(660,220), 12, C('#BFE3FF'), 0.16)

# ================= CORGI BODY (tiny suit, floating pose) =================
INK = C('#3A2418'); ORANGE = C('#F59A3C'); ORANGE_D = C('#D97A24')
CREAM = C('#FFF6E8'); PINK = C('#FF9FB2'); SUIT = C('#F4F7FF')
SUIT_SH = C('#C9D6F2'); RED = C('#E63946'); TEAL = C('#12B5A5')

def corgi_body():
    # backpack behind torso (left)
    rrect(238, 520, 356, 742, 34, C('#8FA3E8'))
    rrect(256, 542, 338, 720, 24, C('#B9C8F7'))
    circle(297, 590, 20, RED); circle(297, 650, 20, TEAL)
    rect(278, 688, 316, 706, C('#44538F'))
    capsule(340, 560, 430, 610, 20, C('#8FA3E8'))   # hose to chest
    capsule(340, 560, 430, 610, 9, C('#DCE6FF'))
    # stub tail poking out right of suit
    ellipse(722, 700, 44, 34, ORANGE_D, 1.0, -0.5)
    ellipse(734, 690, 24, 19, ORANGE, 1.0, -0.5)
    # legs: short suit legs kicked in zero-g (draw before torso bottom)
    capsule(452, 742, 372, 838, 96, SUIT_SH)        # left leg out-down
    capsule(452, 742, 372, 838, 82, SUIT)
    outline_ellipse(372, 850, 58, 40, 7, SUIT_SH, 0.7)
    ellipse(372, 850, 58, 40, RED, 1.0, 0.7)        # red boot
    ellipse(356, 838, 30, 18, C('#FF8FA3'), 1.0, 0.7)
    capsule(596, 748, 700, 820, 96, SUIT_SH)        # right leg kicked right
    capsule(596, 748, 700, 820, 82, SUIT)
    ellipse(716, 828, 60, 40, RED, 1.0, -0.6)
    ellipse(700, 814, 30, 18, C('#FF8FA3'), 1.0, -0.6)
    # torso: big round belly suit
    ellipse(512, 648, 196, 168, SUIT)
    ellipse(512, 648, 196, 168, SUIT)
    outline_ellipse(512, 648, 196, 168, 8, SUIT_SH)
    ellipse(452, 590, 120, 92, C('#FFFFFF'), 0.85, -0.4)   # belly light
    # orange suit stripes
    bezier((350,700),(450,760),(580,760),(676,696), 26, ORANGE)
    bezier((362,742),(460,796),(566,796),(664,740), 14, RED)
    # chest control panel
    rrect(452, 592, 574, 684, 18, C('#26305E'))
    rrect(462, 602, 564, 674, 12, C('#35427A'))
    for (x, y, c) in [(486,626,'#FFD166'),(520,626,'#7CFFB2'),(546,626,'#FF8FA3')]:
        circle(x, y, 11, C(c)); circle(x-3, y-3, 4, C('#FFFFFF'))
    rect(478, 650, 548, 662, C('#8FA3E8'))
    # mission patch: tiny earth + paw
    circle(398, 596, 34, C('#2E9BFF')); circle(398, 596, 34, C('#2E9BFF'))
    ring(398, 596, 34, 6, C('#FFD166'))
    ellipse(386, 586, 16, 10, C('#3ECF6E'), 1.0, -0.4)
    ellipse(412, 606, 14, 9, C('#3ECF6E'), 1.0, 0.3)
    ellipse(398, 596, 20, 7, C('#FFFFFF'), 0.9)
    # collar ring where helmet locks
    ellipse(512, 522, 150, 42, C('#8FA3E8'))
    ellipse(512, 514, 150, 42, C('#C7D2F5'))
    ellipse(512, 512, 118, 30, C('#5B6DB0'))

# ================= CORGI HEAD (big, cheerful, readable) =================
def corgi_head():
    hx, hy = 512, 368
    # upright corgi ears (behind head)
    poly([(hx-168,hy-70),(hx-196,hy-262),(hx-58,hy-150)], ORANGE_D)
    poly([(hx+168,hy-70),(hx+196,hy-262),(hx+58,hy-150)], ORANGE_D)
    poly([(hx-160,hy-96),(hx-178,hy-228),(hx-84,hy-146)], ORANGE)
    poly([(hx+160,hy-96),(hx+178,hy-228),(hx+84,hy-146)], ORANGE)
    poly([(hx-150,hy-118),(hx-160,hy-204),(hx-104,hy-150)], PINK)
    poly([(hx+150,hy-118),(hx+160,hy-204),(hx+104,hy-150)], PINK)
    # head: wide corgi cheeks
    ellipse(hx, hy, 196, 168, ORANGE)
    ellipse(hx-140, hy+66, 92, 84, ORANGE)      # cheek fluff L
    ellipse(hx+140, hy+66, 92, 84, ORANGE)      # cheek fluff R
    ellipse(hx, hy-52, 168, 118, C('#FFB25E'))  # forehead light
    # white blaze down the middle + muzzle
    poly([(hx-46,hy-158),(hx+46,hy-158),(hx+72,hy+40),(hx-72,hy+40)], CREAM)
    ellipse(hx, hy+78, 128, 92, CREAM)
    ellipse(hx-96, hy+92, 62, 52, CREAM)
    ellipse(hx+96, hy+92, 62, 52, CREAM)
    # rosy cheeks
    ellipse(hx-138, hy+62, 40, 26, PINK, 0.75)
    ellipse(hx+138, hy+62, 40, 26, PINK, 0.75)
    # happy raised brows
    bezier((hx-128,hy-78),(hx-96,hy-102),(hx-58,hy-102),(hx-34,hy-80), 11, INK)
    bezier((hx+34,hy-80),(hx+58,hy-102),(hx+96,hy-102),(hx+128,hy-78), 11, INK)
    # big shiny eyes glancing right toward the noodles
    for ex in (hx-84, hx+84):
        ellipse(ex, hy-28, 34, 42, C('#FFFFFF'))
        ellipse(ex+8, hy-22, 24, 32, INK)
        circle(ex+16, hy-38, 10, C('#FFFFFF'))
        circle(ex-2, hy-8, 5, C('#FFFFFF'))
    # nose
    ellipse(hx, hy+44, 34, 24, INK)
    ellipse(hx-10, hy+36, 12, 7, C('#7A5A48'))
    # slurping O mouth under nose, tongue peeking
    ellipse(hx+6, hy+104, 30, 34, C('#7A2E2E'))
    ellipse(hx+6, hy+118, 20, 18, PINK)
    ring(hx+6, hy+104, 31, 7, INK)
    # smile creases
    bezier((hx-70,hy+84),(hx-46,hy+106),(hx-30,hy+112),(hx-24,hy+104), 8, INK)
    bezier((hx+82,hy+84),(hx+58,hy+106),(hx+44,hy+112),(hx+38,hy+104), 8, INK)
    # chin fluff
    ellipse(hx, hy+152, 66, 30, CREAM)

# ================= ARMS, CUP, CHOPSTICKS =================
def arms_and_cup():
    # left arm reaching down-left to hold the cup from below
    capsule(372, 620, 300, 716, 88, SUIT_SH)
    capsule(372, 620, 300, 716, 74, SUIT)
    bezier((330,668),(352,690),(372,700),(396,700), 16, ORANGE)
    # right arm raised holding chopsticks
    capsule(652, 606, 782, 500, 88, SUIT_SH)
    capsule(652, 606, 782, 500, 74, SUIT)
    bezier((700,568),(724,584),(748,584),(768,568), 16, ORANGE)
    # ramen cup (lower-left, big and readable), tilted by zero-g
    cx, cy = 292, 760
    poly([(cx-118,cy-58),(cx+118,cy-58),(cx+88,cy+118),(cx-88,cy+118)], RED)
    poly([(cx-118,cy-58),(cx-30,cy-58),(cx-44,cy+118),(cx-88,cy+118)], C('#C6283A'))
    poly([(cx+40,cy-58),(cx+118,cy-58),(cx+88,cy+118),(cx+30,cy+118)], C('#FF5A5F'))
    # cup label band + text + noodle icon
    poly([(cx-104,cy+6),(cx+104,cy+6),(cx+96,cy+66),(cx-96,cy+66)], C('#FFF3D6'))
    text("RAMEN", cx, cy+36, 5, RED)
    ellipse(cx, cy+92, 44, 16, C('#FFD166'))
    bezier((cx-34,cy+92),(cx-16,cy+78),(cx+4,cy+104),(cx+34,cy+90), 6, C('#E89B2E'))
    # broth surface + noodles heaped in cup
    ellipse(cx, cy-58, 118, 34, C('#F7B733'))
    ellipse(cx, cy-62, 104, 27, C('#FFD98A'))
    for (ox, oy, rx) in [(-58,-66,42),(-8,-76,50),(46,-66,42),(0,-58,58)]:
        outline_ellipse(cx+ox, cy+oy, rx, 15, 7, C('#FFE9A8'))
    # left paw gripping cup side (over cup)
    ellipse(196, 742, 46, 40, ORANGE, 1.0, 0.4)
    ellipse(196, 742, 34, 29, C('#FFB25E'), 1.0, 0.4)
    for dx in (-18, 0, 18):
        capsule(196+dx, 716, 196+dx, 738, 7, ORANGE_D)
    # right paw at chopstick grip
    ellipse(796, 488, 48, 42, ORANGE, 1.0, -0.4)
    ellipse(796, 488, 35, 30, C('#FFB25E'), 1.0, -0.4)
    # chopsticks: two long sticks from paw up-right, tips pinching noodles
    capsule(770, 512, 952, 300, 13, C('#8A5A2B'))
    capsule(792, 528, 968, 348, 13, C('#A96F35'))
    capsule(770, 512, 952, 300, 5, C('#C98D4B'))
    # paw toes over sticks
    for dx in (-16, 2, 20):
        capsule(796+dx, 458, 788+dx, 484, 8, ORANGE_D)

# ================= ESCAPED NOODLES: spiral orbit + slurp strand =================
NOODLE = C('#FFE9A8'); NOODLE_D = C('#E89B2E')
def noodle_path(pts, thick=13):
    path(pts, thick+7, NOODLE_D)
    path(pts, thick, NOODLE)

def _orbit_runs(front):
    # Saturn-style noodle spiral around the helmet, split back/front so the
    # face and slurping mouth stay completely clear.
    for (r_off, ph, thick) in [(0,0.0,14),(-28,0.45,10),(26,1.0,9)]:
        pts, angs = [], []
        steps = 240
        for i in range(steps+1):
            t = i/steps
            ang = ph + t * 6.2832 * 1.5
            rx = 288 + 102*t + r_off
            ry = 198 + 52*t + r_off*0.45
            ex, ey = rx*math.cos(ang), ry*math.sin(ang)
            rot = -0.20
            pts.append((512 + ex*math.cos(rot) - ey*math.sin(rot),
                        352 + ex*math.sin(rot) + ey*math.cos(rot)))
            angs.append(ang)
        run = []
        for p, ang in zip(pts, angs):
            is_front = math.sin(ang) > 0.12
            if is_front == front:
                run.append(p)
            else:
                if len(run) > 1:
                    noodle_path(run, thick)
                run = []
        if len(run) > 1:
            noodle_path(run, thick)

def noodles_back():
    _orbit_runs(False)

def noodles():
    # strand from cup up to the slurping mouth (518,472)
    pts = []
    for i in range(61):
        t = i/60
        x = 330 + (518-330)*t + 46*math.sin(t*9.0)*(1-t)
        y = 700 + (472-700)*t
        pts.append((x, y))
    noodle_path(pts, 12)
    # second thinner strand beside it
    pts2 = [(x+20, y+6) for (x, y) in pts[::2]]
    noodle_path(pts2, 7)
    # bundle pinched by chopsticks, dangling strands at top-right
    for k, ox in enumerate((-20, 0, 20)):
        pts = []
        for i in range(41):
            t = i/40
            x = 950+ox + 8*math.sin(t*8.0 + k*2.1)
            y = 330 + 138*t
            pts.append((x, y))
        noodle_path(pts, 10)
    # THE ORBIT, front arc only (back arc drawn behind the head)
    _orbit_runs(True)
    # loose noodle curls escaping toward corners
    for (sx, sy, ph) in [(150,300,0.0),(884,640,2.0),(170,560,4.0)]:
        pts = []
        for i in range(31):
            t = i/30
            pts.append((sx + 90*t*math.cos(ph), sy + 44*math.sin(t*9+ph) + 30*t))
        noodle_path(pts, 9)

def narutomaki(cx, cy, r):
    circle(cx, cy, r, C('#FFFFFF')); ring(cx, cy, r-3, 6, PINK)
    pts = []
    for i in range(51):
        t = i/50; ang = t*6.2832*1.8; rr = r*0.72*t
        pts.append((cx+rr*math.cos(ang), cy+rr*math.sin(ang)))
    path(pts, max(5, r//4), C('#FF6B9D'))

def toppings():
    # broth spheres (amber, glossy)
    for (x, y, r) in [(150,430,26),(852,128,20),(806,742,24),(206,640,20),
                      (700,168,22),(318,150,18),(920,560,18)]:
        circle(x, y, r, C('#F7B733'), 0.92)
        circle(x-r*0.35, y-r*0.4, r*0.32, C('#FFF3D6'))
    # narutomaki discs
    narutomaki(138, 196, 40); narutomaki(892, 196, 34); narutomaki(856, 842, 38)
    # halved egg floating top-left of helmet
    ellipse(196, 486, 44, 56, C('#FFFFFF'), 1.0, 0.5)
    circle(204, 478, 25, C('#FFB020')); circle(196, 470, 9, C('#FFD98A'))
    # green onion rings
    for (x, y) in [(760,600),(180,820),(648,120),(392,112),(936,742)]:
        ring(x, y, 17, 9, C('#3ECF6E')); ring(x, y, 17, 4, C('#8CF0A8'))
    # shrimp crescent bottom-right
    bezier((452,902),(506,852),(574,856),(596,908), 32, C('#FF9E7A'))
    bezier((452,902),(506,852),(574,856),(596,908), 17, C('#FFC4A8'))
    for t in (0.25, 0.5, 0.75):
        x = 452 + 144*t; y = 902 - 48*math.sin(t*3.1416)
        capsule(x, y-16, x+8, y+14, 7, C('#E86A4A'))
    # chili + sparkle stars
    capsule(120, 740, 168, 706, 16, RED); capsule(168, 706, 186, 692, 8, C('#3ECF6E'))
    for (x, y) in [(108,340),(930,410),(660,250),(356,250)]:
        star(x, y, 15, C('#FFD166'))

# ================= HELMET GLASS + CAPTION =================
def helmet():
    hx, hy, r = 512, 352, 252
    # faint glass tint only near rim so the face stays crisp
    ring(hx, hy, r-10, 20, C('#BFE3FF'), 0.16)
    ring(hx, hy, r, 13, C('#DFF2FF'))
    ring(hx, hy, r+9, 6, C('#8FA3E8'))
    # glass highlights
    bezier((hx-196,hy-120),(hx-150,hy-210),(hx-40,hy-244),(hx+70,hy-232),
           13, C('#FFFFFF'), 0.55)
    bezier((hx-210,hy-40),(hx-196,hy-110),(hx-160,hy-168),(hx-110,hy-204),
           7, C('#FFFFFF'), 0.45)
    # helmet side lamp + antenna with star
    circle(hx+r-6, hy-70, 20, C('#FFD166')); circle(hx+r-12, hy-76, 7, C('#FFFFFF'))
    capsule(hx+150, hy-r+26, hx+196, hy-r-52, 8, C('#8FA3E8'))
    star(hx+204, hy-r-66, 20, C('#FFD166'))

def caption():
    rrect(202, 930, 822, 992, 31, C('#232E5E'))
    capsule(233, 930, 791, 930, 5, C('#FFD166'))
    capsule(233, 992, 791, 992, 5, C('#FFD166'))
    text("NOODLES IN ORBIT. SLURP FIRST!", 512, 962, 4, C('#FFF6E8'))

# ================= PNG OUT (downsample SSx, zlib) =================
def write_png(path):
    raw = bytearray()
    for y in range(H):
        raw.append(0)
        for x in range(W):
            r = g = b = 0
            for dy in range(SS):
                base = ((y*SS+dy)*CW + x*SS) * 3
                for dx in range(SS):
                    i = base + dx*3
                    r += px[i]; g += px[i+1]; b += px[i+2]
            n = SS*SS
            raw += bytes((r//n, g//n, b//n))
    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag+data) & 0xffffffff)
    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
           + chunk(b"IEND", b""))
    d = os.path.dirname(path)
    if d:
        os.makedirs(d, exist_ok=True)
    with open(path, "wb") as f:
        f.write(png)
    return len(png)

def main():
    background()
    corgi_body()
    noodles_back()
    corgi_head()
    arms_and_cup()
    noodles()
    toppings()
    helmet()
    caption()
    out = "/output/entry.png"
    try:
        size = write_png(out)
    except OSError:
        out = os.path.join(os.getcwd(), "entry.png")
        size = write_png(out)
    print(out, size)

if __name__ == "__main__":
    main()
