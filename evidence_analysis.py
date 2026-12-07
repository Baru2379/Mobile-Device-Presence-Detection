import csv
from collections import Counter
from datetime import datetime

FILE = "evidence_20261207_174946.csv"

with open(FILE, "r", encoding="utf-8") as file:
    records = list(csv.DictReader(file))

events = Counter(row["Event"] for row in records)

rssi = [
    int(row["RSSI_dBm"])
    for row in records
    if row["Event"] == "SEEN" and row["RSSI_dBm"]
]

start = datetime.fromisoformat(
    records[0]["Timestamp_UTC"]
)

end = datetime.fromisoformat(
    records[-1]["Timestamp_UTC"]
)

duration = (end - start).total_seconds()

report = f"""
======= FORENSIC EVIDENCE ANALYSIS =======

Project: Mobile Device Presence Detection System
Registered Device: Hiro

Total Records: {len(records)}
Presence Events: {events["PRESENT"]}
Absence Events: {events["ABSENT"]}
SEEN Observations: {events["SEEN"]}

Strongest RSSI: {max(rssi)} dBm
Weakest RSSI: {min(rssi)} dBm
Average RSSI: {sum(rssi)/len(rssi):.2f} dBm

First Event UTC: {start}
Last Event UTC: {end}
Observed Duration: {duration:.2f} seconds

========== EVENT TIMELINE ==========
"""

for row in records:
    if row["Event"] in ("PRESENT", "ABSENT"):
        report += (
            f'{row["Timestamp_UTC"]} | '
            f'{row["Event"]} | '
            f'{row["Device_Name"]}\n'
        )

report += """
========== CONCLUSION ==========

The registered BLE advertiser was successfully
detected, monitored and recorded.

Absence indicates non-observation within the
configured timeout, not confirmed physical absence.

RSSI indicates received signal strength,
not exact physical distance.

========================================
"""

print(report)

with open("forensic_analysis.txt", "w",
          encoding="utf-8") as file:
    file.write(report)

print("Analysis report saved successfully.")