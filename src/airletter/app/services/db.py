from tortoise import Tortoise

from airletter.app.utils.paths import database_path

TORTOISE_ORM = {
    "connections": {
        "default": f"sqlite://{database_path()}",
    },
    "apps": {
        "models": {
            "models": ["airletter.app.models"],
            "default_connection": "default",
        },
    },
    "use_tz": False,
}


async def init() -> None:
    await Tortoise.init(config=TORTOISE_ORM)
    # MVP: auto-create schema. Switch to aerich migrations once models stabilise.
    await Tortoise.generate_schemas(safe=True)


async def close() -> None:
    await Tortoise.close_connections()
