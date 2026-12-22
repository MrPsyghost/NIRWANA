import socket
from rich.console import Console

ADDRESS = "90:A0:BE:EB:83:2B"
CHANNEL = 13

console = Console()


def main():
    try:
        with socket.socket(socket.AF_BLUETOOTH, socket.SOCK_STREAM, socket.BTPROTO_RFCOMM) as client:
            client.settimeout(15)

            with console.status('[bold blue]Establishing RFCOMM connection...', spinner='dots'):
                client.connect((ADDRESS, CHANNEL))

            console.print('[bold green][+] Connected!')
            console.print(f"[cyan][*] Address: {ADDRESS}")
            console.print(f"[cyan][*] Channel: {CHANNEL}")

            console.input('[dim]Press Enter to continue...')
    except OSError as e:
        console.print(f'[bold red][-] {e}')

if __name__ == '__main__':
    main()