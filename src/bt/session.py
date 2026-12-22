import socket
import struct
import secrets
import questionary
from questionary import Style
from rich.console import Console
from src.protocols.protocol import pack_frame, unpack_frame, derive_session, encrypt, decrypt

ADDRESS = "90:A0:BE:EB:83:2B"
CHANNEL = 13

console = Console()


def recv_exact(client, size):
    buffer = bytearray()

    while len(buffer) < size:
        chunk = client.recv(size - len(buffer))

        if not chunk:
            raise ConnectionError('Connection closed.')

        buffer.extend(chunk)

    return bytes(buffer)


def receive_packet(client):
    header = recv_exact(client, 5)

    if header[0] != 0x9F:
        raise ValueError('Invalid packet marker.')

    size = struct.unpack('<I', header[1:5])[0]

    if not 16 <= size <= 65536:
        raise ValueError('Invalid frame size.')

    frame = header + recv_exact(client, size)

    return unpack_frame(frame)


def send_packet(client, payload):
    frame = pack_frame(payload)

    console.print(
        f"[TX PAYLOAD] {payload.hex(' ').upper()}",
        markup=False
    )

    console.print(
        f"[TX FRAME] {frame.hex(' ').upper()}",
        markup=False
    )

    client.sendall(frame)


def handshake(client):
    challenge = secrets.token_bytes(32)

    payload = b'\x01\x10' + struct.pack('<H', len(challenge) + 1) + bytes([len(challenge)]) + challenge

    send_packet(client, payload)
    console.print('[green][+] Client challenge sent.')

    response = receive_packet(client)
    
    console.print(f'[cyan][RX] {response.hex(" ").upper()}')

    if len(response) < 5 or response[:2] != b'\x02\x10':
        raise ValueError('Unexpected handshake response.')

    size = struct.unpack("<H", response[2:4])[0]
    challenge_size = response[4]
    peer_challenge = response[5:]

    if size != challenge_size + 1:
        raise ValueError("Invalid payload length")

    if len(peer_challenge) != challenge_size:
        raise ValueError("Invalid device challenge length")

    console.print('[green][+] Device challenge received.')

    digest, key = derive_session(
        challenge,
        peer_challenge
    )

    console.print(f'[cyan]Digest length: {len(digest)}')
    console.print(f'[cyan]Key length: {len(key)}')

    console.print('[green][+] Session key derived.')

    verification = b"\x03\x10" + struct.pack("<H", len(digest) + 1) + bytes([len(digest)]) + digest

    assert len(verification) == 37

    send_packet(client, verification)

    console.print("[green][+] Verification sent.")

    response = receive_packet(client)

    console.print(f'[cyan][RX] {response.hex(" ").upper()}')

    if response[:2] != b'\x00\x10' or response[4:] != b'connect success.':
        raise ValueError('Handshake not accepted.')

    console.print('[bold green][+] HANDSHAKE SUCCESSFUL!')

    return key


def send_command(client, key, command):
    console.print(f'[dim][TX PLAINTEXT] {command.hex(" ").upper()}', markup=False)

    encrypted = encrypt(command, key)
    send_packet(client, encrypted)

    response = receive_packet(client)
    plaintext = decrypt(response, key)

    console.print(f'[dim][RX PLAINTEXT] {plaintext.hex(" ").upper()}', markup=False)

    return plaintext


def set_beast_mode(client, key, enabled: bool):
    command = bytes([
        0x08, 0x63,
        0x02, 0x00,
        0x81,
        int(enabled)
    ])

    console.print(f'[bold blue][*] Requesting Beast Mode {"ON" if enabled else "OFF"}')

    return send_command(client, key, command)


def get_beast_mode(client, key):
    command = bytes.fromhex("08 63 02 00 81 FF")
    return send_command(client, key, command)


def get_in_ear_detection(client, key):
    command = bytes.fromhex("08 63 02 00 07 00")
    return send_command(client, key, command)


def set_in_ear_detection(client, key, enabled: bool):
    command = bytes([
        0x08, 0x63,
        0x03, 0x00,
        0x07, 0x00,
        int(enabled)
    ])

    return send_command(client, key, command)


def show_menu(client, key):
    style = Style([
        ("question", "fg:#00ffff bold"),
        ("pointer", "fg:#00ffff bold"),
        ("highlighted", "fg:#00ffff bold"),
        ("answer", "fg:#00ff00 bold"),
    ])

    actions = {
        "Enable Beast Mode": lambda: set_beast_mode(client, key, True),
        "Disable Beast Mode": lambda: set_beast_mode(client, key, False),
        "Get Beast Mode Status": lambda: get_beast_mode(client, key),

        "Enable In-Ear Detection": lambda: set_in_ear_detection(client, key, True),
        "Disable In-Ear Detection": lambda: set_in_ear_detection(client, key, False),
        "Get In-Ear Detection Status": lambda: get_in_ear_detection(client, key),
    }

    while True:
        choice = questionary.select(
            "NIRWANA",
            choices=[
                *actions.keys(),
                questionary.Separator(),
                "Disconnect",
            ],
            style=style,
            pointer=">",
            qmark="",
        ).ask()

        if choice is None or choice == "Disconnect":
            break

        actions[choice]()
        console.print()


def main():
    try:
        with socket.socket(socket.AF_BLUETOOTH, socket.SOCK_STREAM, socket.BTPROTO_RFCOMM) as client:
            client.settimeout(15)

            with console.status('[bold blue]Establishing RFCOMM connection...', spinner='dots'):
                client.connect((ADDRESS, CHANNEL))

            console.print('[bold green][+] RFCOMM connected!')

            key = handshake(client)

            console.print('[bold green][+] Secure session established!')

            show_menu(client, key)
            
            console.print('[yellow][*] Disconnecting...')
    except (OSError, ValueError) as e:
        console.print(f'[bold red][-] {e}')

if __name__ == '__main__':
    main()