import RPi.GPIO as GPIO
import time
import matplotlib.pyplot as plt
import numpy as np

# =========================
# GPIO Setup
# =========================
GPIO.setmode(GPIO.BCM)

TRIG = 23
ECHO = 24
SERVO = 18

GPIO.setup(TRIG, GPIO.OUT)
GPIO.setup(ECHO, GPIO.IN)
GPIO.setup(SERVO, GPIO.OUT)

servo = GPIO.PWM(SERVO, 50)  # 50Hz PWM
servo.start(0)

# =========================
# Helper Functions
# =========================

def set_angle(angle):
    duty = 2 + (angle / 18)
    servo.ChangeDutyCycle(duty)
    time.sleep(0.03)  # servo settle time

def measure_distance():
    GPIO.output(TRIG, False)
    time.sleep(0.0002)

    GPIO.output(TRIG, True)
    time.sleep(0.00001)
    GPIO.output(TRIG, False)

    while GPIO.input(ECHO) == 0:
        pulse_start = time.time()

    while GPIO.input(ECHO) == 1:
        pulse_end = time.time()

    pulse = pulse_end - pulse_start
    distance = pulse * 17150  # cm

    if distance > 400:
        distance = None  # out of range

    return distance

# =========================
# Radar Plot Setup
# =========================
plt.ion()
fig = plt.figure()
ax = fig.add_subplot(111, projection='polar')
ax.set_ylim(0, 200)  # Radar radius in cm
ax.set_theta_zero_location("N")
ax.set_theta_direction(-1)

detected_points, = ax.plot([], [], 'ro')

angles_plot = []
distances_plot = []

# =========================
# Main Loop
# =========================
try:
    while True:
        for angle in range(0, 181, 3):

            set_angle(angle)
            if angle == 45:
                distance = 10 #measure_distance()
            else:
                distance = None

            if distance is not None:
                # convert to radians for polar plot
                rad = np.deg2rad(angle)
                angles_plot.append(rad)
                distances_plot.append(distance)

                detected_points.set_xdata(angles_plot)
                detected_points.set_ydata(distances_plot)

            plt.pause(0.001)

        # Sweep back 180→0
        for angle in range(180, -1, -3):

            set_angle(angle)
            distance = measure_distance()

            if distance is not None:
                rad = np.deg2rad(angle)
                angles_plot.append(rad)
                distances_plot.append(distance)

                detected_points.set_xdata(angles_plot)
                detected_points.set_ydata(distances_plot)

            plt.pause(0.001)

except KeyboardInterrupt:
    servo.stop()
    GPIO.cleanup()
