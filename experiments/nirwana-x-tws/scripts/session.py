import socket
import struct
import secrets
import questionary
from questionary import Style
from rich.table import Table
from rich.console import Console
from protocol import pack_frame, unpack_frame, derive_session, encrypt, decrypt

ADDRESS = "90:A0:BE:EB:83:2B"
CHANNEL = 13
EQ_BANDS = [60, 120, 250, 750, 2000, 5000, 15000]
TOUCH_SIDES = {
    "Left": 0x01,
    "Right": 0x02,
}

TOUCH_GESTURES = {
    "Single Tap": 0x01,
    "Double Tap": 0x02,
    "Triple Tap": 0x03,
    "Long Press": 0x04,
}

TOUCH_ACTIONS = {
    "Disable": 0x00,
    "Previous Track": 0x01,
    "Next Track": 0x02,
    "Volume Up": 0x05,
    "Volume Down": 0x06,
    "Google Assistant": 0x09,
    "Play/Pause": 0x0A,
    "Beast Mode": 0x0B,
    "Spatial Mode": 0x0C,
}


console = Console()


def recv_exact(client, size):
    buffer = bytearray()

    while len(buffer) < size:
        chunk = client.recv(size - len(buffer))

        if not chunk:
            raise ConnectionError('Connection closed.')

        buffer.extend(chunk)

    return bytes(buffer)


def receive_packet(client, first_byte=b""):
    header = first_byte + recv_exact(client, 5 - len(first_byte))

    if header[0] != 0x9F:
        raise ValueError('Invalid packet marker.')

    size = struct.unpack('<I', header[1:5])[0]

    if not 16 <= size <= 65536:
        raise ValueError('Invalid frame size.')

    frame = header + recv_exact(client, size)

    return unpack_frame(frame)


def send_packet(client, payload):
    frame = pack_frame(payload)

    console.print(f'[dim][TX PAYLOAD] {payload.hex(" ").upper()}',)
    console.print(f'[dim][TX PAYLOAD] {frame.hex(" ").upper()}',)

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

    size = struct.unpack('<H', response[2:4])[0]
    challenge_size = response[4]
    peer_challenge = response[5:]

    if size != challenge_size + 1:
        raise ValueError('Invalid payload length.')

    if len(peer_challenge) != challenge_size:
        raise ValueError('Invalid device challenge length.')

    console.print('[green][+] Device challenge received.')

    digest, key = derive_session(
        challenge,
        peer_challenge
    )

    console.print(f'[cyan]Digest length: {len(digest)}')
    console.print(f'[cyan]Key length: {len(key)}')

    console.print('[green][+] Session key derived.')

    verification = b'\x03\x10' + struct.pack('<H', len(digest) + 1) + bytes([len(digest)]) + digest

    assert len(verification) == 37

    send_packet(client, verification)

    console.print('[green][+] Verification sent.')

    response = receive_packet(client)

    console.print(f'[cyan][RX] {response.hex(" ").upper()}')

    if response[:2] != b'\x00\x10' or response[4:] != b'connect success.':
        raise ValueError('Handshake not accepted.')

    console.print('[bold green][+] HANDSHAKE SUCCESSFUL!')

    return key


def listen_for_responses(client, key, timeout=3):
    original_timeout = client.gettimeout()

    try:
        while True:
            client.settimeout(timeout)

            try:
                first_byte = client.recv(1)
            except TimeoutError:
                break

            if not first_byte:
                raise ConnectionError('Connection closed.')

            client.settimeout(original_timeout)

            response = receive_packet(client, first_byte)
            plaintext = decrypt(response, key)

            console.print(f'[yellow][RX EXTRA] {plaintext.hex(" ").upper()}',)

    finally:
        client.settimeout(original_timeout)


def send_command(client, key, command):
    console.print(f'[dim][TX PLAINTEXT] {command.hex(" ").upper()}')

    encrypted = encrypt(command, key)
    send_packet(client, encrypted)

    try:
        first_byte = client.recv(1)
    except TimeoutError:
        console.print('[yellow][!] No response from device.')
        return None

    if not first_byte:
        raise ConnectionError('Connection closed.')

    response = receive_packet(client, first_byte)
    plaintext = decrypt(response, key)

    console.print(f'[dim][RX PLAINTEXT] {plaintext.hex(" ").upper()}')

    listen_for_responses(client, key)

    return plaintext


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


def get_spatial_mode(client, key):
    command = bytes.fromhex("08 63 02 00 15 01")

    return send_command(client, key, command)


def set_spatial_mode(client, key, enabled: bool):
    command = bytes([
        0x08, 0x63,
        0x03, 0x00,
        0x15, 0x02,
        0x01 if enabled else 0x02
    ])

    return send_command(client, key, command)


def get_battery(client, key, device_id):
    command = bytes([
        0x08, 0x63,
        0x02, 0x00,
        0x04,
        device_id
    ])

    response = send_command(client, key, command)

    if response is None:
        return None

    if len(response) < 13:
        return None

    if response[:2] != b'\x00\x60':
        return None

    if response[4:6] != b'\x08\x63':
        return None

    if response[10:12] != bytes([0x04, device_id]):
        return None

    battery = response[12]

    if not 0 <= battery <= 100:
        return None

    return battery


