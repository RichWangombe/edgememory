import logging
from pythonjsonlogger import jsonlogger


def configure_logging(level: str = "INFO"):
    logger = logging.getLogger()
    logger.setLevel(level)
    handler = logging.StreamHandler()
    fmt = jsonlogger.JsonFormatter("%(asctime)s %(levelname)s %(name)s %(message)s")
    handler.setFormatter(fmt)
    logger.handlers = [handler]
