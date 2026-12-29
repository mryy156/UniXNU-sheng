#!/usr/bin/env python3
"""Host-side static contract check for ShengBattery's AppleSmartBatteryPack/Bank publication.

This does not replace a kernel build or on-device powerd test. It guards the exact class names, lookup keys,
registration order and rollback switches that the battery-health change depends on.
"""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "package" / "ShengBattery.cpp"


def main() -> int:
    text = SRC.read_text(encoding="utf-8")
    errors = []

    def require(cond, message):
        if not cond:
            errors.append(message)

    for name in ("AppleSmartBatteryPack", "AppleSmartBatteryBank"):
        require(f"class {name} : public IOService" in text, f"missing class {name}")
        require(f"OSDeclareDefaultStructors({name})" in text, f"missing OSDeclareDefaultStructors({name})")
        require(f"OSDefineMetaClassAndStructors({name}, IOService);" in text, f"missing OSDefineMetaClassAndStructors({name})")

    for key in (
        "ID", "BankCount", "BatteryInstalled", "Serial", "Battery Serial", "BatterySerialNumber",
        "Hardware Serial Number", "BatteryData", "StateOfCharge", "DesignCapacity", "AppleRawMaxCapacity",
        "NominalChargeCapacity", "FullChargeCapacity", "MaxCapacity", "PermanentFailureStatus",
        "Temperature", "VirtualTemperature", "AverageCurrent", "InstantAmperage", "FullyCharged",
        "CycleCount", "Voltage",
    ):
        require(f'"{key}"' in text, f"missing battery-health key {key}")

    for arg in ("battery-health-pack", "battery-health-bank"):
        require(f'PE_parse_boot_argn("{arg}"' in text, f"missing rollback boot arg {arg}")

    start = text.find("void publish() {")
    end = text.find("    void counters() {", start) if start >= 0 else -1
    require(start >= 0 and end > start, "could not delimit publish()")
    if start >= 0 and end > start:
        pub = text[start:end]
        require("publishHealthPack(s);" in pub, "publish() does not call publishHealthPack(s)")
        call = pub.find("publishHealthPack(s);")
        reg = pub.find("registerService();")
        require(call >= 0 and reg >= 0 and call < reg, "pack/BatteryData is not published before battery registerService()")

    pack_start = text.find("void publishHealthPack(")
    pack_end = text.find("    void recordRaw() {", pack_start) if pack_start >= 0 else -1
    require(pack_start >= 0 and pack_end > pack_start, "could not delimit publishHealthPack()")
    if pack_start >= 0 and pack_end > pack_start:
        pack = text[pack_start:pack_end]
        attach = pack.find("pack->attach(this)")
        setdata = pack.find('pack->setProperty("BatteryData", data)')
        pack_reg = pack.find("packNode->registerService(kIOServiceSynchronous);")
        bank_reg = pack.find("bankNode->registerService(kIOServiceSynchronous);")
        require(setdata >= 0 and attach >= 0 and setdata < attach, "pack BatteryData must be set before attach")
        require(attach >= 0 and pack_reg > attach, "pack must register after attach/start")
        require(bank_reg > pack_reg, "bank must register after pack registration")
        require("if (!healthPackEnabled)" in pack, "publishHealthPack lacks battery-health-pack disable path")

    require("void ShengBattery::free(void)" in text, "missing ShengBattery::free cleanup")
    free_start = text.find("void ShengBattery::free(void)")
    free_end = text.find("// Called by BatteryProbe.cpp", free_start) if free_start >= 0 else -1
    if free_start >= 0 and free_end > free_start:
        free = text[free_start:free_end]
        require("bankNode->detach(packNode)" in free, "free() does not detach bank from pack")
        require("packNode->detach(this)" in free, "free() does not detach pack from battery")
        require("IOPMPowerSource::free();" in free, "free() does not chain to IOPMPowerSource::free()")

    if errors:
        for error in errors:
            print("FAIL:", error, file=sys.stderr)
        return 1
    print("PASS battery health pack contract: classes, keys, ordering, rollback args, cleanup")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
