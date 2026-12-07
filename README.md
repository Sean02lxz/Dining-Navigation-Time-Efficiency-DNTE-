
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
    ├── test_results.txt
    ├── EVALUATION.md
    └── README.md

## Setup and Run Instructions

Requires Python 3.13.

Download or clone the repository and open a terminal
in the directory containing app.py.

### 1. Create a virtual environment

Windows:

    python -m venv .venv

macOS / Linux:

    python3 -m venv .venv

### 2. Activate the virtual environment

Windows (PowerShell):

    .\.venv\Scripts\Activate.ps1

Windows (Command Prompt):

    .venv\Scripts\activate.bat

macOS / Linux:

    source .venv/bin/activate

### 3. Install the required dependencies

    python -m pip install -r requirements.txt

### 4. Run the application

    python app.py

### 5. Open the application

Visit the following address in your browser:

http://127.0.0.1:5000

No external database server or API key is required.

## Implemented vs. Simulated Components

### Implemented

- Manual and GPS-assisted location selection
- Food and dietary preference filtering
- Historical wait-time estimation
- TTE calculation, ranking and time-budget comparison
- Operating hours validation
- Interactive campus schematic map
- Google Maps walking directions
- Responsive desktop and mobile interfaces
- Session-based user reporting
- Duplicate report prevention and submission cooldown
- Administrator review flags for wait-time discrepancies

### Simulated or Approximated

- Historical queue observations are synthetically generated.
- Preparation times use establishment-category constants.
- Walking distances are geographically approximated.
- GPS selects the nearest supported campus location.
- Some operating hours and food classifications are inferred.

Live queue monitoring, POS integration and automated daily
data retrieval are not implemented in this prototype.

## User Reports and Data Integrity

Users can select an establishment to visit and provide
feedback after their estimated arrival time.

Users can report whether the queue is:

- Shorter than expected
- About right
- Longer than expected

To protect data integrity, user reports are stored separately
in SQLite and do not directly modify historical observations
or waiting-time estimates.

A review flag is generated when at least three distinct
browser sessions report the same direction of discrepancy
for the same establishment within 60 minutes.

Administrators can investigate flagged establishments and
collect verified observations before updating the historical
dataset.

### Reporting Restrictions

- One active visit per session.
- One report per visit.
- A 30-minute cooldown after successful submission.
- Reports expire 30 minutes after estimated arrival.
- Reporting is only available in current-time mode.

These restrictions reduce duplicate submissions but do not
guarantee protection against deliberate manipulation.

### Administrator Review

Run the following command from the project directory
to inspect establishments requiring review:

    python -m models.services.user_report_service

The SQLite feedback database is automatically created
at runtime and excluded from the public repository.


## Testing

Run the automated test suite:

    python -m unittest discover -s tests -v

### Test Results

| Test Category | Passed |
|---|---:|
| Original system tests | 28/28 |
| User Report tests | 10/10 |
| Manual frontend checks | 15/15 |
| Total | 53/53 |

All automated tests and manual frontend checks passed.

The tests verify business rules, calculations, filtering,
ranking, API integration, GPS processing, user report
validation and administrator review thresholds.

Manual testing verifies user interactions, navigation,
responsive layouts and frontend functionality.

Successful testing demonstrates software correctness
under the tested conditions, not real-world waiting-time
prediction accuracy.

See test_results.txt and EVALUATION.md for testing evidence,
evaluation results and known limitations.


---

DNTE is an academic prototype, not an official
York University dining service.
