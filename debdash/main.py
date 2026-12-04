import sys

from .app import DebDashApp


def main() -> int:
    app = DebDashApp()
    return app.run(sys.argv)


if __name__ == "__main__":
    sys.exit(main())
