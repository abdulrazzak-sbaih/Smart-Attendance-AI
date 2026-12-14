from logging.handlers import RotatingFileHandler

from app.core.logger import configure_logging


def test_logger_rotates_and_does_not_duplicate_handlers(tmp_path):
    logger = configure_logging(tmp_path)
    logger = configure_logging(tmp_path)
    try:
        assert len(logger.handlers) == 1
        handler = logger.handlers[0]
        assert isinstance(handler, RotatingFileHandler)
        assert handler.backupCount == 3
        handler.maxBytes = 80
        for index in range(10):
            logger.info("Application started %s", index)
        handler.flush()
        assert (tmp_path / "application.log.1").exists()
        assert len(list(tmp_path.glob("application.log*"))) <= 4
    finally:
        for handler in logger.handlers[:]:
            handler.close()
            logger.removeHandler(handler)
