import numpy as np
import matplotlib.pyplot as plt
import random
import time
import threading
import sys

# === Aircraft base class ===
class AircraftSimulator:
    def __init__(self, angle_deg, distance, rcs, engine_heat, name):
        self.rcs = rcs
        self.engine_heat = engine_heat
        self.shape_factor = 1.0
        self.radar_emission_on = True
        self.ecm_on = False
        self.jammer_strength = 0.0
        self.angle_deg = angle_deg
        self.distance = distance
        self.history = []
        self.name = name

    def update_signature(self):
        self.shape_factor = random.uniform(0.9, 1.1)
        self.engine_heat = self.engine_heat * random.uniform(0.95, 1.05)
        if self.ecm_on:
            self.jammer_strength = random.uniform(0.3, 0.7)
        else:
            self.jammer_strength = 0.0

        dynamic_rcs = self.rcs * self.shape_factor
        detectability = dynamic_rcs
        detectability += self.engine_heat * 0.8
        if self.radar_emission_on:
            detectability += 5.0
        detectability *= (1 - self.jammer_strength)
        return detectability

    def move(self):
        self.angle_deg = (self.angle_deg + random.uniform(-1, 1)) % 360
        self.distance = np.clip(self.distance + random.uniform(-0.5, 0.5), 30, 100)
        self.history.append( (np.deg2rad(self.angle_deg), self.distance) )
        if len(self.history) > 20:
            self.history.pop(0)

# === Specific Aircraft types ===
class Mig29Simulator(AircraftSimulator):
    def __init__(self, angle_deg, distance):
        super().__init__(angle_deg, distance, rcs=10.0, engine_heat=9.0, name="MiG-29")

class StealthJetSimulator(AircraftSimulator):
    def __init__(self, angle_deg, distance):
        super().__init__(angle_deg, distance, rcs=0.5, engine_heat=2.0, name="Stealth Jet")


