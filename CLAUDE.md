# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Purpose

Automate generation of spectrum occupancy reports from NBTC (National Broadcasting and Telecommunications Commission, Thailand) measurement data. The input data consists of CSV exports from spectrum monitoring stations.

## Environment

- Use `uv venv` for Python virtual environment management
- Do not commit or push to GitHub unless explicitly told

## Data Structure

```
data/{Province}/{Month}/Pro {N}/Occupancy vs. Channel (Task {ID} {Band|All Single Channels}){FreqStart}-{FreqEnd}.csv
```

- **Province**: Monitoring station location (e.g., `Chaiyapoom`)
- **Month**: Measurement period (e.g., `Feb`)
- **Pro {N}**: Profile number (1-11), each covering different frequency ranges
- **CSV filename encodes**: Task ID, band type (Band 1-7 or "All Single Channels"), and frequency range in MHz

## CSV Format

Each CSV has a 3-section header:
1. **Row 1-2**: Task metadata — Task ID, storage interval, operator, measurement duration, station name, coordinates, antenna/polarization
2. **Row 4-5**: Band info — band number, start/stop frequency (MHz), bandwidth (kHz)
3. **Row 7+**: Channel data — Channel No., Frequency (MHz), Maximum Occupancy (%), Average Occupancy (%), Maximum Field Strength (dBuV/m), Average Field Strength (dBuV/m)

Key fields for occupancy analysis are **Frequency (MHz)**, **Maximum Occupancy (%)**, and **Average Occupancy (%)**.

## Profile Frequency Ranges

Profiles cover the full spectrum from 30 MHz to 3000 MHz across different band allocations. A single profile may have multiple bands (separate CSV files) or use "All Single Channels" for continuous measurement.
