from app.core.config import api_settings
from app.factory import create_app

app = create_app(api_settings())
