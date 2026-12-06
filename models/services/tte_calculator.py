
import math


# Simulated preparation times in minutes
PREP_TIMES = {
    "Coffee shop": 2,
    "Cafe": 3,
    "Quick service": 5,
    "Restaurant": 12,
    "Dining hall station": 2,
    "Dessert": 3,
    "Smoothies": 4,
    "Bubble tea": 4
}


class TTECalculator:

    def __init__(self):

        self.walking_speed = 80
        self.distance_factor = 1.2

    # Calculate distance between two GPS coordinates
    def calculate_distance(self, lat1, lon1, lat2, lon2):

        earth_radius = 6371000

        lat1 = math.radians(lat1)
        lat2 = math.radians(lat2)

        delta_lat = lat2 - lat1
        delta_lon = math.radians(lon2 - lon1)

        a = (
            math.sin(delta_lat / 2) ** 2
            + math.cos(lat1)
            * math.cos(lat2)
            * math.sin(delta_lon / 2) ** 2
        )

        a = max(0, min(1, a))

        c = 2 * math.atan2(
            math.sqrt(a),
            math.sqrt(1 - a)
        )

        return earth_radius * c

    # Estimate walking time from straight-line distance
    def calculate_walking_time(self, distance):

        walking_distance = distance * self.distance_factor

        return walking_distance / self.walking_speed

    # Retrieve preparation time by category
    def get_prep_time(self, category):

        return PREP_TIMES[category]

    # Calculate total estimated time to obtain food
    def calculate(self, distance, wait_time, prep_time):

        if wait_time is None:
            return None

        walking_time = self.calculate_walking_time(distance)

        total_time = walking_time + wait_time + prep_time

        return round(total_time, 2)


# Test the calculator independently
if __name__ == "__main__":

    calculator = TTECalculator()

    # Dahdaleh Building to Central Square
    distance = calculator.calculate_distance(
        43.77127,
        -79.50061,
        43.77277,
        -79.50485
    )

    walking_time = calculator.calculate_walking_time(
        distance
    )

    wait_time = 10.66

    prep_time = calculator.get_prep_time("Coffee shop")

    tte = calculator.calculate(
        distance,
        wait_time,
        prep_time
    )

    print(f"Straight-line distance: {distance:.2f} metres")
    print(f"Walking time: {walking_time:.2f} minutes")
    print(f"Queue waiting time: {wait_time:.2f} minutes")
    print(f"Preparation time: {prep_time:.2f} minutes")
    print(f"Total Time to Eat: {tte:.2f} minutes")
