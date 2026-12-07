# Mobile Device Presence Detection System

## Project Overview
A Mobile Device Forensics project developed using ESP32 DevKit V1 and Python to detect a registered BLE-enabled device, record presence and absence events, acquire timestamped forensic evidence and validate evidence integrity.

## Objectives
- Detect registered BLE-enabled devices.
- Monitor presence and absence events.
- Record RSSI values.
- Generate timestamped CSV evidence.
- Validate evidence using SHA-256.
- Perform forensic evidence analysis.

## Hardware Requirements
- ESP32 DevKit V1
- USB data cable
- BLE-enabled smartphone
- Computer

## Software Requirements
- Arduino IDE
- ESP32 Espressif board package 3.3.9
- Python 3
- PySerial 3.5
- nRF Connect for Mobile
- Windows PowerShell

## Execution Instructions
1. Connect the ESP32 to the computer.
2. Open the Arduino sketch and upload it if required.
3. Configure nRF Connect to advertise the registered device name Hiro.
4. Close Arduino Serial Monitor.
5. Run `python evidence_logger.py`.
6. Enable and disable BLE advertising to generate events.
7. Press Ctrl+C to stop evidence collection.
8. Run `python evidence_analysis.py` to analyze the original experimental dataset.

## Verified Experimental Results

| Parameter | Result |
|---|---|
| Registered device | Hiro |
| Total evidence records | 22 |
| Presence events | 3 |
| Absence events | 2 |
| SEEN observations | 17 |
| Strongest RSSI | -57 dBm |
| Weakest RSSI | -73 dBm |
| Average RSSI | -66.00 dBm |
| Observation duration | 174.30 seconds |
| Original evidence verification | PASS |
| Tampering detection | PASS |

## Original Evidence SHA-256

F36568CA70E87DA15899C9CB4958F100BE8D5B8F9B0836C9146F40B311966AD0

## Limitations
- BLE non-observation does not prove physical absence.
- RSSI does not determine exact physical distance.
- BLE device names can be spoofed.
- SHA-256 validates integrity against a preserved reference hash, not absolute authenticity.
- Monitoring must be restricted to authorized devices.

## Conclusion
The system successfully demonstrated BLE device detection, automatic presence and absence monitoring, timestamped evidence acquisition, forensic analysis and evidence tampering detection.

## Project Status
Core technical implementation and experimental testing successfully completed.