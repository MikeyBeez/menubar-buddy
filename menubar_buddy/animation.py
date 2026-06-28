#!/usr/bin/env python3
"""Menubar Buddy -- draws a little stick figure who runs, rides, and farts rainbows
across your menu bar. Settings come from menubar_buddy.config (shared with the menu)."""
import math, random, objc
from Foundation import NSObject, NSMakeRect, NSTimer, NSAffineTransform
from AppKit import (
    NSWindow, NSView, NSColor,
    NSBezierPath, NSScreen, NSStatusWindowLevel, NSBackingStoreBuffered, NSGraphicsContext,
    NSWindowStyleMaskBorderless, NSWindowCollectionBehaviorCanJoinAllSpaces,
    NSWindowCollectionBehaviorStationary,
)
from .config import CFG_DEFAULTS

GAP_L, GAP_R = 0.0, 1.0
BAR_H, WIN_H, FOOT_Y = 24.0, 96.0, 1.0
BASE_Y = WIN_H - BAR_H + FOOT_Y
LEG, TORSO, HEADR, ARM = 4.5, 5.0, 2.5, 5.0
WHEEL_R = HEADR * 2.0
JUMP_H, JUMP_DUR, SPEED, LW = 6.0, 14, 2.6, 1.8
DANCE_DUR, CART_DUR, MOON_DUR, WAVE_DUR, SPRINT_DUR, SKIP_DUR, SLIDE_DUR = 72, 24, 55, 60, 45, 60, 30
STAR_COLS = [(1,0.25,0.25),(1,0.6,0.1),(1,0.95,0.2),(0.3,0.9,0.35),(0.3,0.6,1),(0.7,0.4,1),(1,0.4,0.85)]
HEART_COLS = [(1,0.3,0.45),(1,0.45,0.62),(1,0.2,0.5),(1,0.55,0.7)]
VEHICLES = {
    'bike': (115, 3.4), 'unicycle': (95, 2.2), 'skateboard': (105, 3.6),
    'pennyfarthing': (110, 3.0), 'scooter': (100, 3.3),
    'canoe': (120, 2.4), 'kayak': (115, 2.9), 'rowboat': (120, 2.1), 'surfboard': (110, 3.0),
    'swim': (110, 2.2),
    'jetpack': (90, 4.3), 'balloon': (150, 1.5), 'helicopter': (120, 2.6), 'hangglider': (130, 3.2),
    'pogo': (100, 2.4), 'horse': (110, 3.8), 'spacehopper': (100, 2.6), 'carpet': (140, 2.0),
}
VEH_NAMES = list(VEHICLES)


