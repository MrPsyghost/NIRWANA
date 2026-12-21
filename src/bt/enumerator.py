import asyncio
from bleak import BleakClient, BleakScanner
from rich.console import Console

DEVICE_NAME = 'BLE_X'
DEVICE_NAME_OG = 'Nirwana X TWS'


console = Console()

async def main():
    with console.status(f'[bold blue]Searching for "{DEVICE_NAME}" ({DEVICE_NAME_OG})...', spinner='dots'):
        device = await BleakScanner.find_device_by_name(
            DEVICE_NAME,
            timeout=15,
        )

    if not device:
        console.print('[bold red][-] Device not found!')
        return

    console.print(f'[bold green][+] Found {device.name}')
    console.print(f'[bold green][+] Address {device.address}')

    async with BleakClient(device, timeout=30) as client:
        console.print(f'[bold blue]Connecting with "{device.name}"...')
        console.print(f'[bold green][+] Connected')

        for service in client.services:
            console.print(f'\n[bold blue][SERVICE] {service.uuid}')
            console.print(f'[bold blue]   Description: {service.description}')

            for char in service.characteristics:
                console.print(f'[bold blue]\n   [CHAR] {char.uuid}')
                console.print(f'[bold blue]\tHandle: {char.handle}')
                console.print(f'[bold blue]\tDescription: {char.description}')
                console.print(f'[bold blue]\tProperties: {char.properties}')

                for desc in char.descriptors:
                    console.print(f'[bold blue]\t[DESC] {desc.uuid}')

asyncio.run(main())