#import pigpio
import time
import math
import numpy as np
import matplotlib.pyplot as plt
import random

# ------------------ CONFIG ------------------
SERVO_PIN = 18
TRIG = 23
ECHO = 24

MIN_PW = 1000
MAX_PW = 2000
STEP_PW = 12
SERVO_DELAY = 0.015

MAX_RANGE = 200        # cm
RINGS = [50, 100, 150, 200]

BEAM_WIDTH_DEG = 6     # radar sector width
POINT_HISTORY = 50
SWEEP_HISTORY = 12
# --------------------------------------------

# ------------------ INIT PIGPIO ------------------
'''pi = pigpio.pi()
if not pi.connected:
    raise RuntimeError("pigpiod not running")

pi.set_mode(TRIG, pigpio.OUTPUT)
pi.set_mode(ECHO, pigpio.INPUT)
pi.write(TRIG, 0)
time.sleep(0.1)'''

# ------------------ PLOT SETUP ------------------
plt.style.use("dark_background")
fig = plt.figure(figsize=(7, 7))
ax = fig.add_subplot(111, polar=True)
plt.subplots_adjust(left=0, right=1, top=1, bottom=0)

def setup_plot():
    ax.clear()
    ax.set_theta_zero_location('E')   # X-axis
    ax.set_theta_direction(1)
    ax.set_thetamin(0)
    ax.set_thetamax(180)
    ax.set_rlim(0, MAX_RANGE)

    ax.set_xticks([])
    ax.set_yticks([])
    ax.grid(False)

    # Range rings
    for r in RINGS:
        ax.plot(
            np.linspace(0, math.pi, 300),
            [r] * 300,
            color='lime',
            alpha=0.25
        )
        ax.text(
            math.pi * 0.95,
            r,
            f"{r}cm",
            color='lime',
            alpha=0.6,
            fontsize=8,
            ha='right'
        )

    # Angle spokes
    for angle in range(0, 181, 30):
        t = math.radians(angle)
        ax.plot([t, t], [0, MAX_RANGE], color='lime', alpha=0.15)

setup_plot()

# ------------------ SR04 READ ------------------
def read_distance():
    '''pi.write(TRIG, 1)
    time.sleep(0.00001)
    pi.write(TRIG, 0)

    start = pi.wait_for_edge(ECHO, pigpio.RISING_EDGE, 20000)
    if start is None:
        return None

    stop = pi.wait_for_edge(ECHO, pigpio.FALLING_EDGE, 20000)
    if stop is None:
        return None

    pulse = stop - start
    return (pulse * 34300) / 2 / 1_000_000'''
    return random.randrange(100,200)

# ------------------ MAIN LOOP ------------------
points = []
sweep_angles = []

beam_half = math.radians(BEAM_WIDTH_DEG / 2)

try:
    while True:
        for direction in (1, -1):
            pw_range = (
                range(MIN_PW, MAX_PW + 1, STEP_PW)
                if direction == 1 else
                range(MAX_PW, MIN_PW - 1, -STEP_PW)
            )

            for pw in pw_range:
                angle = (pw - MIN_PW) * 180 / (MAX_PW - MIN_PW)
                theta = math.radians(angle)

                #pi.set_servo_pulsewidth(SERVO_PIN, pw)
                time.sleep(SERVO_DELAY)

                dist = read_distance()
                if dist and dist < MAX_RANGE:
                    points.append((theta, dist))
                    points = points[-POINT_HISTORY:]

                sweep_angles.append(theta)
                sweep_angles = sweep_angles[-SWEEP_HISTORY:]

                setup_plot()

                # ---- Phosphor sweep sectors ----
                for i, t in enumerate(sweep_angles):
                    fade = (i + 1) / len(sweep_angles)
                    ax.fill_between(
                        np.linspace(t - beam_half, t + beam_half, 80),
                        0,
                        MAX_RANGE,
                        color='lime',
                        alpha=0.05 * fade
                    )

                # ---- Target points ----
                for i, (t, r) in enumerate(points):
                    alpha = (i + 1) / len(points)
                    ax.scatter(t, r, c='lime', s=18, alpha=alpha)

                plt.pause(0.001)

except KeyboardInterrupt:
    print("Radar stopped")

finally:
    #pi.set_servo_pulsewidth(SERVO_PIN, 0)
    #pi.stop()
    plt.close()