class RunnerView(NSView):
    def initWithFrame_(self, frame):
        self = objc.super(RunnerView, self).initWithFrame_(frame)
        if self is None:
            return None
        self._x, self._dir, self._phase = 14.0, 1.0, 0.0
        self._jump = self._dance = self._cart = self._moon = self._wave = self._sprint = self._skip = self._slide = self._blink = self._trips = 0
        self._veh, self._veh_t = None, 0
        self._parts = []
        self._cfg = dict(CFG_DEFAULTS)
        self._hidden = False
        return self

    def _spawn_(self, kind):                       # kind: 0 star, 1 heart; emitted as a gas puff
        cols = STAR_COLS if kind == 0 else HEART_COLS
        bx, by = self._x, BASE_Y + LEG
        for _ in range(14 if kind == 0 else 10):
            c = random.choice(cols)
            ang = random.uniform(0, 6.2832)
            spd = random.uniform(0.8, 3.2)
            self._parts.append([bx + random.uniform(-2, 2), by,
                                math.cos(ang) * spd, math.sin(ang) * spd - 0.4,
                                0, random.randint(130, 165), c[0], c[1], c[2], random.uniform(0, 6.28), kind])

    def _step_parts(self):
        alive = []
        for q in self._parts:
            q[0] += q[2]; q[1] += q[3]
            q[2] = q[2] * 0.94 + random.uniform(-0.18, 0.18)         # drag + diffusion
            q[3] = q[3] * 0.95 + random.uniform(-0.14, 0.14) - 0.05  # drag + diffusion + gentle sink
            q[4] += 1; q[9] += 0.05
            if q[4] < q[5]:
                alive.append(q)
        self._parts = alive

    def advance(self):
        w = self.bounds().size.width
        if not self._cfg["enabled"]:
            if not self._hidden:
                self._hidden = True
                self.setNeedsDisplay_(True)
            return
        self._hidden = False
        self._phase += 0.5
        self._step_parts()
        if self._blink > 0:
            self._blink -= 1
        elif random.random() < 0.012:
            self._blink = 4
        if self._dance > 0:
            self._dance -= 1; self.setNeedsDisplay_(True); return
        if self._cart > 0:
            self._cart -= 1; self._x += self._dir * 3.0
            if self._x > w - 14: self._x, self._dir = w - 14, -1.0
            elif self._x < 14: self._x, self._dir = 14.0, 1.0
            self.setNeedsDisplay_(True); return
        if self._moon > 0:
            self._moon -= 1; self._x += -self._dir * 1.8
            if self._x <= 14 or self._x >= w - 14:
                self._x = min(max(self._x, 14.0), w - 14.0); self._dir *= -1.0; self._moon = 0
            self.setNeedsDisplay_(True); return
        if self._wave > 0:
            self._wave -= 1; self.setNeedsDisplay_(True); return
        if self._slide > 0:                       # running slide: fast glide that decelerates
            self._slide -= 1
            frac = self._slide / float(SLIDE_DUR)
            self._x += self._dir * (1.2 + 4.5 * frac)
            if self._x > w - 14: self._x, self._dir, self._slide = w - 14, -1.0, 0
            elif self._x < 14: self._x, self._dir, self._slide = 14.0, 1.0, 0
            self.setNeedsDisplay_(True); return
        if self._veh:                             # riding a vehicle across the bar
            self._veh_t -= 1
            self._x += self._dir * VEHICLES[self._veh][1] * self._cfg["speed"]
            if self._x > w - 14: self._x, self._dir = w - 14, -1.0
            elif self._x < 14: self._x, self._dir = 14.0, 1.0
            if self._veh_t <= 0: self._veh = None
            self.setNeedsDisplay_(True); return
        if self._skip > 0:
            self._skip -= 1
        spd = SPEED * self._cfg["speed"] + (1.8 if self._jump else 0.0)
        if self._sprint > 0:
            spd *= 2.5; self._sprint -= 1
        self._x += self._dir * spd
        if self._x > w - 14:
            self._x, self._dir = w - 14, -1.0
        elif self._x < 14:
            self._x, self._dir = 14.0, 1.0
            self._trips += 1
            if self._cfg["fart"] > 0:
                self._spawn_(1 if self._trips % 4 == 0 else 0)   # hearts every 4th lap, else stars
        # occasional drops along the path, and the move repertoire
        fr, tr, vr = self._cfg["fart"], self._cfg["trick"], self._cfg["vehicle"]
        if fr > 0 and random.random() < 0.004 * fr:
            self._spawn_(0)
        elif fr > 0 and random.random() < 0.0015 * fr:
            self._spawn_(1)
        elif self._jump > 0:
            self._jump -= 1
        elif random.random() < 0.010 * tr:
            self._jump = JUMP_DUR
        elif abs(self._x - w / 2.0) < w * 0.07 and random.random() < 0.06 * tr:
            self._dance = DANCE_DUR
        elif random.random() < 0.006 * tr:
            self._cart = CART_DUR
        elif random.random() < 0.006 * tr:
            self._moon = MOON_DUR
        elif random.random() < 0.006 * tr:
            self._wave = WAVE_DUR
        elif random.random() < 0.006 * tr:
            self._skip = SKIP_DUR
        elif random.random() < 0.006 * tr:
            self._slide = SLIDE_DUR
        elif random.random() < 0.012 * vr:
            self._veh = random.choice(VEH_NAMES); self._veh_t = VEHICLES[self._veh][0]
        elif random.random() < 0.005 * tr:
            self._sprint = SPRINT_DUR
        self.setNeedsDisplay_(True)

    def drawRect_(self, rect):
        try:
            self._render_(rect)
        except Exception:
            import traceback
            try:
                with open(os.path.expanduser("~/Library/Logs/clippy-draw-error.log"), "a") as fh:
                    fh.write(traceback.format_exc() + "\n")
            except Exception:
                pass

    def _render_(self, rect):
        NSColor.clearColor().set()
        NSBezierPath.fillRect_(self.bounds())
        if not self._cfg["enabled"]:
            return
        x, d, p = self._x, self._dir, self._phase
        dancing = self._dance > 0
        cartwheel = self._cart > 0 and not dancing
        moonwalk = self._moon > 0 and not dancing and not cartwheel
        waving = self._wave > 0 and not dancing and not cartwheel and not moonwalk
        sliding = self._slide > 0 and not dancing and not cartwheel and not moonwalk and not waving
        airborne = self._jump > 0 and not dancing and not cartwheel and not moonwalk and not waving and not sliding
        skipping = self._skip > 0 and not (dancing or cartwheel or moonwalk or waving or sliding or airborne)

        def seg(x1, y1, x2, y2, w=LW):
            pa = NSBezierPath.bezierPath(); pa.setLineWidth_(w)
            pa.moveToPoint_((x1, y1)); pa.lineToPoint_((x2, y2)); pa.stroke()

        def fan(ex, ey, vx, vy, n, length, spread):
            mag = math.hypot(vx, vy) or 1.0
            vx, vy = vx / mag, vy / mag
            for i in range(n):
                a = spread * (i - (n - 1) / 2.0)
                ca, sa = math.cos(a), math.sin(a)
                rx, ry = vx * ca - vy * sa, vx * sa + vy * ca
                seg(ex, ey, ex + rx * length, ey + ry * length, LW * 0.8)

        def dot(px, py, r):
            NSBezierPath.bezierPathWithOvalInRect_(NSMakeRect(px - r, py - r, 2 * r, 2 * r)).fill()

        def wheel(wx, wy, r, ang, spokes=4):
            rim = NSBezierPath.bezierPathWithOvalInRect_(NSMakeRect(wx - r, wy - r, 2 * r, 2 * r))
            rim.setLineWidth_(LW); rim.stroke()
            for k in range(spokes):
                a = ang + k * 2 * math.pi / spokes
                seg(wx, wy, wx + math.cos(a) * r, wy + math.sin(a) * r, LW * 0.7)

        def upper(hipx, hipy, shox, shoy, fd):
            seg(hipx, hipy, shox, shoy)
            hcx, hcy = shox + fd * 0.8, shoy + HEADR + 0.3
            hp = NSBezierPath.bezierPathWithOvalInRect_(NSMakeRect(hcx - HEADR, hcy - HEADR, 2 * HEADR, 2 * HEADR))
            hp.setLineWidth_(LW); hp.stroke()
            back = -fd
            for i in range(3):
                sx = hcx - fd * HEADR * 0.2 + (i - 1) * 0.9
                sy = hcy + HEADR * 0.5
                fl = math.sin(p * 1.3 + i * 0.8) * 1.8
                ph = NSBezierPath.bezierPath(); ph.setLineWidth_(LW * 0.9)
                ph.moveToPoint_((sx, sy))
                ph.curveToPoint_controlPoint1_controlPoint2_(
                    (sx + back * (HEADR * 1.5 + i * 0.9), sy + 0.6 + fl),
                    (sx + back * HEADR * 0.6, sy + HEADR * 0.5),
                    (sx + back * HEADR * 1.1, sy + fl * 0.6))
                ph.stroke()
            ex, ey = hcx + fd * HEADR * 0.35, hcy + HEADR * 0.1
            if self._blink > 0:
                seg(ex - 1.0, ey, ex + 1.0, ey, LW * 0.8)
            else:
                NSBezierPath.bezierPathWithOvalInRect_(NSMakeRect(ex - 0.9, ey - 0.9, 1.8, 1.8)).fill()
            return hcx, hcy

        def star(px, py, R, rot, col, alpha):
            pa = NSBezierPath.bezierPath()
            for i in range(10):
                ang = rot + i * math.pi / 5.0
                rad = R if (i % 2 == 0) else R * 0.45
                vx, vy = px + math.cos(ang) * rad, py + math.sin(ang) * rad
                pa.moveToPoint_((vx, vy)) if i == 0 else pa.lineToPoint_((vx, vy))
            pa.closePath()
            NSColor.colorWithCalibratedRed_green_blue_alpha_(col[0], col[1], col[2], alpha).set(); pa.fill()

        def heart(px, py, s, col, alpha):
            NSColor.colorWithCalibratedRed_green_blue_alpha_(col[0], col[1], col[2], alpha).set()
            NSBezierPath.bezierPathWithOvalInRect_(NSMakeRect(px - s, py, s, s)).fill()
            NSBezierPath.bezierPathWithOvalInRect_(NSMakeRect(px, py, s, s)).fill()
            tri = NSBezierPath.bezierPath()
            tri.moveToPoint_((px - s * 0.92, py + s * 0.42))
            tri.lineToPoint_((px + s * 0.92, py + s * 0.42))
            tri.lineToPoint_((px, py - s * 0.85))
            tri.closePath(); tri.fill()

        # particles first (they stay where dropped, fade late)
        for q in self._parts:
            frac = q[4] / float(q[5])
            a = max(0.0, (1.0 - frac) ** 0.7) * 0.9                  # dissipate as it spreads
            grow = 1.0 + 0.7 * frac                                  # gas expands
            if q[10] == 0:
                star(q[0], q[1], 4.0 * grow, q[9], (q[6], q[7], q[8]), a)
            else:
                heart(q[0], q[1], 2.9 * grow, (q[6], q[7], q[8]), a)

        NSColor.colorWithCalibratedRed_green_blue_alpha_(1.0, 0.78, 0.50, 1.0).set()  # light orange
        if dancing:
            cx, yoff = x + math.sin(p * 0.7) * 2.0, abs(math.sin(p)) * 2.5
        elif airborne:
            cx, yoff = x, JUMP_H * math.sin(math.pi * (1.0 - self._jump / float(JUMP_DUR)))
        elif waving:
            cx, yoff = x, abs(math.sin(p)) * 1.0
        elif skipping:
            cx, yoff = x, abs(math.sin(p * 1.15)) * 3.5
        else:
            cx, yoff = x, 0.0
        footY = BASE_Y + yoff
        hipY, shoY = footY + LEG, footY + LEG + TORSO
        headCY = shoY + HEADR + 1
        if sliding:
            hipY = footY + LEG * 0.4
            shoY = hipY + TORSO * 0.7
            headCY = shoY + HEADR + 0.5

        if dancing:
            hlx, hly = cx - ARM * 0.7, shoY + ARM * 0.95 + math.sin(p) * 2.5
            hrx, hry = cx + ARM * 0.7, shoY + ARM * 0.95 - math.sin(p) * 2.5
            kick = math.sin(p) * 3.0
            flx, fly = cx - 4 + kick, footY + max(0.0, math.sin(p)) * 2.0
            frx, fry = cx + 4 + kick, footY + max(0.0, -math.sin(p)) * 2.0
        elif cartwheel:
            hlx, hly, hrx, hry = cx - ARM, shoY + ARM * 0.6, cx + ARM, shoY + ARM * 0.6
            flx, fly, frx, fry = cx - 4.5, footY - 0.5, cx + 4.5, footY - 0.5
        elif moonwalk:
            sl = math.sin(p)
            hlx, hly = cx - ARM * 0.85, shoY + ARM * 0.25 + sl * 1.5
            hrx, hry = cx + ARM * 0.85, shoY + ARM * 0.25 - sl * 1.5
            flx, fly = cx - 4 + sl * 3.5, footY + max(0.0, sl) * 1.5
            frx, fry = cx + 4 + sl * 3.5, footY + max(0.0, -sl) * 1.5
        elif waving:
            hi = math.sin(p * 1.6)
            hlx, hly = cx - ARM * 0.45, shoY - 0.5
            hrx, hry = cx + d * (ARM * 0.5) + hi * 2.5, shoY + ARM * 1.15
            flx, fly, frx, fry = cx - 3, footY, cx + 3, footY
        elif sliding:
            flx, fly = cx + d * 7.0, footY
            frx, fry = cx - d * 2.5, footY + 1.0
            hlx, hly = cx - d * ARM * 0.9, shoY + ARM * 0.5
            hrx, hry = cx - d * ARM * 0.5, shoY + ARM * 0.85
        elif airborne:
            hlx, hly, hrx, hry = cx - ARM * d, shoY + ARM * 0.8, cx + ARM * d, shoY + ARM * 0.8
            flx, fly, frx, fry = cx - 3, footY + 1.5, cx + 3, footY + 1.5
        elif skipping:
            hop = math.sin(p * 1.15)
            hlx, hly = cx - ARM * d * 0.8, shoY + 2.0 + hop * 2.5
            hrx, hry = cx + ARM * d * 0.8, shoY + 2.0 - hop * 2.5
            flx, fly = cx - 3 + hop * 2, footY + max(0.0, hop) * 3.5
            frx, fry = cx + 3 - hop * 2, footY + max(0.0, -hop) * 3.5
        else:
            wv = math.sin(p) * 3.5
            hlx, hly = cx - ARM * d, shoY + 1.5 + wv
            hrx, hry = cx + ARM * d, shoY + 2.5 - wv
            gait = math.sin(p) * (5.5 if self._sprint > 0 else 4.0)
            flx, fly, frx, fry = cx - 4 + gait, footY, cx + 4 - gait, footY

        def draw_figure():
            seg(cx, hipY, cx, shoY)
            hp = NSBezierPath.bezierPathWithOvalInRect_(NSMakeRect(cx - HEADR, headCY - HEADR, 2 * HEADR, 2 * HEADR))
            hp.setLineWidth_(LW); hp.stroke()
            back = -d
            for i in range(4):
                sx = cx - d * HEADR * 0.25 + (i - 1.5) * 0.9
                sy = headCY + HEADR * 0.55
                flutter = math.sin(p * 1.3 + i * 0.8) * 2.2
                tipx, tipy = sx + back * (HEADR * 1.7 + i * 1.1), sy + 0.8 + flutter
                ph = NSBezierPath.bezierPath(); ph.setLineWidth_(LW * 0.9)
                ph.moveToPoint_((sx, sy))
                ph.curveToPoint_controlPoint1_controlPoint2_(
                    (tipx, tipy), (sx + back * HEADR * 0.6, sy + HEADR * 0.55), (sx + back * HEADR * 1.3, sy + flutter * 0.6))
                ph.stroke()
            ex0, ey0 = cx + d * HEADR * 0.35, headCY + HEADR * 0.15
            if self._blink > 0:
                seg(ex0 - 1.2, ey0, ex0 + 1.2, ey0, LW * 0.8)
            else:
                NSBezierPath.bezierPathWithOvalInRect_(NSMakeRect(ex0 - 0.95, ey0 - 0.95, 1.9, 1.9)).fill()
            seg(cx, shoY, hlx, hly); fan(hlx, hly, hlx - cx, hly - shoY, 3, 4.8, 0.5)
            seg(cx, shoY, hrx, hry); fan(hrx, hry, hrx - cx, hry - shoY, 3, 4.8, 0.5)
            seg(cx, hipY, flx, fly); fan(flx, fly, flx - cx, fly - hipY, 3, 4.0, 0.5)
            seg(cx, hipY, frx, fry); fan(frx, fry, frx - cx, fry - hipY, 3, 4.0, 0.5)

        def draw_bike():
            wheelCY = footY + WHEEL_R
            WB = WHEEL_R * 2.6
            rx, fx = cx - WB / 2.0, cx + WB / 2.0
            bbx, bby = cx, wheelCY
            seatx, seaty = cx - d * 2.0, wheelCY + 5.5
            barx, bary = fx - d * 1.0, wheelCY + 6.0
            wheelAng = p * 0.9 * d
            for wxc in (rx, fx):
                rim = NSBezierPath.bezierPathWithOvalInRect_(NSMakeRect(wxc - WHEEL_R, wheelCY - WHEEL_R, 2 * WHEEL_R, 2 * WHEEL_R))
                rim.setLineWidth_(LW); rim.stroke()
                for k in range(4):
                    ang = wheelAng + k * math.pi / 2.0
                    seg(wxc, wheelCY, wxc + math.cos(ang) * WHEEL_R, wheelCY + math.sin(ang) * WHEEL_R, LW * 0.7)
            seg(rx, wheelCY, bbx, bby)
            seg(bbx, bby, seatx, seaty)
            seg(seatx, seaty, rx, wheelCY)
            seg(seatx, seaty, barx, bary)
            seg(bbx, bby, barx, bary)
            seg(barx, bary, fx, wheelCY)
            seg(seatx - d * 1.2, seaty, seatx + d * 0.6, seaty, LW)
            seg(barx - d * 0.4, bary, barx + d * 1.4, bary, LW)
            hipx, hipy = seatx, seaty + 0.5
            shox, shoy = seatx + d * 2.2, seaty + 4.5
            seg(hipx, hipy, shox, shoy)
            hcx, hcy = shox + d * 1.0, shoy + HEADR + 0.4
            hp = NSBezierPath.bezierPathWithOvalInRect_(NSMakeRect(hcx - HEADR, hcy - HEADR, 2 * HEADR, 2 * HEADR))
            hp.setLineWidth_(LW); hp.stroke()
            back = -d
            for i in range(3):
                sx = hcx - d * HEADR * 0.2 + (i - 1) * 0.9
                sy = hcy + HEADR * 0.5
                flutter = math.sin(p * 1.3 + i * 0.8) * 2.0
                ph = NSBezierPath.bezierPath(); ph.setLineWidth_(LW * 0.9)
                ph.moveToPoint_((sx, sy))
                ph.curveToPoint_controlPoint1_controlPoint2_(
                    (sx + back * (HEADR * 1.6 + i * 1.0), sy + 0.6 + flutter),
                    (sx + back * HEADR * 0.6, sy + HEADR * 0.5),
                    (sx + back * HEADR * 1.2, sy + flutter * 0.6))
                ph.stroke()
            seg(shox, shoy, barx, bary + 0.5)
            fan(barx, bary + 0.5, barx - shox, bary - shoy, 3, 3.0, 0.5)
            for off in (0.0, math.pi):
                px = bbx + math.cos(wheelAng + off) * 2.6
                py = bby + math.sin(wheelAng + off) * 2.6
                seg(hipx, hipy, px, py)
                fan(px, py, px - hipx, py - hipy, 3, 2.6, 0.5)
            ex0, ey0 = hcx + d * HEADR * 0.35, hcy + HEADR * 0.1
            if self._blink > 0:
                seg(ex0 - 1.0, ey0, ex0 + 1.0, ey0, LW * 0.8)
            else:
                NSBezierPath.bezierPathWithOvalInRect_(NSMakeRect(ex0 - 0.9, ey0 - 0.9, 1.8, 1.8)).fill()

        def draw_canoe():
            waterY = footY + 1.0
            half = WHEEL_R * 2.4
            belly = waterY - 2.0
            lt = (cx - half, waterY + 2.0)
            rt = (cx + half, waterY + 2.0)
            hull = NSBezierPath.bezierPath(); hull.setLineWidth_(LW)
            hull.moveToPoint_(lt)
            hull.curveToPoint_controlPoint1_controlPoint2_(rt, (cx - half * 0.4, belly), (cx + half * 0.4, belly))
            hull.stroke()
            seg(lt[0], lt[1], rt[0], rt[1], LW)
            seg(cx - half * 0.5, waterY + 2.0, cx - half * 0.5, waterY + 0.2, LW * 0.7)
            seg(cx + half * 0.5, waterY + 2.0, cx + half * 0.5, waterY + 0.2, LW * 0.7)
            hipx, hipy = cx - d * 1.0, waterY + 2.5
            shox, shoy = hipx + d * 1.2, hipy + 5.0
            seg(hipx, hipy, shox, shoy)
            hcx, hcy = shox + d * 0.6, shoy + HEADR + 0.4
            hp = NSBezierPath.bezierPathWithOvalInRect_(NSMakeRect(hcx - HEADR, hcy - HEADR, 2 * HEADR, 2 * HEADR))
            hp.setLineWidth_(LW); hp.stroke()
            back = -d
            for i in range(3):
                sx = hcx - d * HEADR * 0.2 + (i - 1) * 0.9
                sy = hcy + HEADR * 0.5
                flutter = math.sin(p * 1.3 + i * 0.8) * 1.8
                ph = NSBezierPath.bezierPath(); ph.setLineWidth_(LW * 0.9)
                ph.moveToPoint_((sx, sy))
                ph.curveToPoint_controlPoint1_controlPoint2_(
                    (sx + back * (HEADR * 1.5 + i * 0.9), sy + 0.6 + flutter),
                    (sx + back * HEADR * 0.6, sy + HEADR * 0.5),
                    (sx + back * HEADR * 1.1, sy + flutter * 0.6))
                ph.stroke()
            sweep = math.sin(p * 0.55)
            theta = sweep * 1.0
            ddx, ddy = d * math.sin(theta), -math.cos(theta)
            gx, gy = shox + d * 1.0, shoy + 1.0
            PL = 9.0
            lowh = (gx + ddx * PL * 0.45, gy + ddy * PL * 0.45)
            tip = (gx + ddx * PL, gy + ddy * PL)
            seg(gx, gy, tip[0], tip[1], LW)
            bperp = (-ddy, ddx)
            mid = (gx + ddx * PL * 0.72, gy + ddy * PL * 0.72)
            b1 = (tip[0] + bperp[0] * 1.7, tip[1] + bperp[1] * 1.7)
            b2 = (tip[0] - bperp[0] * 1.7, tip[1] - bperp[1] * 1.7)
            blade = NSBezierPath.bezierPath(); blade.setLineWidth_(LW)
            blade.moveToPoint_(mid); blade.lineToPoint_(b1); blade.lineToPoint_(b2); blade.lineToPoint_(mid); blade.stroke()
            seg(shox, shoy, gx, gy)
            seg(shox, shoy, lowh[0], lowh[1])
            ex0, ey0 = hcx + d * HEADR * 0.35, hcy + HEADR * 0.1
            if self._blink > 0:
                seg(ex0 - 1.0, ey0, ex0 + 1.0, ey0, LW * 0.8)
            else:
                NSBezierPath.bezierPathWithOvalInRect_(NSMakeRect(ex0 - 0.9, ey0 - 0.9, 1.8, 1.8)).fill()

        def draw_unicycle():
            wy = footY + WHEEL_R; ang = p * 0.9 * d
            wheel(cx, wy, WHEEL_R, ang)
            seaty = wy + 5.0
            seg(cx, wy, cx, seaty); seg(cx - 2.0, seaty, cx + 2.0, seaty, LW)
            hipx, hipy = cx, seaty + 0.5
            shox, shoy = cx + d * 0.5, seaty + 4.5
            upper(hipx, hipy, shox, shoy, d)
            wv = math.sin(p) * 2.5
            seg(shox, shoy, shox - ARM, shoy + 2.0 + wv); fan(shox - ARM, shoy + 2.0 + wv, -ARM, 2.0, 3, 3.0, 0.5)
            seg(shox, shoy, shox + ARM, shoy + 2.0 - wv); fan(shox + ARM, shoy + 2.0 - wv, ARM, 2.0, 3, 3.0, 0.5)
            for off in (0.0, math.pi):
                px = cx + math.cos(ang + off) * 2.6; py = wy + math.sin(ang + off) * 2.6
                seg(hipx, hipy, px, py); fan(px, py, px - hipx, py - hipy, 3, 2.4, 0.5)

        def draw_skateboard():
            deckY = footY + 2.0; ang = p * 1.4 * d; half = 6.0
            seg(cx - half, deckY, cx + half, deckY, LW * 1.3)
            seg(cx - half, deckY, cx - half - 1.2, deckY + 1.4, LW)
            seg(cx + half, deckY, cx + half + 1.2, deckY + 1.4, LW)
            dot(cx - half * 0.6, footY + 0.8, 1.1); dot(cx + half * 0.6, footY + 0.8, 1.1)
            hipx, hipy = cx - d * 0.5, deckY + 7.0
            shox, shoy = hipx + d * 1.0, hipy + TORSO
            upper(hipx, hipy, shox, shoy, d)
            seg(hipx, hipy, cx - 3.0, deckY); seg(hipx, hipy, cx + 3.0, deckY)
            fan(cx - 3.0, deckY, -2, -3, 3, 2.2, 0.5); fan(cx + 3.0, deckY, 2, -3, 3, 2.2, 0.5)
            sw = math.sin(p * 1.2) * 2.0
            seg(shox, shoy, shox + d * ARM, shoy + 1.0 + sw); fan(shox + d * ARM, shoy + 1.0 + sw, d * ARM, 1.0, 3, 2.6, 0.5)
            seg(shox, shoy, shox - d * ARM * 0.7, shoy + 1.5 - sw); fan(shox - d * ARM * 0.7, shoy + 1.5 - sw, -d * ARM, 1.0, 3, 2.6, 0.5)

        def draw_pennyfarthing():
            fr = 6.5; rr = 2.2; ang = p * 0.7 * d
            fxc = cx + d * 3.0; rxc = cx - d * 8.0
            fwy = footY + fr; rwy = footY + rr
            wheel(fxc, fwy, fr, ang); wheel(rxc, rwy, rr, ang * 1.6)
            seatx, seaty = fxc, fwy + 1.5
            seg(rxc, rwy, seatx, seaty); seg(fxc, fwy, seatx, seaty)
            barx, bary = fxc + d * 1.5, seaty + 1.5
            seg(seatx, seaty, barx, bary); seg(barx - d * 0.3, bary, barx + d * 1.2, bary, LW)
            hipx, hipy = seatx, seaty + 0.5
            shox, shoy = seatx + d * 1.0, seaty + 4.5
            upper(hipx, hipy, shox, shoy, d)
            seg(shox, shoy, barx, bary + 0.3); fan(barx, bary + 0.3, barx - shox, bary - shoy, 3, 2.6, 0.5)
            for off in (0.0, math.pi):
                px = fxc + math.cos(ang + off) * 2.4; py = fwy + math.sin(ang + off) * 2.4
                seg(hipx, hipy, px, py); fan(px, py, px - hipx, py - hipy, 3, 2.4, 0.5)

        def draw_scooter():
            deckY = footY + 1.6; half = 5.0
            rxc = cx - d * 4.0; fxc = cx + d * 5.0
            dot(rxc, footY + 0.9, 1.1); dot(fxc, footY + 0.9, 1.1)
            seg(rxc, deckY, fxc - d * 0.5, deckY, LW * 1.2)
            colx = fxc; topy = deckY + 11.0
            seg(colx, footY + 0.9, colx, topy)
            seg(colx - 1.5, topy, colx + 1.5, topy, LW)
            hipx, hipy = cx - d * 0.5, deckY + 7.0
            shox, shoy = hipx + d * 1.0, hipy + TORSO
            upper(hipx, hipy, shox, shoy, d)
            kick = math.sin(p * 1.2) * 3.0
            seg(hipx, hipy, cx - d * 1.0, deckY); fan(cx - d * 1.0, deckY, 0, -3, 3, 2.2, 0.5)
            seg(hipx, hipy, cx - d * 4.0 - kick, footY + 1.0); fan(cx - d * 4.0 - kick, footY + 1.0, -d, -2, 3, 2.2, 0.5)
            seg(shox, shoy, colx, topy); fan(colx, topy, colx - shox, topy - shoy, 3, 2.4, 0.5)

        def draw_kayak():
            waterY = footY + 1.0; half = WHEEL_R * 2.2; belly = waterY - 1.5
            lt = (cx - half, waterY + 1.5); rt = (cx + half, waterY + 1.5)
            hull = NSBezierPath.bezierPath(); hull.setLineWidth_(LW); hull.moveToPoint_(lt)
            hull.curveToPoint_controlPoint1_controlPoint2_(rt, (cx - half * 0.4, belly), (cx + half * 0.4, belly)); hull.stroke()
            seg(lt[0], lt[1], rt[0], rt[1], LW)
            hipx, hipy = cx, waterY + 2.2
            shox, shoy = cx + d * 0.4, hipy + 4.8
            upper(hipx, hipy, shox, shoy, d)
            ang = math.sin(p * 0.8) * 0.7
            cxp, cyp = shox, shoy + 1.0; PL = 7.0
            e1 = (cxp + math.cos(ang) * PL, cyp + math.sin(ang) * PL)
            e2 = (cxp - math.cos(ang) * PL, cyp - math.sin(ang) * PL)
            seg(e1[0], e1[1], e2[0], e2[1], LW)
            perp = (-math.sin(ang), math.cos(ang))
            for e in (e1, e2):
                seg(e[0] - perp[0] * 1.6, e[1] - perp[1] * 1.6, e[0] + perp[0] * 1.6, e[1] + perp[1] * 1.6, LW)
            seg(shox, shoy, cxp + math.cos(ang) * 2.5, cyp + math.sin(ang) * 2.5)
            seg(shox, shoy, cxp - math.cos(ang) * 2.5, cyp - math.sin(ang) * 2.5)

        def draw_rowboat():
            waterY = footY + 1.0; half = WHEEL_R * 2.2
            seg(cx - half, waterY + 2.5, cx + half, waterY + 2.5, LW)
            seg(cx - half, waterY + 2.5, cx - half + 1.5, waterY - 1.5, LW)
            seg(cx + half, waterY + 2.5, cx + half - 1.5, waterY - 1.5, LW)
            seg(cx - half + 1.5, waterY - 1.5, cx + half - 1.5, waterY - 1.5, LW)
            fd = -d
            sweep = math.sin(p * 0.5)
            hipx, hipy = cx, waterY + 3.0
            shox, shoy = cx + fd * (1.0 + sweep), hipy + 4.8
            upper(hipx, hipy, shox, shoy, fd)
            handx, handy = shox + fd * 1.0, shoy
            bladex = cx + fd * (7.0 + sweep * 3.0); bladey = waterY - 0.5
            seg(handx, handy, bladex, bladey, LW)
            seg(bladex - 0.8, bladey - 0.8, bladex + 0.8, bladey + 0.8, LW)
            seg(shox, shoy, handx, handy)
            seg(hipx, hipy, cx + d * 2.0, waterY + 2.0)

        def draw_surfboard():
            waveY = footY + 0.5
            wv = NSBezierPath.bezierPath(); wv.setLineWidth_(LW * 0.9)
            wv.moveToPoint_((cx - 14, waveY + 1))
            wv.curveToPoint_controlPoint1_controlPoint2_((cx + 14, waveY + 1), (cx - 6, waveY + 4 + math.sin(p) * 1.5), (cx + 6, waveY - 2))
            wv.stroke()
            boardY = footY + 2.5
            seg(cx - d * 7, boardY - 1.5, cx + d * 7, boardY + 1.5, LW * 1.3)
            hipx, hipy = cx, boardY + 6.0
            shox, shoy = hipx + d * 0.8, hipy + TORSO * 0.9
            upper(hipx, hipy, shox, shoy, d)
            seg(hipx, hipy, cx - d * 3.0, boardY); seg(hipx, hipy, cx + d * 3.0, boardY + 1.0)
            sw = math.sin(p * 1.1) * 2.5
            seg(shox, shoy, shox - d * ARM, shoy + 2.0 + sw); fan(shox - d * ARM, shoy + 2.0 + sw, -d * ARM, 1.5, 3, 2.6, 0.5)
            seg(shox, shoy, shox + d * ARM, shoy + 1.5 - sw); fan(shox + d * ARM, shoy + 1.5 - sw, d * ARM, 1.5, 3, 2.6, 0.5)

        def draw_jetpack():
            bob = math.sin(p * 0.6) * 1.5
            hipx, hipy = cx, footY + LEG + 4.0 + bob
            shox, shoy = cx + d * 0.5, hipy + TORSO
            upper(hipx, hipy, shox, shoy, d)
            bx = cx - d * 2.2
            seg(bx, hipy + 1, bx, shoy + 1, LW * 1.4)
            NSColor.colorWithCalibratedRed_green_blue_alpha_(1.0, 0.55, 0.1, 0.9).set()
            for nz in (bx - 1.0, bx + 1.0):
                flen = 3.0 + random.uniform(0, 3.0)
                fl = NSBezierPath.bezierPath(); fl.moveToPoint_((nz - 1.0, hipy))
                fl.lineToPoint_((nz, hipy - flen)); fl.lineToPoint_((nz + 1.0, hipy)); fl.closePath(); fl.fill()
            NSColor.colorWithCalibratedRed_green_blue_alpha_(1.0, 0.9, 0.2, 0.9).set()
            for nz in (bx - 1.0, bx + 1.0):
                flen = 1.5 + random.uniform(0, 1.5)
                fl = NSBezierPath.bezierPath(); fl.moveToPoint_((nz - 0.5, hipy))
                fl.lineToPoint_((nz, hipy - flen)); fl.lineToPoint_((nz + 0.5, hipy)); fl.closePath(); fl.fill()
            NSColor.colorWithCalibratedRed_green_blue_alpha_(1.0, 0.78, 0.50, 1.0).set()
            seg(shox, shoy, shox + d * ARM, shoy + 2.0); fan(shox + d * ARM, shoy + 2.0, d * ARM, 1.5, 3, 2.6, 0.5)
            seg(shox, shoy, shox - d * ARM * 0.6, shoy + 1.0); fan(shox - d * ARM * 0.6, shoy + 1.0, -d * ARM, 1.0, 3, 2.6, 0.5)
            seg(hipx, hipy, cx - d * 1.5, footY + 2.0 + bob); fan(cx - d * 1.5, footY + 2.0 + bob, -d, -3, 3, 2.4, 0.5)
            seg(hipx, hipy, cx + d * 1.0, footY + 1.0 + bob); fan(cx + d * 1.0, footY + 1.0 + bob, d, -3, 3, 2.4, 0.5)

        def draw_balloon():
            bob = math.sin(p * 0.4) * 1.5
            baseY = footY + 0.5 + bob
            seg(cx - 2.5, baseY, cx + 2.5, baseY, LW)
            seg(cx - 2.5, baseY, cx - 2.5, baseY + 3.0, LW)
            seg(cx + 2.5, baseY, cx + 2.5, baseY + 3.0, LW)
            seg(cx - 2.5, baseY + 3.0, cx + 2.5, baseY + 3.0, LW)
            envCY = footY + 18.0 + bob; envR = 4.6
            env = NSBezierPath.bezierPathWithOvalInRect_(NSMakeRect(cx - envR, envCY - envR, 2 * envR, 2 * envR)); env.setLineWidth_(LW); env.stroke()
            seg(cx - 2.5, baseY + 3.0, cx - envR * 0.6, envCY - envR * 0.9)
            seg(cx + 2.5, baseY + 3.0, cx + envR * 0.6, envCY - envR * 0.9)
            hipx, hipy = cx, baseY + 3.0
            shox, shoy = cx + d * 0.4, hipy + 3.5
            upper(hipx, hipy, shox, shoy, d)
            wv = math.sin(p * 1.5) * 2.0
            seg(shox, shoy, shox + d * ARM * 0.8, shoy + 2.5 + wv); fan(shox + d * ARM * 0.8, shoy + 2.5 + wv, d * ARM, 1.5, 3, 2.4, 0.5)

        def draw_helicopter():
            bob = math.sin(p * 0.5) * 1.2
            hipx, hipy = cx, footY + LEG + bob
            shox, shoy = cx + d * 0.4, hipy + TORSO
            hcx, hcy = upper(hipx, hipy, shox, shoy, d)
            cap = NSBezierPath.bezierPath(); cap.setLineWidth_(LW)
            cap.appendBezierPathWithArcWithCenter_radius_startAngle_endAngle_((hcx, hcy + HEADR * 0.4), HEADR * 0.9, 0, 180); cap.stroke()
            propY = hcy + HEADR + 2.5
            seg(hcx, hcy + HEADR, hcx, propY, LW * 0.8)
            pa = p * 3.0; pl = 4.0
            seg(hcx - math.cos(pa) * pl, propY - math.sin(pa) * pl * 0.4, hcx + math.cos(pa) * pl, propY + math.sin(pa) * pl * 0.4, LW)
            seg(hipx, hipy, cx - d * 1.0, footY + 1.0 + bob); fan(cx - d * 1.0, footY + 1.0 + bob, 0, -3, 3, 2.4, 0.5)
            seg(hipx, hipy, cx + d * 1.5, footY + 2.0 + bob); fan(cx + d * 1.5, footY + 2.0 + bob, 0, -3, 3, 2.4, 0.5)
            seg(shox, shoy, shox - d * ARM * 0.6, shoy + 2.0); seg(shox, shoy, shox + d * ARM * 0.6, shoy + 2.0)

        def draw_hangglider():
            bob = math.sin(p * 0.4) * 1.2
            wingCY = footY + 18.5 + bob
            lw_ = cx - d * 9.0; rw_ = cx + d * 9.0
            apex = (cx + d * 1.0, wingCY - 3.0)
            seg(lw_, wingCY, rw_, wingCY, LW)
            seg(lw_, wingCY, apex[0], apex[1], LW); seg(rw_, wingCY, apex[0], apex[1], LW)
            seg(cx, wingCY, apex[0], apex[1], LW * 0.8)
            barY = wingCY - 7.5
            seg(apex[0], apex[1], cx - 1.5, barY, LW * 0.8); seg(apex[0], apex[1], cx + 1.5, barY, LW * 0.8)
            seg(cx - 1.5, barY, cx + 1.5, barY, LW)
            chestx, chesty = cx + d * 1.5, barY - 1.5
            hipx2, hipy2 = cx - d * 4.5, barY - 0.5
            seg(chestx, chesty, hipx2, hipy2, LW)
            hcx, hcy = chestx + d * 2.4, chesty - 0.3
            hp = NSBezierPath.bezierPathWithOvalInRect_(NSMakeRect(hcx - HEADR, hcy - HEADR, 2 * HEADR, 2 * HEADR)); hp.setLineWidth_(LW); hp.stroke()
            exx, eyy = hcx + d * HEADR * 0.35, hcy
            if self._blink > 0: seg(exx - 1.0, eyy, exx + 1.0, eyy, LW * 0.8)
            else: NSBezierPath.bezierPathWithOvalInRect_(NSMakeRect(exx - 0.9, eyy - 0.9, 1.8, 1.8)).fill()
            seg(chestx, chesty, cx - 1.5, barY); seg(chestx, chesty, cx + 1.5, barY)
            seg(hipx2, hipy2, hipx2 - d * 3.0, hipy2 + 0.5); fan(hipx2 - d * 3.0, hipy2 + 0.5, -d, 0, 3, 2.2, 0.5)
            seg(hipx2, hipy2, hipx2 - d * 3.0, hipy2 - 1.0); fan(hipx2 - d * 3.0, hipy2 - 1.0, -d, 0, 3, 2.2, 0.5)

        def draw_pogo():
            bounce = abs(math.sin(p * 0.45)); by = footY + bounce * 4.0
            handY = by + 12.0
            seg(cx, by + 0.5, cx, handY, LW * 1.2)
            seg(cx - 2.0, handY, cx + 2.0, handY, LW)
            seg(cx - 2.0, by + 3.0, cx + 2.0, by + 3.0, LW)
            gap = max(0.5, bounce * 3.0)
            zz = NSBezierPath.bezierPath(); zz.setLineWidth_(LW * 0.8); zz.moveToPoint_((cx, footY))
            for i in range(1, 4):
                zz.lineToPoint_((cx + (1.6 if i % 2 else -1.6), footY + gap * i / 3.0))
            zz.lineToPoint_((cx, footY + gap)); zz.stroke()
            hipx, hipy = cx, by + 3.0 + LEG
            shox, shoy = cx + d * 0.4, hipy + TORSO
            upper(hipx, hipy, shox, shoy, d)
            seg(hipx, hipy, cx - 1.8, by + 3.0); seg(hipx, hipy, cx + 1.8, by + 3.0)
            seg(shox, shoy, cx - 1.5, handY); seg(shox, shoy, cx + 1.5, handY)

        def draw_horse():
            bob = abs(math.sin(p * 0.8)) * 1.5
            backY = footY + 7.0 + bob
            hindx = cx - d * 7.0; frontx = cx + d * 7.0
            seg(hindx, backY, frontx, backY, LW * 1.3)
            bel = NSBezierPath.bezierPath(); bel.setLineWidth_(LW); bel.moveToPoint_((hindx, backY))
            bel.curveToPoint_controlPoint1_controlPoint2_((frontx, backY), (hindx + d * 2, backY - 5), (frontx - d * 2, backY - 5)); bel.stroke()
            headx, heady = frontx + d * 3.5, backY + 3.0
            seg(frontx, backY, headx, heady, LW * 1.2)
            seg(headx, heady, headx + d * 2.5, heady - 1.0, LW * 1.2)
            seg(headx, heady, headx + d * 0.5, heady + 1.5, LW * 0.8)
            tl = NSBezierPath.bezierPath(); tl.setLineWidth_(LW); fl = math.sin(p * 1.2) * 2.0
            tl.moveToPoint_((hindx, backY)); tl.curveToPoint_controlPoint1_controlPoint2_((hindx - d * 4, backY - 5 + fl), (hindx - d * 2, backY + 1), (hindx - d * 4, backY - 1 + fl)); tl.stroke()
            tops = [hindx + d * 1.0, hindx + d * 2.0, frontx - d * 2.0, frontx - d * 1.0]
            for i, lx in enumerate(tops):
                ph = p * 0.8 + i * 1.4; sw = math.sin(ph)
                footx = lx + d * sw * 3.0; footy = footY + max(0.0, math.cos(ph)) * 3.0
                kneex = (lx + footx) / 2.0; kneey = (backY - 5 + footy) / 2.0
                seg(lx, backY - 4, kneex, kneey, LW); seg(kneex, kneey, footx, footy, LW)
            rb = math.sin(p * 0.8) * 1.5
            hipx, hipy = cx - d * 0.5, backY + 1.0 + max(0.0, rb)
            shox, shoy = hipx + d * 1.0, hipy + TORSO * 0.9
            upper(hipx, hipy, shox, shoy, d)
            seg(hipx, hipy, frontx - d * 2.0, backY)
            seg(shox, shoy, headx, heady + 1.0)

        def draw_spacehopper():
            bounce = abs(math.sin(p * 0.5)); by = footY + bounce * 3.5
            squish = 1.0 - (1.0 - bounce) * 0.25; ballR = 4.5
            rh = ballR * squish
            ball = NSBezierPath.bezierPathWithOvalInRect_(NSMakeRect(cx - ballR, by, 2 * ballR, 2 * rh)); ball.setLineWidth_(LW); ball.stroke()
            topY = by + 2 * rh
            seg(cx - 1.5, topY, cx - 2.8, topY + 2.5, LW); seg(cx + 1.5, topY, cx + 2.8, topY + 2.5, LW)
            hipx, hipy = cx, topY - 1.0
            shox, shoy = cx + d * 0.4, hipy + TORSO
            upper(hipx, hipy, shox, shoy, d)
            seg(hipx, hipy, cx - ballR, by + rh); seg(hipx, hipy, cx + ballR, by + rh)
            seg(shox, shoy, cx - 2.8, topY + 2.5); seg(shox, shoy, cx + 2.8, topY + 2.5)

        def draw_carpet():
            bob = math.sin(p * 0.4) * 1.5; y0 = footY + 4.0 + bob; n = 8; L = 18.0
            top = NSBezierPath.bezierPath(); top.setLineWidth_(LW)
            bot = NSBezierPath.bezierPath(); bot.setLineWidth_(LW)
            for i in range(n + 1):
                fx = cx - L / 2.0 + L * i / n; rip = math.sin(p * 0.8 + i * 0.7) * 1.2
                (top.moveToPoint_ if i == 0 else top.lineToPoint_)((fx, y0 + 1.2 + rip))
                (bot.moveToPoint_ if i == 0 else bot.lineToPoint_)((fx, y0 - 0.6 + rip))
            top.stroke(); bot.stroke()
            for tx in (cx - L / 2.0, cx + L / 2.0):
                seg(tx, y0 - 0.6, tx, y0 - 2.0, LW * 0.7)
            hipx, hipy = cx, y0 + 1.5
            shox, shoy = cx + d * 0.4, hipy + TORSO
            upper(hipx, hipy, shox, shoy, d)
            seg(hipx, hipy, cx - d * 3.0, y0 + 1.0); seg(hipx, hipy, cx + d * 2.0, y0 + 1.0)
            wv = math.sin(p * 1.4) * 2.0
            seg(shox, shoy, shox + d * ARM * 0.8, shoy + 2.0 + wv); fan(shox + d * ARM * 0.8, shoy + 2.0 + wv, d * ARM, 1.5, 3, 2.4, 0.5)
            seg(shox, shoy, shox - d * ARM * 0.5, shoy + 1.5)

        def draw_swim():
            surfY = footY + 1.0; bodyY = footY + 3.0
            shox, shoy = cx + d * 3.0, bodyY
            hipx, hipy = cx - d * 4.0, bodyY - 0.5
            seg(shox, shoy, hipx, hipy, LW * 1.2)
            turn = math.sin(p * 0.5)
            hcx, hcy = shox + d * 2.2, shoy + 0.8 + abs(turn) * 1.2
            hp = NSBezierPath.bezierPathWithOvalInRect_(NSMakeRect(hcx - HEADR * 0.9, hcy - HEADR * 0.9, 1.8 * HEADR, 1.8 * HEADR)); hp.setLineWidth_(LW); hp.stroke()
            seg(hcx - d * HEADR * 0.7, hcy + HEADR * 0.5, hcx - d * HEADR * 1.7, hcy + HEADR * 0.7, LW * 0.9)
            exx, eyy = hcx + d * HEADR * 0.3, hcy + HEADR * 0.1
            if self._blink > 0: seg(exx - 0.9, eyy, exx + 0.9, eyy, LW * 0.8)
            else: NSBezierPath.bezierPathWithOvalInRect_(NSMakeRect(exx - 0.8, eyy - 0.8, 1.6, 1.6)).fill()
            R = 6.0
            for off in (0.0, math.pi):
                a = p * 0.9 + off
                tipx = shox + d * math.cos(a) * R; tipy = shoy + math.sin(a) * R
                seg(shox, shoy, tipx, tipy, LW); fan(tipx, tipy, tipx - shox, tipy - shoy, 3, 2.4, 0.5)
            for k in (0, 1):
                fk = math.sin(p * 2.0 + k * math.pi) * 1.8
                footx = hipx - d * 4.0; footy = hipy + fk
                seg(hipx, hipy, footx, footy, LW); fan(footx, footy, -d, fk, 3, 2.0, 0.5)
            for rxo in (-8, 0, 8):
                seg(cx + rxo - 1.5, surfY, cx + rxo + 1.5, surfY, LW * 0.6)

        if self._veh:
            {
                'bike': draw_bike, 'unicycle': draw_unicycle, 'skateboard': draw_skateboard,
                'pennyfarthing': draw_pennyfarthing, 'scooter': draw_scooter,
                'canoe': draw_canoe, 'kayak': draw_kayak, 'rowboat': draw_rowboat, 'surfboard': draw_surfboard, 'swim': draw_swim,
                'jetpack': draw_jetpack, 'balloon': draw_balloon, 'helicopter': draw_helicopter,
                'hangglider': draw_hangglider, 'pogo': draw_pogo, 'horse': draw_horse,
                'spacehopper': draw_spacehopper, 'carpet': draw_carpet,
            }.get(self._veh, draw_figure)()
        elif cartwheel:
            ctx = NSGraphicsContext.currentContext(); ctx.saveGraphicsState()
            ang = (1.0 - self._cart / float(CART_DUR)) * 360.0 * -d
            rotcy = footY + LEG + TORSO * 0.45
            t = NSAffineTransform.transform()
            t.translateXBy_yBy_(cx, rotcy); t.rotateByDegrees_(ang); t.translateXBy_yBy_(-cx, -rotcy); t.concat()
            draw_figure(); ctx.restoreGraphicsState()
        else:
            draw_figure()


