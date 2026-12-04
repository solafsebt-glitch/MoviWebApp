import uuid
from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()

# جدول وسيط يربط المستخدمين بأفلامهم المفضلة (Many-to-Many)
user_favorites = db.Table(
    "user_favorites",
    db.Column("user_id", db.String(36), db.ForeignKey("users.id", ondelete="CASCADE"), primary_key=True),
    db.Column("movie_id", db.String(36), db.ForeignKey("movies.id", ondelete="CASCADE"), primary_key=True),
)


class User(db.Model):
    __tablename__ = "users"

    id = db.Column(db.String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    name = db.Column(db.String(100), nullable=False)

    favorite_movies = db.relationship(
        "Movie",
        secondary=user_favorites,
        back_populates="favorited_by",
        lazy="selectin",
    )

    def __repr__(self):
        return f"<User id={self.id} name={self.name!r}>"


class Movie(db.Model):
    __tablename__ = "movies"

    id = db.Column(db.String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    name = db.Column(db.String(200), nullable=False)
    director = db.Column(db.String(150), nullable=True)
    year = db.Column(db.Integer, nullable=True)
    poster_url = db.Column(db.String(500), nullable=True)

    favorited_by = db.relationship(
        "User",
        secondary=user_favorites,
        back_populates="favorite_movies",
        lazy="selectin",
    )

    def __repr__(self):
        return f"<Movie id={self.id} name={self.name!r}>"