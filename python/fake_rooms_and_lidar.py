# FAKE ROOMS AND A FAKE LIDAR, FOR TESTING WITHOUT A ROBOT
#
# Makes rooms (a list of corner positions) and fake lidar spins of them:
# each fake reading = the true distance to the wall + random noise like the real C1.
#
#   random_room(rng)              -> a random room with 4-8 corners, and a robot position
#                                    at least 1 m from every wall
#   scan_spins(room, robot, 6, rng) -> 6 fake spins, each 500 distances in mm
#   corner_turns(room)            -> the TRUE turn at each corner (to check answers)
#
# Example: PRACTICE_ROOM = [(10, 20), (140, 5), (230, 60), (250, 170), (160, 240), (40, 210)]
#          (positions in 2 cm units), robot at (110, 110)

import math

STEP_DEG = 0.72          # the C1 turns 0.72 degrees between readings
PER_SPIN = 500           # readings in one full spin
UNIT_MM = 20             # one unit = 2 cm
NOISE_MM = 15            # typical random error of one C1 reading (about 0.75 units)

# The practice room used in the lab: a list of corners in order, and the robot's position.
PRACTICE_ROOM = [(10, 20), (140, 5), (230, 60), (250, 170), (160, 240), (40, 210)]
PRACTICE_ROBOT = (110, 110)


def ray_distance(room, robot, angle_deg):
    # Purpose: the exact distance from the robot to the wall in one direction.
    #   Example: practice room, angle 0 (straight right) -> about 129 units
    a = math.radians(angle_deg)
    dx, dy = math.cos(a), math.sin(a)
    best = math.inf
    n = len(room)
    # check every wall; the closest one the ray hits is the one the sensor sees
    for i in range(n):
        x1, y1 = room[i]
        x2, y2 = room[(i + 1) % n]
        ex, ey = x2 - x1, y2 - y1
        den = dx * ey - dy * ex
        if abs(den) < 1e-12:
            continue
        t = ((x1 - robot[0]) * ey - (y1 - robot[1]) * ex) / den
        u = ((x1 - robot[0]) * dy - (y1 - robot[1]) * dx) / den
        if t > 0 and -1e-9 <= u <= 1 + 1e-9:
            best = min(best, t)
    return best


def scan_spins(room, robot, spins, rng, noise_mm=NOISE_MM):
    # Purpose: pretend to spin the sensor several times. Each reading = the true
    # distance plus random noise, like the real sensor.
    # Returns spins[s][i] in millimeters.
    #   Example: scan_spins(PRACTICE_ROOM, PRACTICE_ROBOT, 2, rng)
    #            -> [[2601.1, 2609.7, ...], [2567.7, 2587.7, ...]]   (2 spins x 500)
    result = []
    # outer loop: one pass per spin
    for _ in range(spins):
        one = []
        # inner loop: one reading per direction
        for i in range(PER_SPIN):
            true_mm = ray_distance(room, robot, i * STEP_DEG) * UNIT_MM
            one.append(true_mm + rng.gauss(0, noise_mm))
        result.append(one)
    return result


def corner_directions(room, robot):
    # Purpose: the TRUE direction of each corner as seen by the robot (to check answers).
    #   Example: practice room -> [308.3, 397.1, 468.6, 32.2, 95.8, 173.6]
    out = []
    # one direction per corner
    for (x, y) in room:
        d = math.degrees(math.atan2(y - robot[1], x - robot[0])) % 360
        out.append(d / STEP_DEG)
    return out


def corner_turns(room):
    # Purpose: how much the wall turns at each corner, in degrees (180 minus the corner's angle).
    # Used to sort rooms by how flat their flattest corner is.
    #   Example: a square room -> [90, 90, 90, 90]
    n = len(room)
    out = []
    # one turn per corner: compare the wall coming in with the wall going out
    for i in range(n):
        a, b, c = room[i - 1], room[i], room[(i + 1) % n]
        h1 = math.atan2(b[1] - a[1], b[0] - a[0])
        h2 = math.atan2(c[1] - b[1], c[0] - b[0])
        t = math.degrees(h2 - h1)
        # keep it between -180 and 180
        while t > 180:
            t -= 360
        while t <= -180:
            t += 360
        out.append(t)
    return out


def _convex_hull(points):
    # Purpose: wrap a "rubber band" around random points to make a convex room.
    # Returns the corners in the order the sensor sweeps past them.
    pts = sorted(set(points))
    if len(pts) <= 2:
        return pts

    def cross(o, a, b):
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])

    lower, upper = [], []
    # loop 1: build the bottom half of the band, left to right
    for p in pts:
        while len(lower) >= 2 and cross(lower[-2], lower[-1], p) <= 0:
            lower.pop()
        lower.append(p)
    # loop 2: build the top half, right to left
    for p in reversed(pts):
        while len(upper) >= 2 and cross(upper[-2], upper[-1], p) <= 0:
            upper.pop()
        upper.append(p)
    hull = lower[:-1] + upper[:-1]
    # Clockwise on screen (y down) = the order the sensor sweeps through.
    area = sum(hull[i][0] * hull[(i + 1) % len(hull)][1] - hull[(i + 1) % len(hull)][0] * hull[i][1] for i in range(len(hull)))
    if area < 0:
        hull.reverse()
    return hull


MIN_WALL_UNITS = 50       # spec: the robot stays at least 1 m (50 units) from every wall


def random_room(rng, min_corners=4, max_corners=8, min_turn=0.0, min_wall=MIN_WALL_UNITS):
    # Purpose: a random convex room with 4 to 8 corners, and a robot inside it.
    # min_turn: skip rooms with a corner flatter than this many degrees.
    # min_wall: the closest the robot may be to any wall (spec: 50 units = 1 m).
    #   Example: -> ([(-113.5, 19.6), (-84.5, -54.5), ...], (38.0, -1.2))
    # keep trying random rooms until one follows all the rules
    while True:
        n = rng.randint(min_corners, max_corners)
        pts = []
        # random points on a ring around the middle
        for _ in range(n):
            a = rng.uniform(0, 2 * math.pi)
            r = rng.uniform(90, 125)
            pts.append((round(r * math.cos(a), 1), round(r * math.sin(a), 1)))
        room = _convex_hull(pts)
        # rule: a real room (at least 3 corners)
        if len(room) < 3:
            continue
        # rule: no corner flatter than min_turn
        if min(corner_turns(room)) < min_turn:
            continue
        # put the robot near the middle
        cx = sum(p[0] for p in room) / len(room)
        cy = sum(p[1] for p in room) / len(room)
        robot = (cx + rng.uniform(-20, 20), cy + rng.uniform(-20, 20))
        # Keep every wall within sensor range and the robot well inside.
        far = max(math.hypot(p[0] - robot[0], p[1] - robot[1]) for p in room)
        near = min(ray_distance(room, robot, a) for a in range(0, 360, 5))
        if far < 240 and near >= min_wall:
            return room, robot