class Runner(NSObject):
    def initWithCfg_(self, cfg):
        self = objc.super(Runner, self).init()
        if self is None:
            return None
        scr = NSScreen.mainScreen().frame()
        Wd = scr.size.width
        x0, w = Wd * GAP_L, Wd * (GAP_R - GAP_L)
        self.win = NSWindow.alloc().initWithContentRect_styleMask_backing_defer_(
            NSMakeRect(x0, scr.size.height - WIN_H, w, WIN_H), NSWindowStyleMaskBorderless, NSBackingStoreBuffered, False)
        self.win.setOpaque_(False)
        self.win.setBackgroundColor_(NSColor.clearColor())
        self.win.setLevel_(NSStatusWindowLevel)
        self.win.setIgnoresMouseEvents_(True)
        self.win.setCollectionBehavior_(
            NSWindowCollectionBehaviorCanJoinAllSpaces | NSWindowCollectionBehaviorStationary)
        self.view = RunnerView.alloc().initWithFrame_(NSMakeRect(0, 0, w, WIN_H))
        self.win.setContentView_(self.view)
        self.view._cfg = cfg
        self.win.orderFrontRegardless()
        self.timer = NSTimer.scheduledTimerWithTimeInterval_target_selector_userInfo_repeats_(
            0.04, self, b"tick:", None, True)
        return self

    def tick_(self, _):
        self.view.advance()


def make_overlay(cfg):
    """Create the click-through overlay window + animation timer and return the Runner.
    Hold a reference to the result so it is not garbage-collected."""
    return Runner.alloc().initWithCfg_(cfg)
