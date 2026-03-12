"""
Raspberry Pi System Monitoring Module

This program monitors key system metrics on a Raspberry Pi in real time and
displays them using interactive matplotlib graphs.

Features:
- Monitors CPU temperature, CPU usage, RAM usage, and CPU frequency.
- Displays per-core CPU utilization alongside overall CPU usage.
- Reads Raspberry Pi power rail data including CPU core voltage and EXT5V voltage.
- Highlights abnormal CPU voltage levels based on predefined safe limits.
- Logs all collected system metrics to a timestamped CSV file for later analysis.
- Allows the user to change the sampling rate dynamically using on-screen buttons.
- Provides options to reset the graphs and capture screenshots of the monitoring window.
- Saves all CSV logs and screenshots to the directory where the script is located.

This tool is useful for:
- Monitoring Raspberry Pi system performance
- Detecting undervoltage or power instability
- Evaluating CPU load during robotics, computer vision, or embedded applications
- Recording system performance data for diagnostics and testing


Author: Vishvajit Senthilkumar
Date: 3-12-2026

"""

import os
import psutil
import subprocess
import time
import csv
import re
import matplotlib.pyplot as plt
from matplotlib.widgets import Button
from datetime import datetime

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
samples_per_second = 1

start_time = datetime.now().astimezone()
file_timestamp = start_time.strftime("%Y-%m-%d_%H-%M-%S_%Z")
CSV_FILE = os.path.join(SCRIPT_DIR, f"pi_system_monitor_{file_timestamp}.csv")

# Voltage limits for highlighting
CPU_VOLTAGE_MIN = 0.85
CPU_VOLTAGE_MAX = 1.1
EXT5V_WARNING = 4.65

# Fan threshold
FAN_TEMP_THRESHOLD = 50.0  # Celsius, adjust to your cooler


def get_cpu_temp():
    with open("/sys/class/thermal/thermal_zone0/temp", "r") as f:
        return int(f.read()) / 1000.0


def get_cpu_voltage():
    try:
        result = subprocess.run(
            ["vcgencmd", "pmic_read_adc"],
            stdout=subprocess.PIPE,
            text=True
        )
        match = re.search(r"VDD_CORE_V\s+volt\(\d+\)=([\d\.]+)V", result.stdout)
        if match:
            return float(match.group(1))
    except:
        pass
    return None


def get_ext5v_voltage():
    try:
        result = subprocess.run(
            ["vcgencmd", "pmic_read_adc"],
            stdout=subprocess.PIPE,
            text=True
        )
        match = re.search(r"EXT5V_V\s+volt\(\d+\)=([\d\.]+)V", result.stdout)
        if match:
            return float(match.group(1))
    except:
        pass
    return None


def get_pi_specs():
    model = "Unknown"
    cpu = "Unknown"
    try:
        with open("/proc/device-tree/model") as f:
            model = f.read().strip("\x00")
        cpu = subprocess.check_output(
            "lscpu | grep 'Model name'",
            shell=True
        ).decode().split(":")[1].strip()
    except:
        pass
    ram = round(psutil.virtual_memory().total / (1024**3), 2)
    return model, cpu, ram


