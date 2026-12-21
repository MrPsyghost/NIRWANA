# Project NIRWANA

**A universal reverse-engineering environment.**

![Status](https://img.shields.io/badge/status-early_development-orange)
![Language](https://img.shields.io/badge/language-Python-blue)
![Version](https://img.shields.io/badge/version-0.0.1-purple)

## Overview

Project NIRWANA is an experimental reverse-engineering environment designed to investigate, understand and document the internal workings of software, hardware, firmware, binary formats and communication protocols.

Rather than relying on multiple disconnected utilities, NIRWANA aims to provide a unified, modular workspace for reverse engineering.

The long-term goal is to develop a comprehensive reverse-engineering IDE that allows researchers to move from discovery to analysis, experimentation and implementation within a single environment.

## Philosophy

**Discover. Analyze. Understand. Reconstruct.**

NIRWANA is built around a few fundamental principles:

- Understand systems rather than blindly manipulate them.
- Prioritize evidence over assumptions.
- Make experiments reproducible.
- Separate verified findings from hypotheses.
- Build reusable tools from individual research experiments.
- Maintain a modular and extensible architecture.

## Planned Capabilities

| Domain | Capabilities |
|---|---|
| Binary Analysis | Hex editor, signature detection, binary structure analysis |
| Software Analysis | Executable inspection, disassembly and static analysis |
| Hardware Analysis | Device discovery and hardware interface inspection |
| Firmware Analysis | Firmware extraction, identification and inspection |
| Bluetooth | BLE scanning, GATT enumeration and RFCOMM analysis |
| Protocol Analysis | Packet inspection, parsing and protocol reconstruction |
| Cryptographic Analysis | Algorithm identification and checksum analysis |
| Android Analysis | APK inspection, DEX analysis and native library inspection |
| Research Workspace | Experiment management, documentation and findings |

## Architecture

NIRWANA is intended to use a modular architecture.

```text
                  NIRWANA
                     |
              Research Workspace
                     |
     +---------------+---------------+
     |               |               |
  Analysis        Discovery      Experimentation
     |               |               |
  Binary          Bluetooth       Protocols
  Software        Hardware        Parsers
  Firmware        Interfaces      Test Clients
  Android         Devices         Validation
```

Each module should operate independently while sharing common interfaces and research infrastructure.

## Repository Structure

```text
NIRWANA/
├── src/
│   ├── bluetooth/
│   ├── binary/
│   └── protocols/
├── experiments/
│   └── nirvana-x-tws/
│       ├── captures/
│       ├── apks/
│       ├── decompiled/
│       ├── scripts/
│       └── NOTES.md
├── tools/
│   └── platform-tools/
├── docs/
├── tests/
├── requirements.txt
├── .gitignore
└── README.md
```

Sensitive research artifacts and third-party binaries are maintained locally and excluded from version control.

## Research Experiments

### EXP-001 — boAt Nirvana X TWS

**Started:** 22 December 2026  
**Status:** In progress  
**Domain:** Bluetooth, Android and protocol reverse engineering

The first research experiment investigates the proprietary communication protocol used by boAt Nirvana X TWS earbuds and the official boAt Hearables application.

#### Objectives

- Discover Bluetooth services and communication interfaces.
- Capture and analyze proprietary communication.
- Reconstruct application-level packet structures.
- Understand session initialization and encryption.
- Develop an independent device controller.

#### Current Findings

- Proprietary BLE service and characteristic identified.
- Bluetooth RFCOMM transport identified.
- Application packet framing reconstructed.
- Preliminary CRC-32 checksum verification completed.
- AES-CBC encryption identified through preliminary static analysis.
- Candidate Beast Mode commands discovered.

Session initialization and device-specific command validation remain in progress.

See [Research Notes](experiments/nirvana-x-tws/NOTES.md) for detailed findings.

## Technology Stack

### Current

- Python
- Bleak
- Rich
- ADB
- Wireshark
- TShark
- JADX

The technology stack may evolve as the project expands. Performance-critical components may eventually be implemented in Rust.

## Development Roadmap

### Phase I — Research Foundation

- [x] Establish first research experiment
- [x] BLE advertisement scanner
- [x] GATT service enumeration
- [x] Bluetooth traffic analysis
- [ ] BTSnoop parser
- [ ] Binary signature detection
- [ ] Hexadecimal inspector
- [ ] Protocol parser framework

### Phase II — Analysis Toolkit

- [ ] Bluetooth analysis module
- [ ] Binary analysis module
- [ ] Android application analysis module
- [ ] Firmware inspection module
- [ ] Checksum analysis module
- [ ] Protocol reconstruction tools

### Phase III — Integrated Environment

- [ ] Graphical user interface
- [ ] Project and experiment management
- [ ] Interactive hex editor
- [ ] Packet visualization
- [ ] Integrated terminal
- [ ] Research documentation workspace
- [ ] Plugin architecture

### Phase IV — Universal Reverse-Engineering IDE

- [ ] Disassembly integration
- [ ] Debugger integration
- [ ] Hardware interface support
- [ ] Cross-platform support
- [ ] Extensible analysis engine
- [ ] Public release

## Project Status

NIRWANA is currently in its early experimental development stage.

The repository serves as both a research workspace and the foundation for a future integrated reverse-engineering environment.

Features, architecture and implementation details are subject to change.

## Responsible Use

Project NIRWANA is intended for legitimate research, education, interoperability and authorized security analysis.

Experiments should be conducted exclusively on systems and devices owned by the researcher or for which explicit authorization has been obtained.

Proprietary binaries, private communication captures, credentials and cryptographic secrets must not be redistributed through this repository.

## License

All rights reserved.

A distribution license may be selected before the project's public release.

## Author

**Shivay Puri (MrPsyghost)**

GitHub: [@mrpsyghost](https://github.com/mrpsyghost)

---

**PROJECT NIRWANA**

*Understand what was never meant to be understood.*