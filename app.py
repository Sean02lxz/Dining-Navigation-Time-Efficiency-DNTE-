import os
import secrets

from controllers.report_controller import report_bp
from flask import Flask

from models.dining_search_model import DiningSearchModel
from controllers.search_controller import SearchController


app = Flask(__name__)

app.secret_key = (
    app.secret_key
    or os.environ.get("DNTE_SECRET_KEY")
    or secrets.token_hex(32)
)

# Create the Model
model = DiningSearchModel()


# Create the Controller and provide the Model
controller = SearchController(model)


# Register the Controller's routes
app.register_blueprint(controller.blueprint)

app.register_blueprint(report_bp)

# Start the application
if __name__ == "__main__":

    app.run(
        host="127.0.0.1",
        port=5000,
        debug=True
    )
