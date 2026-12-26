"""Static projection for CL-11. World axes here are right, forward, up."""
from math import atan2, cos, degrees, hypot, radians, sin, tan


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


if __name__ == "__main__":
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
