# Lesson 6: stress tests. Run the chip model on hundreds of random rooms and score it.
#   python3 stress_test.py              (300 rooms, 6 spins, threshold 30)
#   python3 stress_test.py 500 16 30    (500 rooms, 16 spins, threshold 30)

import random
import sys

import chip_model
import averaging
import room_sim


def run(rooms=300, spins=6, threshold=chip_model.DEFAULT_THRESHOLD, seed=1):
    # Purpose: test many rooms and group the results by each room's flattest corner,
    # to find the flattest corner the chip still catches.
    # groups looks like:  {30: [52, 59, 3, 4], 60: [27, 27, 0, 0], ...}
    #                      bucket: [rooms right, rooms tested, fake corners, missed corners]
    rng = random.Random(seed)
    groups = {}
    # loop 1: one random room at a time: scan it, run the chip, compare with the truth
    for _ in range(rooms):
        room, robot = room_sim.random_room(rng)
        readings = averaging.to_units(averaging.average_spins(room_sim.scan_spins(room, robot, spins, rng)))
        count, _ = chip_model.scan(readings, threshold)
        truth = len(room)
        gentlest = min(room_sim.corner_turns(room))
        # which group: 0-10, 10-20 ... 50-60 degrees, or 60+
        bucket = min(int(gentlest // 10) * 10, 60)
        g = groups.setdefault(bucket, [0, 0, 0, 0])   # right, rooms, fake, missed
        g[0] += count == truth
        g[1] += 1
        g[2] += max(0, count - truth)
        g[3] += max(0, truth - count)
    print("Rooms: %d   spins averaged: %d   threshold: %d degrees (ends below %d)" % (rooms, spins, threshold, threshold // 2))
    total_right = sum(g[0] for g in groups.values())
    print("Exactly right: %d of %d rooms (%.0f%%)" % (total_right, rooms, 100 * total_right / rooms))
    print()
    print("By the room's gentlest corner (how much the wall turns there):")
    # loop 2: print one line per group
    for b in sorted(groups):
        right, n, fake, missed = groups[b]
        label = "%2d to %2d" % (b, b + 10) if b < 60 else "60 or more"
        print("  %-10s degrees: %3d of %3d right (%.0f%%)   fake corners: %d   missed: %d" % (label, right, n, 100 * right / n, fake, missed))
    return groups


if __name__ == "__main__":
    run(*[int(a) for a in sys.argv[1:]])
