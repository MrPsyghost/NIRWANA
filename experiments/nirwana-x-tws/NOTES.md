# Project NIRWANA — Nirvana X TWS

## 1. Overview

**Research target:** boAt Nirvana X TWS  
**Application:** boAt Hearables  
**Android package:** `com.boAt.hearables`  
**Research started:** 22 December 2026  
**Status:** In progress

### Objectives

- Reverse-engineer the proprietary Bluetooth communication protocol.
- Understand packet serialization, encryption and session initialization.
- Develop an independent Python controller.
- Control earbud features without the official Android application.
- Develop reusable reverse-engineering modules for Project NIRWANA.

---

## 2. Tools

| Tool | Purpose |
|---|---|
| Python | Scripting and protocol implementation |
| Bleak | BLE scanning and GATT enumeration |
| Rich | Terminal interface |
| ADB | Android application and log extraction |
| Wireshark | Bluetooth packet analysis |
| TShark | Automated packet analysis |
| JADX | Android application decompilation |
| PowerShell | Automation and binary inspection |

---

## 3. Device Discovery

The earbuds advertise a BLE device named `BLE_X`.

### Advertisement information

- Device name: `BLE_X`
- Manufacturer identifier: `49705` (`0xC229`)
- Google Fast Pair service: `0xFE2C`
- Bluetooth address: Randomized

### GATT services

| UUID | Description |
|---|---|
| `00001800-0000-1000-8000-00805f9b34fb` | Generic Access |
| `00001801-0000-1000-8000-00805f9b34fb` | Generic Attribute |
| `66666666-6666-6666-6666-666666666666` | Proprietary service |
| `0000fe2c-0000-1000-8000-00805f9b34fb` | Google Fast Pair |

### Proprietary characteristic

```text
Service:
66666666-6666-6666-6666-666666666666

Characteristic:
77777777-7777-7777-7777-777777777777

Handle:
23 (0x0017)

Properties:
- Notify
- Write
- Write Without Response

Descriptor:
00002902-0000-1000-8000-00805f9b34fb
```

BLE connection and notification subscription were successful. However, no useful notifications were received during the initial experiment.

---

## 4. Bluetooth Traffic Capture

### Methodology

1. Enable Android Bluetooth HCI snoop logging.
2. Connect the earbuds to the Android device.
3. Launch boAt Hearables.
4. Toggle Beast Mode repeatedly.
5. Generate an Android bug report.
6. Transfer the report using wireless ADB.
7. Extract and analyze Bluetooth captures.

### Capture directory

```text
FS/data/misc/bluetooth/logs/
```

### Relevant files

```text
btsnoop_hci.log
btsnoop_hci.log.last
BT_HCI_2026_1222_033140.cfa
BT_HCI_2026_1222_033715.cfa
BT_HCI_2026_1222_034116.cfa
BT_HCI_2026_1222_034504.cfa.curf
```

The primary snoop logs contained 113,663 packets combined but no decoded ATT traffic.

The earlier CFA captures contained useful ATT, SDP and RFCOMM traffic.

### CFA file format

Binary header:

```hex
62 74 73 6E 6F 6F 70 00
00 00 00 01
00 00 03 EA
```

| Offset | Size | Meaning |
|---|---:|---|
| 0x00 | 8 bytes | BTSnoop magic signature |
| 0x08 | 4 bytes | Format version: 1 |
| 0x0C | 4 bytes | Data link type: 1002 |

The CFA files use the standard BTSnoop format with Bluetooth HCI H4 encapsulation.

---

## 5. Proprietary Transport

The most relevant capture is:

```text
BT_HCI_2026_1222_033140.cfa
```

Frame 810 contains:

```text
RFCOMM Sent SABM Channel=13
UUID: 66666666-6666-6666-6666-666666666666
```

This confirms the establishment of an RFCOMM connection associated with the proprietary UUID.

Subsequent frames contain bidirectional application data.

### Wireshark filters

```text
btatt
```

```text
btrfcomm
```

```text
btatt || btrfcomm || btsdp
```