def init_csv(logical_cores, cpu_voltage_available, ext5v_available):
    headers = [
        "Timestamp",
        "CPU Temp",
        "Average CPU Usage",
        "RAM Usage",
        "CPU Frequency",
        "Fan Status"
    ]
    if cpu_voltage_available:
        headers.insert(2, "CPU Voltage")
    if ext5v_available:
        headers.insert(2 if not cpu_voltage_available else 3, "EXT5V Voltage")
    for i in range(logical_cores):
        headers.append(f"Core {i} Usage")
    with open(CSV_FILE, "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(headers)


def log_csv(timestamp, cpu_voltage, ext5v_voltage, avg_cpu, ram, freq, core_usages,
            cpu_voltage_available, ext5v_available, fan_on=False):
    row = [
        timestamp,
        f"{avg_cpu:.2f} %",
        f"{ram:.2f} %",
        f"{freq:.0f} MHz",
        "ON" if fan_on else "OFF"
    ]
    if cpu_voltage_available:
        row.insert(1, f"{cpu_voltage:.2f} V" if cpu_voltage else "N/A")
    if ext5v_available:
        row.insert(1 if not cpu_voltage_available else 2,
                   f"{ext5v_voltage:.2f} V" if ext5v_voltage else "N/A")
    for usage in core_usages:
        row.append(f"{usage:.2f} %")
    with open(CSV_FILE, "a", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(row)


def reset_graph(event):
    global times, temp_hist, cpu_avg_hist
    global ram_hist, freq_hist, cpu_volt_hist, ext5v_hist, fan_status_hist
    global core_hist, start

    times.clear()
    temp_hist.clear()
    cpu_avg_hist.clear()
    ram_hist.clear()
    freq_hist.clear()
    cpu_volt_hist.clear()
    ext5v_hist.clear()
    fan_status_hist.clear()
    for core in core_hist:
        core.clear()
    start = time.time()
    print("Graphs reset")


def save_screenshot(event):
    filename = os.path.join(
        SCRIPT_DIR,
        f"screenshot_{datetime.now().strftime('%Y-%m-%d_%H-%M-%S')}.png"
    )
    plt.savefig(filename)
    print("Screenshot saved:", filename)


def change_sampling(label):
    global samples_per_second
    samples_per_second = int(label)
    print("Sampling:", samples_per_second, "samples/sec")


def monitor():
    global times, temp_hist, cpu_avg_hist
    global ram_hist, freq_hist, cpu_volt_hist, ext5v_hist, fan_status_hist
    global core_hist, start

    logical_cores = psutil.cpu_count(logical=True)

    cpu_voltage_available = get_cpu_voltage() is not None
    ext5v_available = get_ext5v_voltage() is not None

    init_csv(logical_cores, cpu_voltage_available, ext5v_available)

    plt.ion()
    fig = plt.figure(figsize=(13, 11))
    axs = fig.subplots(3, 2)
    plt.subplots_adjust(top=0.80, bottom=0.18, hspace=0.45, wspace=0.25)

    model, cpu, ram_total = get_pi_specs()
    header_text = (
        "Raspberry Pi Monitor\n"
        f"Date: {start_time.strftime('%Y-%m-%d %H:%M:%S %Z')}\n"
        f"CSV File: {CSV_FILE}\n"
        f"Model: {model} | CPU: {cpu} | RAM: {ram_total} GB | "
        f"CPU Voltage: {'Yes' if cpu_voltage_available else 'No'} | "
        f"EXT5V Voltage: {'Yes' if ext5v_available else 'No'}"
    )
    fig.text(0.5, 0.97, header_text, ha="center", va="top", fontsize=14, fontweight="bold")

    # Buttons
    reset_ax = fig.add_axes([0.02, 0.91, 0.10, 0.05])
    reset_button = Button(reset_ax, "Reset")
    reset_button.on_clicked(reset_graph)

    screenshot_ax = fig.add_axes([0.88, 0.91, 0.10, 0.05])
    screenshot_button = Button(screenshot_ax, "Screenshot")
    screenshot_button.on_clicked(save_screenshot)

    rate_labels = tuple(str(i) for i in range(1, 11))
    for i, label in enumerate(rate_labels):
        ax = fig.add_axes([0.05 + i * 0.09, 0.03, 0.08, 0.05])
        btn = Button(ax, label)
        btn.on_clicked(lambda event, l=label: change_sampling(l))
    fig.text(0.5, 0.09, "Samples/sec", ha='center', va='bottom', fontsize=10)

    # Initialize arrays
    times, temp_hist, cpu_avg_hist, ram_hist = [], [], [], []
    freq_hist, cpu_volt_hist, ext5v_hist, fan_status_hist = [], [], [], []
    core_hist = [[] for _ in range(logical_cores)]
    start = time.time()

    while True:
        interval = 1 / samples_per_second
        timestamp = datetime.now().astimezone().strftime("%Y-%m-%d %H:%M:%S")
        cpu_per_core = psutil.cpu_percent(interval=interval, percpu=True)
        cpu_avg = sum(cpu_per_core) / len(cpu_per_core)
        ram = psutil.virtual_memory().percent
        freq = psutil.cpu_freq().current
        temp = get_cpu_temp()
        cpu_voltage = get_cpu_voltage() if cpu_voltage_available else None
        ext5v_voltage = get_ext5v_voltage() if ext5v_available else None
        elapsed = time.time() - start

        # Fan status
        fan_on = temp >= FAN_TEMP_THRESHOLD
        fan_status_hist.append(fan_on)

        times.append(elapsed)
        temp_hist.append(temp)
        cpu_avg_hist.append(cpu_avg)
        ram_hist.append(ram)
        freq_hist.append(freq)
        cpu_volt_hist.append(cpu_voltage if cpu_voltage else 0)
        ext5v_hist.append(ext5v_voltage if ext5v_voltage else 0)
        for i in range(logical_cores):
            core_hist[i].append(cpu_per_core[i])

        # Log CSV with fan status
        log_csv(
            timestamp,
            cpu_voltage,
            ext5v_voltage,
            cpu_avg,
            ram,
            freq,
            cpu_per_core,
            cpu_voltage_available,
            ext5v_available,
            fan_on=fan_on
        )

        for ax in axs.flat:
            ax.clear()

        # CPU Temp + Fan Indicator
        axs[0, 0].plot(times, temp_hist)
        axs[0, 0].set_title("CPU Temperature")
        axs[0, 0].set_xlabel("Time (s)")
        axs[0, 0].set_ylabel("°C")
        axs[0, 0].set_ylim(0, 100)
        axs[0, 0].grid(True)
        fan_text = "Fan: ON" if fan_on else "Fan: OFF"
        fan_color = 'red' if fan_on else 'green'
        axs[0, 0].text(0.05, 0.95, fan_text, transform=axs[0, 0].transAxes,
                       fontsize=12, fontweight='bold', color=fan_color,
                       verticalalignment='top', bbox=dict(facecolor='white', alpha=0.5, edgecolor='none'))

        # CPU Usage
        axs[0, 1].plot(times, cpu_avg_hist, label="Average", linewidth=3, color="black")
        for i in range(logical_cores):
            axs[0, 1].plot(times, core_hist[i], label=f"Core {i}", alpha=0.6)
        axs[0, 1].set_title("CPU Usage (Average + Cores)")
        axs[0, 1].set_xlabel("Time (s)")
        axs[0, 1].set_ylabel("%")
        axs[0, 1].set_ylim(0, 100)
        axs[0, 1].grid(True)
        axs[0, 1].legend(loc='upper right')

        # RAM
        axs[1, 0].plot(times, ram_hist)
        axs[1, 0].set_title("RAM Usage")
        axs[1, 0].set_xlabel("Time (s)")
        axs[1, 0].set_ylabel("%")
        axs[1, 0].set_ylim(0, 100)
        axs[1, 0].grid(True)

        # CPU Frequency
        axs[1, 1].plot(times, freq_hist, color="purple")
        axs[1, 1].set_title("CPU Frequency")
        axs[1, 1].set_xlabel("Time (s)")
        axs[1, 1].set_ylabel("MHz")
        axs[1, 1].grid(True)

        # CPU Voltage Line Plot
        if cpu_voltage_available:
            axs[2, 0].plot(times, cpu_volt_hist, color='green', linewidth=2, label="CPU Voltage")
            axs[2, 0].axhline(CPU_VOLTAGE_MIN, color='red', linestyle='--', label='Min 0.85V')
            axs[2, 0].axhline(CPU_VOLTAGE_MAX, color='red', linestyle='--', label='Max 1.1V')
            axs[2, 0].set_title("CPU Core Voltage")
            axs[2, 0].set_xlabel("Time (s)")
            axs[2, 0].set_ylabel("V")
            axs[2, 0].set_ylim(0, max(1.5, max(cpu_volt_hist)*1.1))
            axs[2, 0].grid(True)
            axs[2, 0].legend()

        # EXT5V Voltage
        if ext5v_available:
            axs[2, 1].plot(times, ext5v_hist, color='blue')
            axs[2, 1].axhline(EXT5V_WARNING, color='red', linestyle='--', label='Warning 4.65V')
            axs[2, 1].set_title("EXT5V Voltage")
            axs[2, 1].set_xlabel("Time (s)")
            axs[2, 1].set_ylabel("V")
            axs[2, 1].grid(True)
            axs[2, 1].legend()
        else:
            axs[2, 1].set_visible(False)

        plt.pause(0.01)


if __name__ == "__main__":
    monitor()