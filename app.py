import os
from dotenv import load_dotenv
import requests
from flask import Flask, render_template, request, redirect, url_for, flash
from models import db
from data_manager import DataManager

load_dotenv()

app = Flask(__name__)
app.config["SECRET_KEY"] = os.getenv("SECRET_KEY", "dev-secret-key")

basedir = os.path.abspath(os.path.dirname(__file__))
os.makedirs(os.path.join(basedir, "data"), exist_ok=True)
app.config["SQLALCHEMY_DATABASE_URI"] = f"sqlite:///{os.path.join(basedir, 'data', 'movies.db')}"
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

db.init_app(app)
data_manager = DataManager()

OMDB_API_KEY = os.getenv("OMDB_API_KEY")


def fetch_movie_details_from_omdb(title, year_override=None):
    """Fetch movie metadata from OMDb API by title (and optional year)."""
    if not OMDB_API_KEY:
        raise ValueError("OMDB_API_KEY is not configured in environment variables.")

    params = {"apikey": OMDB_API_KEY, "t": title}
    if year_override:
        params["y"] = str(year_override)

    response = requests.get(
        "https://www.omdbapi.com/",
        params=params,
        timeout=10,
    )
    response.raise_for_status()
    data = response.json()

    if data.get("Response") != "True":
        raise LookupError(data.get("Error", "Movie not found on OMDb."))

    year_raw = str(year_override) if year_override else data.get("Year", "")
    year_digits = "".join(ch for ch in year_raw[:4] if ch.isdigit())
    year_val = int(year_digits) if year_digits else None

    poster_raw = data.get("Poster", "")
    poster_url = poster_raw if poster_raw and poster_raw != "N/A" else None

    director_raw = data.get("Director", "")
    director_val = director_raw if director_raw and director_raw != "N/A" else None

    return {
        "name": data.get("Title", title),
        "director": director_val,
        "year": year_val,
        "poster_url": poster_url,
    }


@app.route("/")
def index():
    users = data_manager.get_users()
    return render_template("index.html", users=users)


@app.route("/users", methods=["POST"])
def create_user():
    name = request.form.get("name", "").strip()
    if not name:
        flash("Please enter a user name.", "error")
        return redirect(url_for("index"))

    try:
        data_manager.create_user(name)
        flash(f"User '{name}' created successfully!", "success")
    except Exception as exc:
        flash(f"Could not create user: {exc}", "error")

    return redirect(url_for("index"))


@app.route("/users/<user_id>/update", methods=["POST"])
def update_user(user_id):
    new_name = request.form.get("new_name", "").strip()
    if not new_name:
        flash("User name cannot be empty.", "error")
        return redirect(url_for("index"))

    try:
        updated = data_manager.update_user(user_id, new_name)
        if updated:
            flash("User name updated successfully!", "success")
        else:
            flash("User not found.", "error")
    except Exception as exc:
        flash(f"Could not update user: {exc}", "error")

    return redirect(url_for("index"))


@app.route("/users/<user_id>/delete", methods=["POST"])
def delete_user(user_id):
    try:
        deleted = data_manager.delete_user(user_id)
        if deleted:
            flash("User deleted successfully.", "success")
        else:
            flash("User not found.", "error")
    except Exception as exc:
        flash(f"Could not delete user: {exc}", "error")

    return redirect(url_for("index"))


@app.route("/users/<user_id>/movies", methods=["GET"])
def get_movies(user_id):
    user = data_manager.get_user(user_id)
    if not user:
        return render_template("404.html"), 404

    movies = data_manager.get_movies(user_id)
    return render_template("movies.html", user=user, movies=movies)


@app.route("/users/<user_id>/movies", methods=["POST"])
def add_movie(user_id):
    user = data_manager.get_user(user_id)
    if not user:
        return render_template("404.html"), 404

    title = request.form.get("title", "").strip()
    year_input = request.form.get("year", "").strip()
    if not title:
        flash("Please enter a movie title.", "error")
        return redirect(url_for("get_movies", user_id=user_id))

    year_override = int(year_input) if year_input.isdigit() else None

    try:
        details = fetch_movie_details_from_omdb(title, year_override=year_override)
        movie = data_manager.add_movie_to_user(
            user_id=user_id,
            name=details["name"],
            director=details["director"],
            year=details["year"],
            poster_url=details["poster_url"],
        )
        flash(f"Added '{movie.name}' to {user.name}'s movies!", "success")
    except (ValueError, LookupError) as err:
        flash(str(err), "error")
    except requests.RequestException:
        flash("Network error while contacting OMDb API. Please try again.", "error")
    except Exception as exc:
        flash(f"Error saving movie: {exc}", "error")

    return redirect(url_for("get_movies", user_id=user_id))


@app.route("/users/<user_id>/movies/<movie_id>/update", methods=["POST"])
def update_movie(user_id, movie_id):
    user = data_manager.get_user(user_id)
    if not user:
        return render_template("404.html"), 404

    new_title = request.form.get("new_title", "").strip()
    if not new_title:
        flash("Movie title cannot be empty.", "error")
        return redirect(url_for("get_movies", user_id=user_id))

    try:
        updated = data_manager.update_movie(movie_id, new_title)
        if updated:
            flash("Movie title updated successfully!", "success")
        else:
            flash("Movie not found.", "error")
    except Exception as exc:
        flash(f"Could not update movie: {exc}", "error")

    return redirect(url_for("get_movies", user_id=user_id))


@app.route("/users/<user_id>/movies/<movie_id>/delete", methods=["POST"])
def delete_movie(user_id, movie_id):
    user = data_manager.get_user(user_id)
    if not user:
        return render_template("404.html"), 404

    try:
        deleted = data_manager.delete_movie(user_id, movie_id)
        if deleted:
            flash("Movie removed from list.", "success")
        else:
            flash("Movie not found.", "error")
    except Exception as exc:
        flash(f"Could not remove movie: {exc}", "error")

    return redirect(url_for("get_movies", user_id=user_id))


@app.errorhandler(404)
def page_not_found(e):
    return render_template("404.html"), 404


if __name__ == "__main__":
    with app.app_context():
        db.create_all()
    app.run(debug=True)