```text
btl2cap.cid == 0x0004
```

```text
btrfcomm && frame.number >= 810 && frame.number <= 890
```

Note: Filtering with `btrfcomm.dlci == 13` returned no results. The displayed channel number should not be assumed to equal the raw DLCI field.

### TShark extraction

```powershell
$tshark = "C:\Program Files\Wireshark\tshark.exe"

& $tshark `
    -r .\captures\BT_HCI_2026_1222_033140.cfa `
    -Y "btrfcomm && frame.number >= 810 && frame.number <= 890" `
    -x
```

---

## 6. Application Protocol

### Packet structure

The proprietary protocol uses recognizable framing signatures.

```text
+--------------+
| Start Marker |
+--------------+
| Outer Length |
+--------------+
| HEAD         |
+--------------+
| Payload Size |
+--------------+
| Payload      |
+--------------+
| CRC-32       |
+--------------+
| TAIL         |
+--------------+
```

| Field | Size | Value / Description |
|---|---:|---|
| Start marker | 1 byte | `0x9F` |
| Outer length | 4 bytes | Little-endian |
| Header | 4 bytes | ASCII `HEAD` |
| Payload length | 4 bytes | Little-endian |
| Payload | Variable | Plaintext or ciphertext |
| Checksum | 4 bytes | CRC-32, little-endian |
| Footer | 4 bytes | ASCII `TAIL` |

Proposed length relationships:

```text
Outer length = Payload length + 16
Total frame size = Payload length + 21
```

These relationships are consistent with the inspected frames but should be tested against additional captures.

### Signatures

```hex
HEAD = 48 45 41 44
TAIL = 54 41 49 4C
```

### Checksum

Standard CRC-32 was reported to match three captured frames during initial analysis.

The checksum is serialized in little-endian order.

Further validation against the complete capture is pending.

---

## 7. Encryption

### Identified algorithm

```text
AES/CBC/NoPadding
```

The algorithm was identified during preliminary DEX bytecode inspection of the official application.

Observed encrypted payload lengths include:

| Hexadecimal | Decimal |
|---|---:|
| `0x10` | 16 bytes |
| `0x20` | 32 bytes |
| `0x40` | 64 bytes |

These lengths are consistent with the AES block size of 16 bytes.

### Unknown parameters

- AES key size
- Key derivation mechanism
- Initialization vector handling
- Session key lifecycle
- Application-level padding
- Complete handshake implementation

---

## 8. Session Initialization

The captured RFCOMM session includes a plaintext response:

```text
connect success.
```

Several structured messages precede this response. Subsequent messages appear to contain encrypted payloads.

The purpose and structure of each handshake message remain unverified.

---

## 9. APK Analysis

### Package

```text
com.boAt.hearables
```

The application contains multiple DEX files and native libraries, supporting multiple Bluetooth platforms.

### Extraction

```powershell
.\adb.exe shell pm path com.boAt.hearables
```

```powershell
New-Item -ItemType Directory -Path .\boat_apks -Force

.\adb.exe shell pm path com.boAt.hearables |
    ForEach-Object {
        $path = ($_ -replace "^package:", "").Trim()
        .\adb.exe pull $path .\boat_apks\
    }
```

### Identified classes

The following responsibilities are based on preliminary static analysis. Some require further validation.

| Class | Responsibility |
|---|---|
| `ej0` | Bluetooth UUID constants |
| `fj0` | Serializable connection configuration |
| `ll0` | BLE/GATT connection management |
| `mbc` | Bluetooth Classic connection management |
| `i80` | RFCOMM socket implementation |
| `nbc` | RFCOMM socket implementation |
| `h80` | BES-related device operations |
| `fz5` | Beast Mode operations |
| `cv1` | Command construction |
| `pi0` | Protocol handling |
| `txc` | Packet framing and parsing |
| `mxe` | AES encryption and decryption |

### UUID configuration

```java
// ej0
public static final UUID b = UUID.fromString(
    "66666666-6666-6666-6666-666666666666"
);

