import serial
import csv
from datetime import datetime, timezone

PORT = "COM8"
BAUD_RATE = 115200

esp32 = serial.Serial(PORT, BAUD_RATE, timeout=1)

filename = datetime.now().strftime(
    "evidence_%Y%m%d_%H%M%S.csv"
)

print("Evidence collection started...")
print("Press Ctrl+C to stop.")

try:
    with open(filename, "x", newline="", encoding="utf-8") as file:

        writer = csv.writer(file)

        writer.writerow([
            "Timestamp_UTC",
            "Event",
            "Elapsed_ms",
            "Device_Name",
            "RSSI_dBm"
        ])

        while True:
            line = esp32.readline().decode(
                "utf-8", errors="replace"
            ).strip()

            parts = line.split(",")

            if len(parts) == 4 and parts[0] in (
                "PRESENT", "ABSENT", "SEEN"
            ):
                timestamp = datetime.now(
                    timezone.utc
                ).isoformat(timespec="milliseconds")

                writer.writerow([timestamp] + parts)
                file.flush()

                print(timestamp, line)

except KeyboardInterrupt:
    print("\nEvidence collection stopped.")

finally:
    esp32.close()
    print("Evidence saved:", filename)