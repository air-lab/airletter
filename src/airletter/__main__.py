import sys

from airletter.app.core.application import AirletterApplication


def main() -> int:
    app = AirletterApplication()
    return app.run(sys.argv)


if __name__ == "__main__":
    raise SystemExit(main())
