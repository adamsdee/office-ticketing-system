import uvicorn

from .config import get_settings


if __name__ == "__main__":
  settings = get_settings()
  uvicorn.run("backend.main:app", host=settings.host, port=settings.port, reload=False, access_log=False, log_config=None)
