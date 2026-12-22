import hashlib
import struct
import zlib
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes


MARKER = 0x9F
IV = bytes(range(16))


def pack_frame(payload: bytes) -> bytes:
    inner = b'HEAD' + struct.pack('<I', len(payload)) + payload + struct.pack('<I', zlib.crc32(payload)) + b'TAIL'

    return bytes([MARKER]) + struct.pack('<I', len(inner)) + inner


def unpack_frame(frame: bytes) -> bytes:
    if len(frame) < 21 or frame[0] != MARKER:
        raise ValueError('Invalid outer frame.')

    if int.from_bytes(frame[1:5], 'little') != len(frame) - 5:
        raise ValueError('Outer length mismatch.')

    if frame[5:9] != b'HEAD' or frame[-4:] != b'TAIL':
        raise ValueError('Invalid framing signatures.')

    size = int.from_bytes(frame[9:13], 'little')

    if len(frame) != size + 21:
        raise ValueError('Payload length mismatch.')

    payload = frame[13:13 + size]

    checksum = int.from_bytes(
        frame[13 + size:17 + size],
        'little'
    )

    if zlib.crc32(payload) != checksum:
        raise ValueError('CRC-32 mismatch')

    return payload


def derive_session(client: bytes, peer: bytes) -> tuple[bytes, bytes]:
    size = max(len(client), len(peer))

    client = client.ljust(size, b'\x00')
    peer = peer.ljust(size, b'\x00')

    mixed = bytearray()

    for i, (a, b) in enumerate(zip(client, peer)):
        operations = (
            a + b,
            a * b,
            a & b,
            a | b,
            a ^ b,
            a * a + b * b,
        )

        mixed.append(operations[i%6] & 0xFF)

    digest = hashlib.sha256(mixed).digest()
    key = digest[::2]

    return digest, key


def encrypt(payload: bytes, key: bytes) -> bytes:
    size = ((len(payload) + 15) // 16) * 16
    padded = payload.ljust(size, b'\x00')

    cipher = Cipher(
        algorithms.AES(key),
        modes.CBC(IV),
    ).encryptor()

    return cipher.update(padded) + cipher.finalize()


def decrypt(payload: bytes, key: bytes) -> bytes:
    if len(payload) % 16:
        raise ValueError('Invalid ciphertext length')

    cipher = Cipher(
        algorithms.AES(key),
        modes.CBC(IV),
    ).decryptor()

    return cipher.update(payload) + cipher.finalize()