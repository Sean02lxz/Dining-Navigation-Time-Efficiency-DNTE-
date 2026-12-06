
import unittest

from datetime import datetime, timedelta
from unittest.mock import patch

from models.dining_search_model import DiningSearchModel
from app import app


# ==========================================
# Model Tests
# ==========================================

class TestDiningSearchModel(unittest.TestCase):

    @classmethod
    def setUpClass(cls):

        cls.model = DiningSearchModel()
        cls.departure = datetime(2026, 12, 7, 12, 30)

    # Reusable search method
    def search(self, **kwargs):

        return self.model.compare_dining_options(
            building_code="DB",
            search_time=self.departure,
            **kwargs
        )

    # TC-01: Campus building validation
    def test_valid_building(self):

        self.assertTrue(self.model.has_building("DB"))

        self.assertFalse(
            self.model.has_building("INVALID")
        )

    # TC-02: Retrieve available filters
    def test_available_filters(self):

        filters = self.model.get_filters()

        self.assertGreater(len(filters["buildings"]), 0)

        self.assertIn(
            "Coffee & Tea",
            filters["foodPreferences"]
        )

        self.assertGreater(
            len(filters["dietaryTags"]), 0
        )

    # TC-03: Retrieve all establishments
    def test_all_establishments(self):

        results = self.search()

        self.assertEqual(results["matchedCount"], 76)

        self.assertGreater(
            results["availableCount"], 0
        )

        self.assertEqual(
            results["availableCount"]
            + len(results["unavailableOptions"]),
            results["matchedCount"]
        )

    # TC-04: Food preference filtering
    def test_food_preference(self):

        results = self.search(
            food_preference="Coffee & Tea"
        )

        self.assertGreater(
            results["availableCount"], 0
        )

        for option in results["diningOptions"]:

            self.assertIn(
                "Coffee & Tea",
                option["foodPreferences"].split("|")
            )

    # TC-05: Dietary filtering
    def test_dietary_filter(self):

        filters = self.model.get_filters()
        tag = filters["dietaryTags"][0]

        results = self.search(
            dietary_tags=[tag]
        )

        restaurants = self.model.repository.find_matching()

        expected_count = sum(
            tag in restaurant["dietaryTags"].split("|")
            for restaurant in restaurants
        )

        self.assertEqual(
            results["matchedCount"],
            expected_count
        )

        for option in results["diningOptions"]:

            self.assertIn(
                tag,
                option["dietaryTags"].split("|")
            )

    # TC-06: No matching food preference
    def test_no_matching_results(self):

        results = self.search(
            food_preference="INVALID_FOOD"
        )

        self.assertEqual(results["matchedCount"], 0)
        self.assertEqual(results["availableCount"], 0)

        self.assertEqual(
            results["diningOptions"], []
        )

    # TC-07: Total Time Estimation
    def test_tte_calculation(self):

        results = self.search()

        self.assertGreater(
            results["availableCount"], 0
        )

        for option in results["diningOptions"]:

            expected = (
                option["walkingTime"]
                + option["estimatedWaitTime"]
                + option["prepTime"]
            )

            self.assertAlmostEqual(
                option["estimatedTotalTime"],
                expected,
                delta=0.05
            )

    # TC-08: Time estimates cannot be negative
    def test_non_negative_times(self):

        results = self.search()

        for option in results["diningOptions"]:

            self.assertGreaterEqual(
                option["walkingTime"], 0
            )

            self.assertGreaterEqual(
                option["estimatedWaitTime"], 0
            )

            self.assertGreaterEqual(
                option["prepTime"], 0
            )

            self.assertGreaterEqual(
                option["estimatedTotalTime"], 0
            )

    # TC-09: Sort by fastest
    def test_fastest_sorting(self):

        results = self.search(sort="fastest")

        times = [
            option["estimatedTotalTime"]
            for option in results["diningOptions"]
        ]

        self.assertGreater(len(times), 0)
        self.assertEqual(times, sorted(times))

    # TC-10: Sort by closest
    def test_closest_sorting(self):

        results = self.search(sort="closest")

        times = [
            option["walkingTime"]
            for option in results["diningOptions"]
        ]

        self.assertGreater(len(times), 0)
        self.assertEqual(times, sorted(times))

    # TC-11: Ranking consistency
    def test_ranking(self):

        results = self.search(sort="fastest")

        for rank, option in enumerate(
            results["diningOptions"], start=1
        ):

            self.assertEqual(option["rank"], rank)

        closest_results = self.search(sort="closest")

        original_ranks = {
            option["establishmentID"]: option["rank"]
            for option in results["diningOptions"]
        }

        closest_ranks = {
            option["establishmentID"]: option["rank"]
            for option in closest_results["diningOptions"]
        }

        self.assertEqual(
            original_ranks, closest_ranks
        )

    # TC-12: Time budget
    def test_time_budget(self):

        budget = 10

        results = self.search(budget=budget)

        expected_count = 0

        for option in results["diningOptions"]:

            expected = (
                option["estimatedTotalTime"] <= budget
            )

            self.assertEqual(
                option["withinBudget"], expected
            )

            if expected:
                expected_count += 1

        self.assertEqual(
            results["budgetFitCount"],
            expected_count
        )

    # TC-13: No time budget restriction
    def test_unlimited_budget(self):

        results = self.search(budget=0)

        for option in results["diningOptions"]:

            self.assertTrue(option["withinBudget"])

        self.assertEqual(
            results["budgetFitCount"],
            results["availableCount"]
        )

    # TC-14: Closed establishments
    def test_closed_establishments(self):

        # Simulate all establishments being closed
        with patch.object(
            self.model.repository,
            "get_open_status",
            return_value="closed"
        ):

            results = self.search()

        self.assertGreater(
            results["matchedCount"], 0
        )

        self.assertEqual(
            results["availableCount"], 0
        )

        self.assertEqual(
            len(results["unavailableOptions"]),
            results["matchedCount"]
        )

    # TC-15: Closing before food is ready
    def test_closing_before_completion(self):

        location = self.model.repository.get_building("DB")

        restaurants = self.model.repository.find_matching()

        restaurant = next(
            r for r in restaurants
            if r["buildingOrArea"] == location["buildingName"]
        )

        opening = self.departure - timedelta(hours=1)
        closing = self.departure + timedelta(minutes=1)

        # Simulate a restaurant closing in one minute
        with patch.object(
            self.model.repository,
            "find_matching",
            return_value=[restaurant]
        ), patch.object(
            self.model.repository,
            "get_open_status",
            return_value="open"
        ), patch.object(
            self.model.repository,
            "get_opening_window",
            return_value=(opening, closing, "published")
        ), patch.object(
            self.model.wait_estimator,
            "estimate_wait",
            return_value=5
        ):

            results = self.search()

        self.assertEqual(results["availableCount"], 0)

        self.assertEqual(
            results["unavailableOptions"][0]["reason"],
            "May close before food is ready"
        )

    # TC-16: Fastest option per building
    def test_fastest_by_building(self):

        results = self.search()

        options = results["diningOptions"]

        for location, establishment_id in (
            results["fastestByBuilding"].items()
        ):

            building_options = [
                option for option in options
                if option["location"] == location
            ]

            fastest = min(
                building_options,
                key=lambda option:
                    option["estimatedTotalTime"]
            )

            self.assertEqual(
                establishment_id,
                fastest["establishmentID"]
            )

    # TC-17: GPS location matching
    def test_gps_location(self):

        building = self.model.repository.get_building("DB")

        result = self.model.find_nearest_building(
            float(building["latitude"]),
            float(building["longitude"]),
            10
        )

        self.assertIsNotNone(result)

        self.assertAlmostEqual(
            result["distance"], 0,
            delta=0.1
        )

        self.assertTrue(
            self.model.has_building(
                result["buildingCode"]
            )
        )

    # TC-18: GPS outside campus
    def test_off_campus_location(self):

        result = self.model.find_nearest_building(
            0, 0, 10
        )

        self.assertIsNone(result)

    # TC-19: Unreliable GPS accuracy
    def test_low_accuracy_location(self):

        building = self.model.repository.get_building("DB")

        result = self.model.find_nearest_building(
            float(building["latitude"]),
            float(building["longitude"]),
            500
        )

        self.assertIsNone(result)

    # TC-20: Google Maps directions
    def test_google_maps_directions(self):

        results = self.search()

        self.assertGreater(
            results["availableCount"], 0
        )

        for option in results["diningOptions"]:

            link = option["googleMapLink"]

            self.assertTrue(
                link.startswith(
                    "https://www.google.com/maps/dir/"
                )
            )

            self.assertIn(
                "travelmode=walking", link
            )


