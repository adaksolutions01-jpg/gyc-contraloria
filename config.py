import os

class Config:
    SECRET_KEY = os.environ.get("SECRET_KEY", "gyc-contraloria-demo-2024")
    JSON_SORT_KEYS = False

class DevelopmentConfig(Config):
    DEBUG = True

class ProductionConfig(Config):
    DEBUG = False

config = {
    "development": DevelopmentConfig,
    "production": ProductionConfig,
    "default": DevelopmentConfig,
}
