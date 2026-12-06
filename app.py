
from flask import Flask

from models.dining_search_model import DiningSearchModel
from controllers.search_controller import SearchController


app = Flask(__name__)


# Create the Model
model = DiningSearchModel()


# Create the Controller and provide the Model
controller = SearchController(model)


# Register the Controller's routes
app.register_blueprint(controller.blueprint)


# Start the application
if __name__ == "__main__":

    app.run(
        host="127.0.0.1",
        port=5000,
        debug=True
    )
