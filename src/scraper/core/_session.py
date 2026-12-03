from collections.abc import Generator
from contextlib import contextmanager

import requests
from loguru import logger
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry


class LoggingSession(requests.Session):
    def request(self, method, url, **kwargs):  # type: ignore
        logger.debug(
            f"Before request: {method} {url} with params",
        )

        response = super().request(method, url, **kwargs)

        logger.debug(
            f"After request: Status {response.status_code}",
            extra={}
            if not response.ok
            else {
                "reason": response.reason,
                "url": response.url,
            },
        )

        return response


@contextmanager
def retry_session(
    total=5,
    backoff_factor=0.5,
    status_forcelist=(429, 500, 502, 503, 504),
    allowed_methods=None,
) -> Generator[LoggingSession]:
    retry = Retry(
        total=total,
        backoff_factor=backoff_factor,
        status_forcelist=status_forcelist,
        allowed_methods=allowed_methods,  # None = retry on all methods (urllib3 >= 1.26)
        raise_on_status=False,
    )
    adapter = HTTPAdapter(max_retries=retry)

    session = LoggingSession()
    session.mount("http://", adapter)
    session.mount("https://", adapter)

    try:
        yield session
    finally:
        session.close()
