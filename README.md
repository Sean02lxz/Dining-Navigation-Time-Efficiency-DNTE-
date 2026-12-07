
# DNTE — Dining Navigation & Time Efficiency

ITEC 4010 — Systems Analysis and Design
York University | Fall 2026

## Overview

DNTE helps users at York University's Keele Campus find
time-efficient dining options based on their location,
food preferences, dietary requirements and available time.

The system compares dining establishments using:

**TTE = Walking Time + Estimated Wait Time + Preparation Time**

The application follows the Model-View-Controller (MVC)
architecture and supports both desktop and mobile interfaces.

## Project Structure

    DNTE/
    ├── app.py           # Application entry point
    ├── controllers/     # Request handling and validation
    ├── models/          # Business logic and data access
    ├── data/            # Establishment and historical datasets
    ├── scripts/         # Synthetic data generation
    ├── static/          # CSS and JavaScript
    ├── templates/       # HTML interface
    ├── tests/           # Automated backend tests
    ├── requirements.txt
    └── README.md

## Setup and Run Instructions

Requires Python 3.13.

Download or clone the repository and open a terminal
in the directory containing app.py.

Create a virtual environment:

Windows:

    python -m venv .venv

MacOS / Linux:

    python3 -m venv .venv

Activate the virtual environment.

Windows:

    .\.venv\Scripts\Activate.ps1

macOS / Linux:

    source .venv/bin/activate

Install the required dependencies:

    python -m pip install -r requirements.txt

Run the application:

    python app.py

Open the application in your browser:

http://127.0.0.1:5000

No external database or API key is required.

## Implemented vs. Simulated Components

### Implemented

- Manual and GPS-assisted location selection
- Food and dietary preference filtering
- Historical wait-time estimation
- TTE calculation, ranking and time-budget comparison
- Operating hours validation
- Interactive campus schematic map
- Google Maps directions
- Responsive desktop and mobile interfaces

### Simulated or Approximated

- Historical queue observations are synthetically generated.
- Preparation times use establishment-category constants.
- Walking distances are geographically approximated.
- GPS selects the nearest supported campus location.
- Some operating hours and food classifications are inferred.

Live queue monitoring, POS integration and user-reported
queue updates are not implemented in this prototype.

## Testing

Run the automated test suite:

    python -m unittest discover -s tests -v

Recorded results: 28 out of 28 tests passed.

Manual frontend testing is pending.

---

DNTE is an academic prototype, not an official
York University dining service.
