import asyncio
from datetime import datetime
from bleak import BleakClient, BleakScanner
from rich.console import Console

DEVICE_NAME = 'BLE_X'
CHAR_UUID = "77777777-7777-7777-7777-777777777777"


console = Console()

def on_packet(sender, data: bytearray):
    timestamp = datetime.now().strftime("%H:%M:%S.%f")[:-3]

    console.print(
        f'[dim]{timestamp}[/dim] '
        f'[bold green][RX][/bold green] '
        f'[cyan]{len(data):03d} bytes[/cyan] '
        f'[yellow]{data.hex(" ").upper()}[/yellow]'
    )

async def main():
    with console.status('[bold blue]Scanning for target...', spinner='dots'):
        device = await BleakScanner.find_device_by_name(
            DEVICE_NAME,
            timeout=15,
        )

    if not device:
        console.print('[bold red][-] Target not found!')
        return

    async with BleakClient(device, timeout=30) as client:
        console.print(f'[bold blue]Connecting with "{device.name}"...')
        console.print(f'[bold green][+] Connected')

        await client.start_notify(CHAR_UUID, on_packet)

        console.print('[bold green][+] Subscribed')
        console.print('[bold cyan][*] Listening to packets...')
        console.print('[dim]Press Ctrl+C to terminate.')

        try:
            await asyncio.Event().wait()
        finally:
            if client.is_connected:
                await client.stop_notify(CHAR_UUID)

try:
    asyncio.run(main())
except KeyboardInterrupt:
    console.print('\n[bold red][!] Session terminated.')