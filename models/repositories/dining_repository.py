
import pandas as pd
from pathlib import Path
from datetime import datetime, timedelta


class DiningRepository:

    def __init__(self):

        root = Path(__file__).resolve().parents[2]
        data = root / "data"

        self.establishments = pd.read_csv(
            data / "dining_establishments.csv"
        ).fillna("")

                # Load user-facing food classifications
        self.food_preferences = pd.read_csv(
            data / "food_preferences.csv"
        )

        # Join food preferences with establishment records
        self.establishments = self.establishments.merge(
            self.food_preferences,
            on="establishmentID",
            how="left",
            validate="one_to_one"
        )

        # Ensure every establishment has a food classification
        if self.establishments["foodPreferences"].isna().any():
            raise ValueError("Missing food preference classifications")

        self.buildings = pd.read_csv(
            data / "buildings.csv"
        ).fillna("")

        self.schedules = pd.read_csv(
            data / "operating_schedules.csv"
        ).fillna("")

    # Retrieve all campus buildings
    def get_buildings(self):

        return self.buildings.to_dict("records")

    # Retrieve a specific building
    def get_building(self, building_code):

        result = self.buildings[
            self.buildings["buildingCode"] == building_code
        ]

        if result.empty:
            return None

        return result.iloc[0].to_dict()

    # Retrieve matching dining establishments
        
    # Retrieve matching dining establishments
    def find_matching(
        self,
        category=None,
        cuisine=None,
        dietary_tags=None,
        food_preference=None
    ):

        results = self.establishments.copy()

        # Filter by food preference
        if food_preference:

            results = results[
                results["foodPreferences"].apply(
                    lambda value:
                        food_preference in value.split("|")
                )
            ]

        # Filter by establishment category
        if category:

            results = results[
                results["category"] == category
            ]

        # Filter by cuisine
        if cuisine:

            results = results[
                results["cuisine"].apply(
                    lambda value: cuisine in value.split("|")
                )
            ]

        # All selected dietary tags must be satisfied
        if dietary_tags:

            results = results[
                results["dietaryTags"].apply(
                    lambda value: all(
                        tag in value.split("|")
                        for tag in dietary_tags
                    )
                )
            ]

        # Attach building coordinates
        results = results.merge(
            self.buildings[
                ["buildingName", "buildingCode",
                 "latitude", "longitude"]
            ],
            left_on="buildingOrArea",
            right_on="buildingName",
            how="left"
        )

        return results.to_dict("records")


    # Retrieve the schedule for a specific day
    def get_schedule(self, establishment_id, date):

        results = self.schedules[
            (self.schedules["establishmentID"]
             == establishment_id)
            & (self.schedules["dayOfWeek"]
               == date.strftime("%A"))
        ]

        if results.empty:
            return None

        return results.iloc[0].to_dict()

    # Determine opening and closing timestamps
    def get_opening_window(self, restaurant, date):

        schedule = self.get_schedule(
            restaurant["establishmentID"], date
        )

        if schedule is None:
            return None

        if schedule["status"] == "closed":
            return None

        if schedule["status"] == "unknown":

            # Same assumptions as our historical simulation
            if restaurant["category"] in ["Coffee shop", "Cafe"]:
                open_time = "08:00"
                close_time = "19:00"
            else:
                open_time = "11:00"
                close_time = "21:00"

            source = "simulated"

        else:
            open_time = schedule["openTime"]
            close_time = schedule["closeTime"]
            source = "published"

        opening = datetime.combine(
            date,
            datetime.strptime(open_time, "%H:%M").time()
        )

        closing = datetime.combine(
            date,
            datetime.strptime(close_time, "%H:%M").time()
        )

        # Establishments that close after midnight
        if closing < opening:
            closing += timedelta(days=1)

        return opening, closing, source

    # Check whether a restaurant is open at a given time
    def get_open_status(self, restaurant, target_time):

        today = target_time.date()
        yesterday = today - timedelta(days=1)

        # Check yesterday as well for overnight hours
        windows = [
            self.get_opening_window(restaurant, today),
            self.get_opening_window(restaurant, yesterday)
        ]

        for window in windows:

            if window is None:
                continue

            opening, closing, source = window

            if opening <= target_time < closing:

                if source == "simulated":
                    return "assumed_open"

                return "open"

        schedule = self.get_schedule(
            restaurant["establishmentID"], today
        )

        if schedule is None:
            return "unknown"

        if schedule["status"] == "unknown":
            return "assumed_closed"

        return "closed"


# Test the repository independently
if __name__ == "__main__":

    repository = DiningRepository()

    print("Total establishments:",
          len(repository.find_matching()))

    print("Total buildings:",
          len(repository.get_buildings()))

    coffee_shops = repository.find_matching(
        category="Coffee shop"
    )

    test_time = datetime(2026, 12, 7, 12, 30)

    print("\nCoffee shops:")

    for restaurant in coffee_shops:

        status = repository.get_open_status(
            restaurant, test_time
        )

        print(
            restaurant["name"],
            "|",
            restaurant["buildingOrArea"],
            "|",
            status
        )

    halal_options = repository.find_matching(
        dietary_tags=["Halal"]
    )

    print("\nHalal options:", len(halal_options))
