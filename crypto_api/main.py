"""Application routes."""

from lenapi_bootstrap import create_app

# LenAPI discovers this project's settings and namespace before loading models.
app = create_app()


@app.get("/")
def home():
    return {"message": "lenApp is running"}