# === Radar simulation with noise and logging ===
class RadarSimulator:
    def __init__(self):
        self.fig = plt.figure(figsize=(8,8))
        self.ax = self.fig.add_subplot(111, polar=True)
        self.ax.set_theta_zero_location('N')
        self.ax.set_theta_direction(-1)
        self.ax.set_rmax(100)
        self.ax.set_rticks([20, 40, 60, 80, 100])
        self.ax.grid(True)
        self.ax.set_title("Radar Simulation: Multi-Target with Noise, Logging, Controls")

        self.sweep_line, = self.ax.plot([], [], lw=2, color='lime', label='Radar Sweep')

        # Initialize targets
        self.targets = [
            Mig29Simulator(angle_deg=10, distance=60),
            Mig29Simulator(angle_deg=120, distance=40),
            Mig29Simulator(angle_deg=250, distance=70),
            StealthJetSimulator(angle_deg=180, distance=50),
        ]

        # Plot handles
        self.blip_plots = []
        self.trail_plots = []
        for _ in self.targets:
            blip = self.ax.scatter([], [], c='red', s=0)
            trail = self.ax.scatter([], [], c='orange', alpha=0.4, s=10)
            self.blip_plots.append(blip)
            self.trail_plots.append(trail)

        # Noise blips (random false alarms)
        self.noise_blips = self.ax.scatter([], [], c='yellow', s=15, alpha=0.6)

        self.noise_positions = []  # list of (angle_rad, distance)
        self.noise_lifetimes = []  # countdown timers to remove noise

        # Logging detection data
        self.log_file = open("radar_detections.log", "w")
        self.log_file.write("time,target_name,angle_deg,distance,detectability\n")

        self.angle = 0
        self.running = True

        # Start keyboard input thread for controls
        input_thread = threading.Thread(target=self.keyboard_controls)
        input_thread.daemon = True
        input_thread.start()

    def keyboard_controls(self):
        print("\n--- Controls ---")
        print("Toggle ECM for target: e <target_index> (e.g. e 1)")
        print("Toggle Radar Emission for target: r <target_index> (e.g. r 2)")
        print("Print target statuses: p")
        print("Quit simulation: q")
        print("----------------\n")
        while self.running:
            user_input = sys.stdin.readline().strip()
            if not user_input:
                continue
            if user_input.lower() == 'q':
                print("Stopping simulation...")
                self.running = False
                break
            if user_input.lower() == 'p':
                for i, t in enumerate(self.targets):
                    print(f"Target {i} [{t.name}]: ECM={'ON' if t.ecm_on else 'OFF'}, RadarEmission={'ON' if t.radar_emission_on else 'OFF'}")
            else:
                parts = user_input.split()
                if len(parts) == 2:
                    cmd, idx_str = parts
                    if idx_str.isdigit():
                        idx = int(idx_str)
                        if 0 <= idx < len(self.targets):
                            target = self.targets[idx]
                            if cmd.lower() == 'e':
                                target.ecm_on = not target.ecm_on
                                print(f"Target {idx} [{target.name}] ECM toggled to {'ON' if target.ecm_on else 'OFF'}")
                            elif cmd.lower() == 'r':
                                target.radar_emission_on = not target.radar_emission_on
                                print(f"Target {idx} [{target.name}] Radar Emission toggled to {'ON' if target.radar_emission_on else 'OFF'}")
                            else:
                                print("Unknown command.")
                        else:
                            print("Invalid target index.")
                    else:
                        print("Index must be a number.")
                else:
                    print("Invalid input.")

    def update_noise(self):
        # Occasionally add noise blips randomly
        if random.random() < 0.1 and len(self.noise_positions) < 15:
            new_angle = np.deg2rad(random.uniform(0,360))
            new_dist = random.uniform(30, 100)
            self.noise_positions.append((new_angle, new_dist))
            self.noise_lifetimes.append(random.randint(15, 30))  # lasts a few frames

        # Decrease lifetimes and remove expired noise
        self.noise_lifetimes = [l-1 for l in self.noise_lifetimes]
        alive = [(pos, life) for pos, life in zip(self.noise_positions, self.noise_lifetimes) if life > 0]

        if alive:
            self.noise_positions, self.noise_lifetimes = map(list, zip(*alive))
        else:
            self.noise_positions, self.noise_lifetimes = [], []
        if self.noise_positions:
            positions = np.array(self.noise_positions)
            self.noise_blips.set_offsets(positions)
        else:
            self.noise_blips.set_offsets(np.empty((0,2)))

    def log_detection(self, target, detectability):
        timestamp = time.time()
        line = f"{timestamp},{target.name},{target.angle_deg:.2f},{target.distance:.2f},{detectability:.2f}\n"
        self.log_file.write(line)
        self.log_file.flush()

    def run(self):
        try:
            while self.running:
                self.angle = (self.angle + 2) % 360
                rad = np.deg2rad(self.angle)
                self.sweep_line.set_data([rad, rad], [0, 100])

                self.update_noise()

                for i, target in enumerate(self.targets):
                    target.move()
                    signature = target.update_signature()
                    detect_angle_rad = np.deg2rad(target.angle_deg)

                    # Check if radar sweep matches target angle for detection
                    if abs((target.angle_deg - self.angle + 180) % 360 - 180) < 3:
                        size = signature * 2
                        self.blip_plots[i].set_offsets([[detect_angle_rad, target.distance]])
                        self.blip_plots[i].set_sizes([size])
                        self.log_detection(target, signature)
                    else:
                        self.blip_plots[i].set_offsets(np.empty((0,2)))
                        self.blip_plots[i].set_sizes([0])

                    # Update trails with fading
                    if target.history:
                        trail_positions = np.array(target.history)
                        self.trail_plots[i].set_offsets(trail_positions)
                        alphas = np.linspace(0.1, 0.6, len(target.history))
                        colors = np.array([[1, 0.5, 0, a] for a in alphas])  # orange with fading alpha
                        self.trail_plots[i].set_facecolors(colors)
                        self.trail_plots[i].set_sizes([10]*len(target.history))
                    else:
                        self.trail_plots[i].set_offsets(np.empty((0,2)))

                plt.pause(0.05)

        except KeyboardInterrupt:
            print("Radar simulation stopped.")

        finally:
            self.log_file.close()

if __name__ == "__main__":
    radar = RadarSimulator()
    radar.run()
