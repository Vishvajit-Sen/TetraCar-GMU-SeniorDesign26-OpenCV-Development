"""
Robot Control with Parallel QR Scanning and System Monitoring

This script runs a robot control loop alongside two parallel processes:
1. QR Scanner Process:
   - Uses OpenCV to continuously scan for QR codes.
   - Detects new QR codes in the center of the camera's view.
   - Sends new QR code values to the main robot process via a multiprocessing Queue.

2. System Monitor Process:
   - Runs a real-time Raspberry Pi monitoring dashboard (CPU, RAM, voltages, etc.).
   - Logs system metrics to a CSV file for later analysis.
   - Displays live plots using matplotlib with reset and screenshot buttons.

3. Main Robot Process:
   - Performs other robot tasks while continuously checking the Queue for new QR codes.
   - Stores received QR codes in a CSV File and prints them to the terminal.

 Requires:
    - OpenCV for QR scanning
    - psutil, matplotlib for system monitoring
    - A Raspberry Pi 5 with USB Camera and active cooling

Author: Vishvajit Senthilkumar
Date: 03-12-2026
"""

import os
import csv
from datetime import datetime
from continuous_qr_state_machine import run_qr_scanner
from Monitor import monitor  
from multiprocessing import Process, Queue
import time
import os
import csv
from datetime import datetime
from continuous_qr_state_machine import run_qr_scanner
from Monitor import monitor  
from multiprocessing import Process, Queue
import time

# Path for saving QR records
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
def get_csv_filename():
    now = datetime.now().astimezone()
    timestamp = now.strftime("%Y-%m-%d_%H-%M-%S_%Z")
    return os.path.join(SCRIPT_DIR, f"QRCode_Detect_Record_{timestamp}.csv")

# Initialize CSV file for logging QR codes
CSV_QR_FILE = get_csv_filename()
with open(CSV_QR_FILE, "w", newline="") as f:
    writer = csv.writer(f)
    writer.writerow(["Timestamp", "Date", "Time", "Timezone", "QR Code Value"])

def log_qr_code(value):
    """Log a newly detected QR code along with timestamp, date, and timezone."""
    now = datetime.now().astimezone()
    timestamp = now.strftime("%Y-%m-%d %H:%M:%S")
    date = now.strftime("%Y-%m-%d")
    time_str = now.strftime("%H:%M:%S")
    timezone = now.strftime("%Z")
    with open(CSV_QR_FILE, "a", newline="") as f:
        writer = csv.writer(f)
        writer.writerow([timestamp, date, time_str, timezone, value])


# QR Scanner Process
def scanner_process(qr_queue):

    def handle_new_qr(value):
        print("New QR detected:", value)

        # Send value to robot process
        qr_queue.put(value)

        # Log QR code to CSV
        log_qr_code(value)

    run_qr_scanner(on_new_qr_callback=handle_new_qr)


# Robot Tasks (Main Process)
def robot_tasks(qr_queue):

    scanned_qr_values = []

    while True:
        print("Robot doing other tasks...")

        # Check if new QR values arrived
        while not qr_queue.empty():
            value = qr_queue.get()
            scanned_qr_values.append(value)

            print("Robot received QR:", value)
            print("Stored values:", scanned_qr_values)

        # Simulate other robot work
        time.sleep(2)


if __name__ == "__main__":

    print("Starting processes...")

    # Queue for QR communication
    qr_queue = Queue()

    # Process 1: QR Scanner
    scanner = Process(
        target=scanner_process,
        args=(qr_queue,)
    )

    # Process 2: System Monitor
    monitor_process = Process(
        target=monitor
    )

    # Start both processes
    scanner.start()
    monitor_process.start()

    print("QR Scanner and System Monitor running in parallel.")

    try:
        # Run robot tasks in main process
        robot_tasks(qr_queue)

    except KeyboardInterrupt:
        print("Stopping program...")

    finally:
        scanner.terminate()
        monitor_process.terminate()

        scanner.join()
        monitor_process.join()

        print("All processes stopped.")