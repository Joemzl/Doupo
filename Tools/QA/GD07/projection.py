"""Static projection for CL-11. World axes here are right, forward, up."""
import sys
from math import exp, atan2, cos, degrees, hypot, radians, sin, tan


def camera(d, arm, shoulder, pivot, pitch, orbit, lock, limit_pitch=False):
    yaw = radians(orbit)
    tilt = radians(pitch)
    x = shoulder * cos(yaw) - arm * cos(tilt) * sin(yaw)
    y = -shoulder * sin(yaw) - arm * cos(tilt) * cos(yaw)
    z = pivot - arm * sin(tilt)
    if lock:
        yaw = atan2(-x, d-y)
        tilt = atan2(100-z, hypot(x, d-y))
        if limit_pitch:
            tilt = radians(min(-10, max(-13, degrees(tilt))))

    def project(forward, up):
        axial = -x*sin(yaw) + (forward-y)*cos(yaw)
        side = -x*cos(yaw) - (forward-y)*sin(yaw)
        vertical = (up-z)*cos(tilt) - axial*sin(tilt)
        depth = axial*cos(tilt) + (up-z)*sin(tilt)
        k = 50 / (depth * tan(radians(34)))
        return 50 + k*side, 50 - k*vertical*888/500

    head = project(0, 155)[0]
    post = project(d, 130)[0]
    surface = project(d - 18.4, 130)[0]
    foot = project(0, 0)[1]
    return [head, post, post-head, surface-head, foot, degrees(tilt)]


def trial(d):
    t = max(0, min(1, (d-108)/192))
    t = t*t*(3-2*t)
    return 335 + 30*t, -24*(1-t)


def view(distance, locked, front=1., audit=False):
    """83ec7bc, control yaw -90, no shake, cover, tilt or lag. Eye relative to feet."""
    def smooth(t):
        u = max(0., min(1., t))
        return u*u*(3-2*u)

    side = 14 + 46*(1-smooth((distance-115)/375))*smooth((front-.36)/.52)
    arm = 315 if locked else 320
    if audit:
        # TrainingAudit captures after advancing tick 48 inclusive, from SideAngle=14.
        side = 14 + (side-14)*(1-exp(-4*49/60))
        arm = 320.
        if locked:
            for tick in range(1, 50):
                desired = 315 + 5*exp(-8*tick/60)
                arm += (desired-arm)*(1-exp(-12/60))
    yaw = -90 - side
    a, p = radians(yaw), radians(-11)
    eye = (-100*sin(a)-arm*cos(p)*cos(a), 100*cos(a)-arm*cos(p)*sin(a), 119-arm*sin(p))
    return arm, yaw, eye


if __name__ == "__main__" and "--r1" not in sys.argv:
    for d in (550, 220, 170, 108):
        for lock in (False, True):
            length, angle, offset = view(d, lock)
            print(d, "lock" if lock else "free", length, round(angle, 2),
                  "eye minus player (cm)", tuple(round(x, 3) for x in offset))
elif __name__ == "__main__":
    print("d mode       headX postX axisGap faceGap footY pitch (screen %, degrees)")
    for distance in (550, 220, 170, 136, 108, 98, 72, 66):
        arm, orbit = trial(distance)
        for label, args in (
            ("R1-lock", (580, 45, 170, -14, 0, True)),
            ("free", (365, 95, 130, -10, 0, False)),
            ("no-orbit", (arm, 95, 130, -10, 0, True, True)),
            ("trial-lock", (arm, 95, 130, -10, orbit, True, True)),
        ):
            values = camera(distance, *args)
            print(f"{distance:3} {label:10}", *(f"{v:5.1f}" for v in values))
