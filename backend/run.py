"""
NOVA AI 2.0
File: backend/run.py

Application entry point.
"""

from backend.app import app
from backend.config import FLASK_HOST, FLASK_PORT, DEBUG, logger


def main():
    logger.info("=" * 50)
    logger.info("Starting NOVA AI 2.0")
    logger.info("Host: %s", FLASK_HOST)
    logger.info("Port: %s", FLASK_PORT)
    logger.info("=" * 50)

    try:
        app.run(
            host=FLASK_HOST,
            port=FLASK_PORT,
            debug=DEBUG,
            threaded=True,
            use_reloader=False,
        )
    except KeyboardInterrupt:
        logger.info("NOVA AI stopped.")
    except OSError:
        logger.exception("Could not start NOVA AI. Check whether port %s is in use.", FLASK_PORT)
    except Exception:
        logger.exception("Unexpected error while starting NOVA AI.")


if __name__ == "__main__":
    main()
