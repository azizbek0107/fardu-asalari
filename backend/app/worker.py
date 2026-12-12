"""Background worker: `python -m app.worker`."""

import logging
import signal
import threading

from app.core.config import get_settings
from app.core.logging import configure_logging
from app.jobs import run_all

INTERVAL_SECONDS = 300
logger = logging.getLogger(__name__)


def main() -> None:
    settings = get_settings()
    configure_logging(settings.log_level, as_json=settings.log_json)
    stop = threading.Event()
    for sig in (signal.SIGTERM, signal.SIGINT):
        signal.signal(sig, lambda *_: stop.set())
    logger.info("worker started")
    while not stop.is_set():
        run_all()
        stop.wait(INTERVAL_SECONDS)
    logger.info("worker stopped")


def start_background() -> None:
    """Run the jobs on a daemon thread inside the API process (hosts without a separate worker)."""

    def loop() -> None:
        stop = threading.Event()
        while True:
            try:
                run_all()
            except Exception:
                logger.exception("background jobs failed")
            stop.wait(INTERVAL_SECONDS)

    threading.Thread(target=loop, name="jobs", daemon=True).start()
    logger.info("in-process jobs started")


if __name__ == "__main__":
    main()
