"""
QR Code Detection Module

This program uses OpenCV to detect QR codes from a camera feed.

Features:
- Detects QR codes using OpenCV.
- Identifies when a newly detected QR code is different from the previously detected one.
- Only detects QR codes positioned within the center region of the camera's field of view.
- When a new QR code is detected, the program decodes the QR message and returns the decoded value.

The decoded QR value can optionally be passed to a callback function for further processing.


Author: Vishvajit Senthilkumar
Date: 3-12-2026

"""

import cv2
import numpy as np

def run_qr_scanner(on_new_qr_callback=None):

    detector = cv2.QRCodeDetector()
    cap = cv2.VideoCapture(0)

    STATE_WAITING = 0
    STATE_COOLDOWN = 1

    state = STATE_WAITING
    last_qr_value = None
    show_new_label_frames = 0  # Counter to display "NEW QR DETECTED"

    while True:
        ret, frame = cap.read()
        if not ret:
            break

        h, w = frame.shape[:2]

        # ----- Define center region (40%) -----
        box_w = int(w * 0.4)
        box_h = int(h * 0.4)
        x1 = w // 2 - box_w // 2
        y1 = h // 2 - box_h // 2
        x2 = w // 2 + box_w // 2
        y2 = h // 2 + box_h // 2

        cv2.rectangle(frame, (x1, y1), (x2, y2), (255, 0, 0), 2)

        data, bbox, _ = detector.detectAndDecode(frame)

        if bbox is not None and data:
            bbox = np.int32(bbox)

            # ✅ Draw GREEN bounding box around QR
            cv2.polylines(frame, [bbox], True, (0, 255, 0), 3)

            qr_center_x = int(np.mean(bbox[:, :, 0]))
            qr_center_y = int(np.mean(bbox[:, :, 1]))

            if state == STATE_WAITING:
                if x1 < qr_center_x < x2 and y1 < qr_center_y < y2:

                    if data != last_qr_value:
                        last_qr_value = data
                        show_new_label_frames = 30  # Show message for ~30 frames

                        print("New QR detected:", data)

                        if on_new_qr_callback:
                            on_new_qr_callback(data)

                    state = STATE_COOLDOWN

        if state == STATE_COOLDOWN:
            if not data:
                state = STATE_WAITING

        # ✅ Show "NEW QR DETECTED" temporarily
        if show_new_label_frames > 0:
            cv2.putText(frame,
                        "NEW QR DETECTED",
                        (50, 50),
                        cv2.FONT_HERSHEY_SIMPLEX,
                        1,
                        (0, 255, 0),
                        3)
            show_new_label_frames -= 1

        cv2.imshow("QR Scanner", frame)

        if cv2.waitKey(1) & 0xFF == ord('q'):
            break

    cap.release()
    cv2.destroyAllWindows()
import cv2
import numpy as np

def run_qr_scanner(on_new_qr_callback=None):

    detector = cv2.QRCodeDetector()
    cap = cv2.VideoCapture(0)

    STATE_WAITING = 0
    STATE_COOLDOWN = 1

    state = STATE_WAITING
    last_qr_value = None
    show_new_label_frames = 0  # Counter to display "NEW QR DETECTED"

    while True:
        ret, frame = cap.read()
        if not ret:
            break

        h, w = frame.shape[:2]

        # ----- Define center region (40%) -----
        box_w = int(w * 0.4)
        box_h = int(h * 0.4)
        x1 = w // 2 - box_w // 2
        y1 = h // 2 - box_h // 2
        x2 = w // 2 + box_w // 2
        y2 = h // 2 + box_h // 2

        cv2.rectangle(frame, (x1, y1), (x2, y2), (255, 0, 0), 2)

        data, bbox, _ = detector.detectAndDecode(frame)

        if bbox is not None and data:
            bbox = np.int32(bbox)

            # ✅ Draw GREEN bounding box around QR
            cv2.polylines(frame, [bbox], True, (0, 255, 0), 3)

            qr_center_x = int(np.mean(bbox[:, :, 0]))
            qr_center_y = int(np.mean(bbox[:, :, 1]))

            if state == STATE_WAITING:
                if x1 < qr_center_x < x2 and y1 < qr_center_y < y2:

                    if data != last_qr_value:
                        last_qr_value = data
                        show_new_label_frames = 30  # Show message for ~30 frames

                        print("New QR detected:", data)

                        if on_new_qr_callback:
                            on_new_qr_callback(data)

                    state = STATE_COOLDOWN

        if state == STATE_COOLDOWN:
            if not data:
                state = STATE_WAITING

        # ✅ Show "NEW QR DETECTED" temporarily
        if show_new_label_frames > 0:
            cv2.putText(frame,
                        "NEW QR DETECTED",
                        (50, 50),
                        cv2.FONT_HERSHEY_SIMPLEX,
                        1,
                        (0, 255, 0),
                        3)
            show_new_label_frames -= 1

        cv2.imshow("QR Scanner", frame)

        if cv2.waitKey(1) & 0xFF == ord('q'):
            break

    cap.release()
    cv2.destroyAllWindows()