#include <BLEDevice.h>
#include <BLEScan.h>
#include <BLEAdvertisedDevice.h>

BLEScan* scanner;

const char* TARGET_NAME = "Hiro";

bool present = false;
unsigned long lastSeen = 0;
const unsigned long ABSENCE_TIMEOUT = 15000;

void setup() {
  Serial.begin(115200);
  BLEDevice::init("Presence_Monitor");

  scanner = BLEDevice::getScan();
  scanner->setActiveScan(true);

  Serial.println("SYSTEM,READY");
}

void loop() {
  BLEScanResults* results = scanner->start(5, false);

  bool found = false;
  int rssi = 0;

  for (int i = 0; i < results->getCount(); i++) {
    BLEAdvertisedDevice device = results->getDevice(i);

    if (device.haveName() &&
        String(device.getName().c_str()) == TARGET_NAME) {

      found = true;
      rssi = device.getRSSI();
      lastSeen = millis();
      break;
    }
  }

  if (found) {
    if (!present) {
      present = true;

      Serial.printf("PRESENT,%lu,%s,%d\n",
                    millis(), TARGET_NAME, rssi);
    }

    Serial.printf("SEEN,%lu,%s,%d\n",
                  millis(), TARGET_NAME, rssi);
  }

  else if (present &&
           millis() - lastSeen >= ABSENCE_TIMEOUT) {

    present = false;

    Serial.printf("ABSENT,%lu,%s,\n",
                  millis(), TARGET_NAME);
  }

  scanner->clearResults();
  delay(1000);
}