public static final UUID c = UUID.fromString(
    "77777777-7777-7777-7777-777777777777"
);
```

### Configuration accessors

```java
// fj0
public void y(UUID uuid) {
    this.b = uuid;
}

public UUID l() {
    return this.b;
}
```

Proposed readable names:

```text
fj0   -> BluetoothConfig
y()   -> setServiceUUID()
l()   -> getServiceUUID()
```

These names are research annotations, not original source identifiers.

---

## 10. Beast Mode

### Candidate execution path

```text
fz5.n() / fz5.i()
        |
        v
h80.m1(boolean)
        |
        v
h80$z0.invokeSuspend()
        |
        v
h80.j1()
        |
        v
cv1.H()
        |
        v
pi0 / txc / mxe
        |
        v
Bluetooth RFCOMM
```

### Candidate command fields

| Field | Value |
|---|---|
| Command family | `0x6308` |
| Beast Mode selector | `0x81` |
| Enable | `0x01` |
| Disable | `0x00` |

### Inferred plaintext commands

```hex
ON:  08 63 02 00 81 01
OFF: 08 63 02 00 81 00
```

**Status: UNVERIFIED**

These commands were inferred from preliminary static analysis of the BES-related implementation. They have not been validated against decrypted captures or confirmed to work with Nirvana X TWS.

Do not transmit unverified commands directly.

---

## 11. Research Progress

- [x] Device identification
- [x] BLE advertisement analysis
- [x] GATT service enumeration
- [x] BLE connection establishment
- [x] Bluetooth traffic extraction
- [x] CFA file format identification
- [x] Proprietary RFCOMM transport identification
- [x] Initial packet framing analysis
- [x] Preliminary checksum verification
- [x] Encryption algorithm identification
- [x] Candidate Beast Mode command discovery
- [ ] Complete session handshake analysis
- [ ] Encryption parameter analysis
- [ ] Independent packet parser
- [ ] Validate decrypted captures
- [ ] Verify device-specific commands
- [ ] Independent RFCOMM client
- [ ] Beast Mode control
- [ ] Battery status retrieval
- [ ] Equalizer control
- [ ] Complete Python SDK
- [ ] Integration into Project NIRWANA

---

## 12. Next Research Session

Priority targets:

```text
pi0
txc
mxe
cv1
```

### Planned work

1. Understand the session state machine.
2. Verify packet framing and checksum implementation.
3. Analyze captured messages offline.
4. Confirm the device-specific command implementation.
5. Develop a Python packet parser.
6. Implement and test an independent Bluetooth controller.

---

## 13. Potential NIRWANA Modules

Reusable tools arising from this experiment:

- BLE advertisement scanner
- GATT service explorer
- Binary signature analyzer
- BTSnoop capture parser
- Bluetooth protocol analyzer
- Hexadecimal packet inspector
- Packet structure visualizer
- Checksum identification utility
- Android APK inspector
- DEX class and method explorer
- Protocol documentation system

The Nirvana X TWS experiment is the first research target of Project NIRWANA, not its primary purpose.

NIRWANA is intended to become a universal reverse-engineering environment for software, hardware, firmware, binaries and communication protocols.

---

## 14. Research Data and Security

Do not commit the following to GitHub:

- Original proprietary APKs
- Decompiled application source
- Complete Android bug reports
- Unredacted Bluetooth captures
- Device identifiers
- Cryptographic secrets
- External tool binaries

Maintain local backups of research artifacts.

All active testing should be restricted to owned or explicitly authorized devices. Avoid unverified firmware, OTA and destructive commands.

---

## Research Log

### 2026-12-22 — Session 001

**Status:** Completed  
**Session ended:** Approximately 04:30 IST

Successfully identified the proprietary Bluetooth transport, initial packet structure, encryption algorithm and candidate Beast Mode commands.

The next session will focus on protocol session initialization and validation of the preliminary findings.

---

*Project NIRWANA — Universal Reverse Engineering Environment*

*Research conducted by MrPsyghost.*