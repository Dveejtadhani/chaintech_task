# This will make sure the app is always imported when
# Django starts so that shared_task will use this app.
# Only import Celery if Redis is available (optional)
try:
    from .celery import app as celery_app
    __all__ = ('celery_app',)
except Exception as e:
    # If Celery/Redis is not available, continue without it
    import logging
    logger = logging.getLogger(__name__)
    logger.warning(f"Celery not available: {e}. Email notifications will be disabled.")
    __all__ = ()

