from controllers.report_controller import attach_report_tokens
from flask import Blueprint, jsonify, request, render_template
from datetime import datetime
from zoneinfo import ZoneInfo


class SearchController:

    # Receive the user's location and identify a building
    def nearest_building(self):

        data = request.get_json(silent=True) or {}

        try:

            latitude = float(data["latitude"])
            longitude = float(data["longitude"])
            accuracy = float(data["accuracy"])

        except (KeyError, ValueError, TypeError):

            return jsonify({
                "error": "Invalid location coordinates."
            }), 400

        if not (
            -90 <= latitude <= 90
            and -180 <= longitude <= 180
            and 0 <= accuracy < float("inf")
        ):

            return jsonify({
                "error": "Invalid location coordinates."
            }), 400

        building = self.model.find_nearest_building(
            latitude,
            longitude,
            accuracy
        )

        if building is None:

            return jsonify({
                "error": (
                    "Unable to identify a nearby campus building. "
                    "Please select your location manually."
                )
            }), 422

        return jsonify(building)

    def __init__(self, model):

        self.model = model

        # Group all dining-related routes
        self.blueprint = Blueprint("dining", __name__)

        self.blueprint.add_url_rule(
            "/",
            view_func=self.home
        )

        self.blueprint.add_url_rule(
            "/api/filters",
            view_func=self.get_filters
        )

        self.blueprint.add_url_rule(
            "/api/search",
            view_func=self.search
        )
        self.blueprint.add_url_rule(
            "/api/location",
            view_func=self.nearest_building,
            methods=["POST"]
        )


    # Display the main application View
    def home(self):

        return render_template("index.html")


    # Request available filters from the Model
    def get_filters(self):

        return jsonify(self.model.get_filters())


    # Handle dining search requests
    def search(self):

        building_code = request.args.get("building")
        category = request.args.get("category")
        cuisine = request.args.get("cuisine")
        food_preference = request.args.get("foodPreference")
        dietary_tags = request.args.getlist("dietaryTag")

        requested_time = request.args.get("searchTime")

        sort = request.args.get("sort", "fastest")


        # Validate the starting location
        if not building_code:

            return jsonify({
                "error": "Please select a starting location."
            }), 400

        if not self.model.has_building(building_code):

            return jsonify({
                "error": "Invalid campus building."
            }), 400


        # Validate sorting preference
        if sort not in ["fastest", "closest"]:

            return jsonify({
                "error": "Invalid sorting option."
            }), 400


        # Validate available time budget
        try:

            budget = int(
                request.args.get("budget", "0")
            )

            if not 0 <= budget <= 1440:
                raise ValueError()

        except ValueError:

            return jsonify({
                "error": "Invalid time budget."
            }), 400


        # Determine the departure time
        try:

            if requested_time:

                search_time = datetime.fromisoformat(
                    requested_time
                )

            else:

                search_time = datetime.now(
                    ZoneInfo("America/Toronto")
                ).replace(tzinfo=None)

            if search_time.tzinfo is not None:
                raise ValueError()

        except ValueError:

            return jsonify({
                "error": "Invalid departure date or time."
            }), 400


        # Delegate the search operation to the Model
        results = self.model.compare_dining_options(
            building_code=building_code,
            search_time=search_time,
            category=category,
            cuisine=cuisine,
            dietary_tags=dietary_tags,
            sort=sort,
            budget=budget,
            food_preference=food_preference
        )


        # Return the results to the View
        response = jsonify(attach_report_tokens(results))

        response.headers["Cache-Control"] = "no-store"

        return response