# ==========================================
# Controller and API Integration Tests
# ==========================================

class TestSearchController(unittest.TestCase):

    @classmethod
    def setUpClass(cls):

        app.config["TESTING"] = True
        cls.client = app.test_client()

    # TC-21: Website loads
    def test_homepage(self):

        response = self.client.get("/")

        self.assertEqual(
            response.status_code, 200
        )

    # TC-22: Filters API
    def test_filters_api(self):

        response = self.client.get("/api/filters")

        self.assertEqual(
            response.status_code, 200
        )

        data = response.get_json()

        self.assertIn("buildings", data)
        self.assertIn("foodPreferences", data)
        self.assertIn("dietaryTags", data)

    # TC-23: Search API
    def test_search_api(self):

        response = self.client.get(
            "/api/search",
            query_string={
                "building": "DB",
                "searchTime": "2026-12-07T12:30",
                "foodPreference": "Coffee & Tea",
                "sort": "fastest",
                "budget": 15
            }
        )

        self.assertEqual(
            response.status_code, 200
        )

        data = response.get_json()

        self.assertIn("diningOptions", data)
        self.assertIn("availableCount", data)
        self.assertIn("budgetFitCount", data)
        self.assertIn("insight", data)

        self.assertGreater(
            data["availableCount"], 0
        )

        for option in data["diningOptions"]:

            self.assertIn(
                "Coffee & Tea",
                option["foodPreferences"].split("|")
            )

            self.assertEqual(
                option["withinBudget"],
                option["estimatedTotalTime"] <= 15
            )

    # TC-24: Invalid starting location
    def test_invalid_building_api(self):

        response = self.client.get(
            "/api/search",
            query_string={
                "building": "INVALID"
            }
        )

        self.assertEqual(
            response.status_code, 400
        )

    # TC-25: Invalid time budget
    def test_invalid_budget_api(self):

        response = self.client.get(
            "/api/search",
            query_string={
                "building": "DB",
                "budget": -10
            }
        )

        self.assertEqual(
            response.status_code, 400
        )

    # TC-26: Valid GPS request
    def test_gps_api(self):

        response = self.client.get("/api/filters")

        buildings = response.get_json()["buildings"]

        building = next(
            b for b in buildings
            if b["buildingCode"] == "DB"
        )

        response = self.client.post(
            "/api/location",
            json={
                "latitude": building["latitude"],
                "longitude": building["longitude"],
                "accuracy": 10
            }
        )

        self.assertEqual(
            response.status_code, 200
        )

        data = response.get_json()

        self.assertIn("buildingCode", data)
        self.assertIn("buildingName", data)
        self.assertIn("distance", data)

    # TC-27: Invalid GPS coordinates
    def test_invalid_gps_api(self):

        response = self.client.post(
            "/api/location",
            json={
                "latitude": 999,
                "longitude": 999,
                "accuracy": 10
            }
        )

        self.assertEqual(
            response.status_code, 400
        )

    # TC-28: GPS outside campus
    def test_off_campus_api(self):

        response = self.client.post(
            "/api/location",
            json={
                "latitude": 0,
                "longitude": 0,
                "accuracy": 10
            }
        )

        self.assertEqual(
            response.status_code, 422
        )


if __name__ == "__main__":

    unittest.main(verbosity=2)
