import asyncio
from bleak import BleakScanner

async def main():
    devices = await BleakScanner.discover(
        timeout=15,
        return_adv=True,
    )

    for addr, (device, adv) in devices.items():
        if device.name == "BLE_X":
            print("=" * 50)
            print("Name:", device.name)
            print("Address:", addr)
            print("RSSI:", adv.rssi)
            print("Services:", adv.service_uuids)
            print("Manufacturer:", adv.manufacturer_data)
            print("Service Data:", adv.service_data)

asyncio.run(main())