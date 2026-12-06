
import math
from urllib.parse import urlencode
from datetime import datetime, timedelta

from models.repositories.dining_repository import DiningRepository
from models.services.wait_data_source import ManualObservationSource
from models.services.wait_time_estimator import WaitTimeEstimator
from models.services.tte_calculator import TTECalculator


class DiningSearchModel:

    def __init__(self):

        self.repository = DiningRepository()

        self.wait_estimator = WaitTimeEstimator(
            ManualObservationSource()
        )

        self.tte_calculator = TTECalculator()


    # Calculate straight-line distance between coordinates
    def coordinate_distance(self, lat1, lon1, lat2, lon2):

        radius = 6371000

        lat1, lon1, lat2, lon2 = map(
            math.radians,
            [lat1, lon1, lat2, lon2]
        )

        dlat = lat2 - lat1
        dlon = lon2 - lon1

        a = (
            math.sin(dlat / 2) ** 2
            + math.cos(lat1)
            * math.cos(lat2)
            * math.sin(dlon / 2) ** 2
        )

        a = max(0, min(1, a))

        return radius * 2 * math.asin(math.sqrt(a))


    # Identify the closest supported campus building
    def find_nearest_building(self, latitude, longitude, accuracy):

        if accuracy > 250:
            return None

        buildings = self.repository.buildings.to_dict("records")

        nearest = None
        shortest_distance = float("inf")

        for building in buildings:

            distance = self.coordinate_distance(
                latitude,
                longitude,
                building["latitude"],
                building["longitude"]
            )

            if distance < shortest_distance:

                shortest_distance = distance
                nearest = building

        # Do not select a building if the user is too far away
        if nearest is None or shortest_distance > 350:
            return None

        return {
            "buildingCode": nearest["buildingCode"],
            "buildingName": nearest["buildingName"],
            "distance": round(shortest_distance, 1)
        }


    # Check if a campus building exists
    def has_building(self, building_code):

        return self.repository.get_building(
            building_code
        ) is not None


    # Retrieve available filters for the View
    def get_filters(self):

        restaurants = self.repository.find_matching()
        buildings = self.repository.get_buildings()

        categories = set()
        cuisines = set()
        dietary_tags = set()

        for restaurant in restaurants:

            if restaurant["category"]:
                categories.add(restaurant["category"])

            for cuisine in restaurant["cuisine"].split("|"):

                if cuisine.strip():
                    cuisines.add(cuisine.strip())

            for tag in restaurant["dietaryTags"].split("|"):

                if tag.strip():
                    dietary_tags.add(tag.strip())

        # Count establishments in each building
        for building in buildings:

            building["establishmentCount"] = sum(
                restaurant["buildingOrArea"]
                == building["buildingName"]
                for restaurant in restaurants
            )

        buildings.sort(
            key=lambda building: building["buildingName"]
        )

        # Retrieve all unique food preferences
        food_preferences = set()

        for restaurant in restaurants:

            for preference in restaurant["foodPreferences"].split("|"):

                if preference.strip():
                    food_preferences.add(preference.strip())

        return {
            "buildings": buildings,
            "categories": sorted(categories),
            "cuisines": sorted(cuisines),
            "dietaryTags": sorted(dietary_tags),
            "foodPreferences": sorted(food_preferences)
        }


    # Generate Google Maps walking directions
    def generate_directions(self, location, restaurant):

        params = {
            "api": 1,
            "origin": (
                f"{location['latitude']},"
                f"{location['longitude']}"
            ),
            "destination": (
                f"{restaurant['name']}, "
                f"{restaurant['buildingOrArea']}, "
                "York University, Toronto"
            ),
            "travelmode": "walking"
        }

        return (
            "https://www.google.com/maps/dir/?"
            + urlencode(params)
        )


    # Main dining comparison operation
    def compare_dining_options(
        self,
        building_code,
        search_time,
        category=None,
        cuisine=None,
        dietary_tags=None,
        sort="fastest",
        budget=0,
        food_preference=None
    ):

        location = self.repository.get_building(
            building_code
        )

        if location is None:
            raise ValueError("Invalid campus building")

        restaurants = self.repository.find_matching(
            category=category,
            cuisine=cuisine,
            dietary_tags=dietary_tags,
            food_preference=food_preference
        )

        dining_options = []
        unavailable_options = []

        for restaurant in restaurants:

            # Calculate walking distance
            distance = self.tte_calculator.calculate_distance(
                float(location["latitude"]),
                float(location["longitude"]),
                float(restaurant["latitude"]),
                float(restaurant["longitude"])
            )

            walking_time = (
                self.tte_calculator.calculate_walking_time(
                    distance
                )
            )

            # Estimate arrival time
            arrival_time = search_time + timedelta(
                minutes=walking_time
            )

            # Check operating hours upon arrival
            status = self.repository.get_open_status(
                restaurant,
                arrival_time
            )

            if status not in ["open", "assumed_open"]:

                unavailable_options.append({
                    "name": restaurant["name"],
                    "location": restaurant["buildingOrArea"],
                    "reason": status
                })

                continue

            # Estimate waiting time
            wait_time = self.wait_estimator.estimate_wait(
                restaurant["establishmentID"],
                arrival_time
            )

            if wait_time is None:

                unavailable_options.append({
                    "name": restaurant["name"],
                    "location": restaurant["buildingOrArea"],
                    "reason": "Insufficient historical data"
                })

                continue

            # Retrieve preparation time
            prep_time = self.tte_calculator.get_prep_time(
                restaurant["category"]
            )

            # Calculate total estimated time
            tte = self.tte_calculator.calculate(
                distance,
                wait_time,
                prep_time
            )

            completion_time = search_time + timedelta(
                minutes=tte
            )

            # Check whether food can be ready before closing
            window = None

            for day in [
                arrival_time.date(),
                arrival_time.date() - timedelta(days=1)
            ]:

                candidate = self.repository.get_opening_window(
                    restaurant,
                    day
                )

                if candidate is not None:

                    opening, closing, source = candidate

                    if opening <= arrival_time < closing:

                        window = candidate
                        break

            if window is None or completion_time >= window[1]:

                unavailable_options.append({
                    "name": restaurant["name"],
                    "location": restaurant["buildingOrArea"],
                    "reason": "May close before food is ready"
                })

                continue

            # Construct a dining option
            option = {
                "establishmentID": restaurant["establishmentID"],
                "name": restaurant["name"],
                "location": restaurant["buildingOrArea"],
                "category": restaurant["category"],
                "cuisine": restaurant["cuisine"],
                "dietaryTags": restaurant["dietaryTags"],
                "foodPreferences": restaurant["foodPreferences"],

                "latitude": float(restaurant["latitude"]),
                "longitude": float(restaurant["longitude"]),

                "distance": round(distance, 2),
                "walkingTime": round(walking_time, 2),
                "estimatedWaitTime": wait_time,
                "prepTime": prep_time,
                "estimatedTotalTime": tte,

                "openAtArrival": status,

                "arrivalTime": arrival_time.strftime("%H:%M"),

                "estimatedReadyTime": completion_time.strftime(
                    "%H:%M"
                ),

                "sourceURL": restaurant["sourceURL"],

                "googleMapLink": self.generate_directions(
                    location,
                    restaurant
                )
            }

            dining_options.append(option)

        # Rank establishments based on TTE
        dining_options.sort(
            key=lambda option: option["estimatedTotalTime"]
        )

        fastest_by_building = {}

        for rank, option in enumerate(
            dining_options, start=1
        ):

            option["rank"] = rank

            # Check whether the option fits the time budget
            option["withinBudget"] = (
                budget == 0
                or option["estimatedTotalTime"] <= budget
            )

            # Identify fastest establishment per building
            fastest_by_building.setdefault(
                option["location"],
                option["establishmentID"]
            )

        # Count options within the user's time budget
        budget_fit_count = sum(
            option["withinBudget"]
            for option in dining_options
        )

        # Generate comparison information
        insight = self.generate_insight(
            dining_options,
            budget,
            budget_fit_count
        )

        # Alternative sorting without changing TTE rankings
        if sort == "closest":

            dining_options.sort(
                key=lambda option: (
                    option["walkingTime"],
                    option["rank"]
                )
            )

        return {
            "startingLocation": location["buildingName"],

            "searchTime": search_time.strftime(
                "%Y-%m-%d %H:%M"
            ),

            "matchedCount": len(restaurants),
            "availableCount": len(dining_options),

            "diningOptions": dining_options,
            "unavailableOptions": unavailable_options,

            "fastestByBuilding": fastest_by_building,
            "budgetFitCount": budget_fit_count,

            "insight": insight
        }


    # Compare the fastest option with the closest option
    def generate_insight(
        self,
        dining_options,
        budget,
        budget_fit_count
    ):

        if not dining_options:

            return (
                "No available dining options. "
                "Try changing your preferences or departure time."
            )

        fastest = dining_options[0]

        closest = min(
            dining_options,
            key=lambda option: (
                option["walkingTime"],
                option["rank"]
            )
        )

        difference = (
            closest["estimatedTotalTime"]
            - fastest["estimatedTotalTime"]
        )

        if difference > 0.05:

            message = (
                f"{fastest['name']} ({fastest['location']}) "
                f"is estimated {difference:.1f} minutes faster "
                f"than the closest matching option, "
                f"{closest['name']} ({closest['location']})."
            )

        else:

            message = (
                f"{fastest['name']} ({fastest['location']}) "
                "is a fastest matching option."
            )

        if budget:

            message += (
                f" {budget_fit_count} options fit "
                f"your {budget}-minute time budget."
            )

        return message


