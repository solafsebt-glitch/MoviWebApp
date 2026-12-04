from sqlalchemy.exc import SQLAlchemyError
from models import db, User, Movie


class DataManager:
    """Handles CRUD operations for Users, Catalog Movies, and User Favorites."""

    def create_user(self, name):
        try:
            new_user = User(name=name)
            db.session.add(new_user)
            db.session.commit()
            return new_user
        except SQLAlchemyError as e:
            db.session.rollback()
            raise e

    def get_users(self):
        return User.query.order_by(User.name.asc()).all()

    def get_user(self, user_id):
        return db.session.get(User, user_id)

    def update_user(self, user_id, new_name):
        try:
            user = db.session.get(User, user_id)
            if not user:
                return None
            user.name = new_name
            db.session.commit()
            return user
        except SQLAlchemyError as e:
            db.session.rollback()
            raise e

    def delete_user(self, user_id):
        try:
            user = db.session.get(User, user_id)
            if not user:
                return False
            user.favorite_movies.clear()
            db.session.delete(user)
            db.session.commit()
            return True
        except SQLAlchemyError as e:
            db.session.rollback()
            raise e

    def get_movies(self, user_id):
        user = db.session.get(User, user_id)
        if not user:
            return []
        return user.favorite_movies

    def add_movie_to_user(self, user_id, name, director=None, year=None, poster_url=None):
        try:
            user = db.session.get(User, user_id)
            if not user:
                return None

            existing_movie = Movie.query.filter(Movie.name.ilike(name)).first()
            if existing_movie:
                movie = existing_movie
                if director and not movie.director:
                    movie.director = director
                if year and not movie.year:
                    movie.year = year
                if poster_url and not movie.poster_url:
                    movie.poster_url = poster_url
            else:
                movie = Movie(
                    name=name,
                    director=director,
                    year=year,
                    poster_url=poster_url,
                )
                db.session.add(movie)

            if movie not in user.favorite_movies:
                user.favorite_movies.append(movie)

            db.session.commit()
            return movie
        except SQLAlchemyError as e:
            db.session.rollback()
            raise e

    def update_movie(self, movie_id, new_title):
        try:
            movie = db.session.get(Movie, movie_id)
            if not movie:
                return None
            movie.name = new_title
            db.session.commit()
            return movie
        except SQLAlchemyError as e:
            db.session.rollback()
            raise e

    def delete_movie(self, user_id, movie_id):
        try:
            user = db.session.get(User, user_id)
            movie = db.session.get(Movie, movie_id)
            if not user or not movie:
                return False
            if movie in user.favorite_movies:
                user.favorite_movies.remove(movie)
                db.session.commit()
            return True
        except SQLAlchemyError as e:
            db.session.rollback()
            raise e