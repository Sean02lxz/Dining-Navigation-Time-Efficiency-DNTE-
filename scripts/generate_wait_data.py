
import pandas as pd
import numpy as np
from pathlib import Path
from datetime import datetime, timedelta

# File locations
ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"

# Reproducible random results
rng = np.random.default_rng(42)

# Load existing data
establishments = pd.read_csv(DATA / "dining_establishments.csv")
schedules = pd.read_csv(DATA / "operating_schedules.csv")

# Simulation settings
START_DATE = datetime(2026, 10, 5)
NUMBER_OF_DAYS = 56
INTERVAL = 30

# Baseline queue time by establishment category
BASE_WAIT = {
    "Coffee shop": 4,
    "Cafe": 3,
    "Quick service": 4,
    "Restaurant": 5,
    "Dining hall station": 4,
    "Dessert": 2,
    "Smoothies": 2,
    "Bubble tea": 3
}

# Peak hours for different types of establishments
PEAK_HOURS = {
    "Coffee shop": [(9, 2.5), (12, 1.5)],
    "Cafe": [(9, 2), (12, 1.5)],
    "Quick service": [(12.5, 3), (18, 1.5)],
    "Restaurant": [(12.5, 2), (18, 2)],
    "Dining hall station": [(12.5, 3), (18, 2)],
    "Dessert": [(15, 2)],
    "Smoothies": [(12, 1.5), (15, 1.5)],
    "Bubble tea": [(15, 2), (18, 1.5)]
}


# Traffic gradually increases and decreases around peak hours
def traffic_multiplier(category, hour):
    multiplier = 1.0

    for peak_hour, strength in PEAK_HOURS[category]:
        multiplier += strength * np.exp(
            -0.5 * ((hour - peak_hour) / 1.25) ** 2
        )

    return multiplier


# Generate a simulated queue waiting time
def simulate_wait(category, hour, weekday, popularity):

    base = BASE_WAIT[category]
    traffic = traffic_multiplier(category, hour)

    # Less campus traffic on weekends
    day_factor = 0.55 if weekday >= 5 else 1.0

    mean_wait = base * traffic * day_factor * popularity

    # Sometimes there is no queue at all
    if rng.random() < 0.4 / traffic:
        return 0.0

    # Gamma distribution
    shape = 3
    scale = mean_wait / shape

    wait = rng.gamma(shape, scale)

    return round(wait, 2)


# Store generated observations
observations = []
observation_id = 1

for _, restaurant in establishments.iterrows():

    establishment_id = restaurant["establishmentID"]
    category = restaurant["category"]

    # Each location has a different level of popularity
    popularity = rng.uniform(0.6, 1.4)

    restaurant_schedules = schedules[
        schedules["establishmentID"] == establishment_id
    ]

    for day in range(NUMBER_OF_DAYS):

        date = START_DATE + timedelta(days=day)
        day_name = date.strftime("%A")

        schedule = restaurant_schedules[
            restaurant_schedules["dayOfWeek"] == day_name
        ]

        if schedule.empty:
            continue

        schedule = schedule.iloc[0]

        # Do not generate observations on closed days
        if schedule["status"] == "closed":
            continue

        # Explicitly simulate missing operating hours
        if schedule["status"] == "unknown":

            if category in ["Coffee shop", "Cafe"]:
                open_time = "08:00"
                close_time = "19:00"
            else:
                open_time = "11:00"
                close_time = "21:00"

            schedule_source = "simulated"

        else:
            open_time = schedule["openTime"]
            close_time = schedule["closeTime"]
            schedule_source = "published_weekly_schedule"

        current_time = datetime.combine(
            date.date(),
            datetime.strptime(open_time, "%H:%M").time()
        )

        closing_time = datetime.combine(
            date.date(),
            datetime.strptime(close_time, "%H:%M").time()
        )

        # Handle restaurants that close after midnight
        if closing_time < current_time:
            closing_time += timedelta(days=1)

        while current_time < closing_time:

            hour = current_time.hour + current_time.minute / 60

            wait = simulate_wait(
                category,
                hour,
                current_time.weekday(),
                popularity
            )

            observations.append({
                "observationID": f"O{observation_id:06d}",
                "establishmentID": establishment_id,
                "observedAt": current_time.strftime("%Y-%m-%d %H:%M:%S"),
                "rawWaitTime": wait,
                "dataSource": "synthetic",
                "scheduleSource": schedule_source
            })

            observation_id += 1
            current_time += timedelta(minutes=INTERVAL)


# Export historical observations
df = pd.DataFrame(observations)

output = DATA / "manual_wait_observations.csv"
df.to_csv(output, index=False)

print("Historical wait-time simulation completed!")
print(f"Total observations: {len(df):,}")
print(f"Establishments covered: {df['establishmentID'].nunique()}")
print(f"Average waiting time: {df['rawWaitTime'].mean():.2f} minutes")
print(f"Output: {output}")

print("\nDataset preview:")
print(df.head(10))