# Test the Model independently
if __name__ == "__main__":

    model = DiningSearchModel()

    results = model.compare_dining_options(
        building_code="DB",
        search_time=datetime(2026, 12, 7, 12, 30),
        category="Coffee shop",
        sort="fastest",
        budget=15
    )

    print("\nDNTE - Model Test")

    print("Starting location:", results["startingLocation"])
    print("Matching establishments:", results["matchedCount"])
    print("Available establishments:", results["availableCount"])
    print("Within time budget:", results["budgetFitCount"])

    print("\nComparison insight:")
    print(results["insight"])

    print("\nRanked dining options:")

    for option in results["diningOptions"]:

        print(
            f"\n#{option['rank']} "
            f"{option['name']} - {option['location']}"
        )

        print(f"  Walking: {option['walkingTime']} min")
        print(f"  Waiting: {option['estimatedWaitTime']} min")
        print(f"  Preparation: {option['prepTime']} min")
        print(f"  TTE: {option['estimatedTotalTime']} min")
        print(f"  Within budget: {option['withinBudget']}")
        print(f"  Directions: {option['googleMapLink']}")

    print("\nUnavailable options:")

    for option in results["unavailableOptions"]:

        print(
            option["name"],
            "|",
            option["location"],
            "|",
            option["reason"]
        )