def show_battery_levels(client, key):
    devices = {
        'Left Earbud': 0x01,
        'Right Earbud': 0x02,
        'Charging Case': 0x03,
    }

    table = Table(title="NIRWANA | Battery Monitor")

    table.add_column("Device", style="cyan")
    table.add_column("Battery")
    table.add_column("Level")

    for name, device_id in devices.items():
        battery = get_battery(client, key, device_id)

        if battery is None:
            table.add_row(
                name,
                "[yellow]Unavailable",
                "-"
            )
            continue

        color = (
            'green' if battery >= 50 else
            'yellow' if battery >= 20 else
            'red'
        )

        filled = battery // 5
        bar = "█" * filled + "░" * (20 - filled)

        table.add_row(
            name,
            f'[{color}]{battery}%',
            f'[{color}]{bar}',
        )

    console.print(table)


def get_equalizer(client, key):
    command = bytes.fromhex('08 63 02 00 13 05')

    response = send_command(client, key, command)

    if response is None:
        return None

    if len(response) < 20 or response[10] != 0x13:
        console.print('[red][-] Invalid EQ response.')
        return None

    raw_gains = response[13:20]
    gains = [value - 5 for value in raw_gains]

    table = Table(title='NIRWANA | Equalizer')

    table.add_column("Frequency", style="cyan")
    table.add_column("Raw Value")
    table.add_column("Gain")

    for freq, raw, gain in zip(EQ_BANDS, raw_gains, gains):
        table.add_row(
            f'{freq} Hz',
            f'0x{raw:02X}',
            f'{gain:+} dB',
        )

    console.print(table)

    return gains


def set_equalizer(client, key, gains):
    if len(gains) != 7:
        raise ValueError('Exactly seven EQ bands are required.')

    if any(not isinstance(g, int) or not -5 <= g <= 5 for g in gains):
        raise ValueError('Gain must be an integer between -5 and +5.')

    encoded = bytes(gain + 5 for gain in gains)

    command = bytes.fromhex('08 63 09 00 13 04') + encoded

    return send_command(client, key, command)


def edit_equalizer(client, key):
    gains = []

    for freq in EQ_BANDS:
        value = questionary.text(
            f'{freq} Hz (-5 to +5 dB)',
            default='0',
            validate=lambda x: (
                x.lstrip("-").isdigit()
                and -5 <= int(x) <= 5
            ) or 'Enter an integer between -5 and +5.'
        ).ask()

        if value is None:
            return

        gains.append(int(value))

    set_equalizer(client, key, gains)
    get_equalizer(client, key)


def get_touch_mapping(client, key):
    command = bytes.fromhex('08 63 01 00 10')

    console.print('[bold cyan][*] Requesting touch mappings...')

    return send_command(client, key, command)


def set_touch_mapping(client, key, side, gesture, action):
    command = bytes([
        0x08, 0x63,
        0x04, 0x00,
        0x01,
        TOUCH_SIDES[side],
        TOUCH_GESTURES[gesture],
        TOUCH_ACTIONS[action]
    ])

    return send_command(client, key, command)


def edit_touch_mapping(client, key):
    side = questionary.select(
        'Select earbud',
        choices=list(TOUCH_SIDES)
    ).ask()

    if side is None:
        return

    gesture = questionary.select(
        'Select gesture',
        choices=list(TOUCH_GESTURES)
    ).ask()

    if gesture is None:
        return

    action = questionary.select(
        'Select action',
        choices=list(TOUCH_ACTIONS)
    ).ask()

    if action is None:
        return

    set_touch_mapping(
        client, key, side, gesture, action
    )

    get_touch_mapping(client, key)


def show_menu(client, key):
    style = Style([
        ('question', 'fg:#00ffff bold'),
        ('pointer', 'fg:#00ffff bold'),
        ('highlighted', 'fg:#00ffff bold'),
        ('answer', 'fg:#00ff00 bold'),
    ])

    actions = {
        "Enable Spatial Mode": lambda: set_spatial_mode(client, key, True),
        "Disable Spatial Mode": lambda: set_spatial_mode(client, key, False),
        "Get Spatial Mode Status": lambda: get_spatial_mode(client, key),

        "Enable In-Ear Detection": lambda: set_in_ear_detection(client, key, True),
        "Disable In-Ear Detection": lambda: set_in_ear_detection(client, key, False),
        "Get In-Ear Detection Status": lambda: get_in_ear_detection(client, key),

        "Show Battery Levels": lambda: show_battery_levels(client, key),

        "Get Equalizer Settings": lambda: get_equalizer(client, key),
        "Custom Equalizer": lambda: edit_equalizer(client, key),
        "Test EQ": lambda: set_equalizer(
            client, key, [-2, -5, 0, 0, 0, 0, 0]
        ),
        "Restore Previous EQ Values": lambda: set_equalizer(
            client, key, [0, -5, 0, 0, 0, 0, 0]
        ),

        "Get Touch Mappings": lambda: get_touch_mapping(client, key),
        "Customize Touch Controls": lambda: edit_touch_mapping(client, key),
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