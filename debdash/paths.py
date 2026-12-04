import os

APP_ID = "com.github.MrWazaby.debdash"


def data_dir() -> str:
    """Locate the data directory (themes, schemas, icons).

    Resolution order: $DEBDASH_DATA_DIR, installed /usr/share/debdash,
    then the source tree's data/ directory next to this package.
    """
    env = os.environ.get("DEBDASH_DATA_DIR")
    if env:
        return env
    installed = "/usr/share/debdash"
    if os.path.isdir(installed):
        return installed
    here = os.path.dirname(os.path.abspath(__file__))
    source = os.path.normpath(os.path.join(here, "..", "data"))
    if os.path.isdir(source):
        return source
    return installed


def theme_path(name: str) -> str:
    return os.path.join(data_dir(), "themes", f"{name}.css")
