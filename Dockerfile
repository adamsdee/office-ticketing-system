FROM python:3.13-alpine AS runtime

WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    BUYBETTER_ENVIRONMENT=production \
    BUYBETTER_HOST=0.0.0.0 \
    BUYBETTER_PORT=8000

RUN apk upgrade --no-cache \
    && addgroup -S buybetter \
    && adduser -S -G buybetter buybetter

COPY requirements.txt /app/requirements.txt
RUN python -m pip install --requirement /app/requirements.txt \
    && python -m pip install --upgrade "msgpack>=1.2.3,<2" "setuptools>=78.1.1" "urllib3>=2.8,<3" \
    && find /usr/local/lib/python3.13/site-packages -maxdepth 1 -type d \( -name 'msgpack-1.1.2.dist-info' -o -name 'setuptools-70.3.0.dist-info' -o -name 'urllib3-2.7.0.dist-info' \) -exec rm -rf '{}' + \
    && python -c "from importlib.metadata import version; assert tuple(map(int, version('msgpack').split('.')[:3])) >= (1, 2, 3); assert tuple(map(int, version('setuptools').split('.')[:3])) >= (78, 1, 1); assert tuple(map(int, version('urllib3').split('.')[:3])) >= (2, 8, 0)"

COPY . /app
RUN mkdir -p /app/data && chown -R buybetter:buybetter /app

USER buybetter
EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --start-period=20s --retries=3 \
  CMD python -c "import os, urllib.request; from urllib.parse import urlparse; host = urlparse(os.environ['BUYBETTER_PUBLIC_BASE_URL']).netloc; request = urllib.request.Request('http://127.0.0.1:8000/api/health/ready', headers={'Host': host}); urllib.request.urlopen(request, timeout=3)"

# Apply committed database migrations before starting the web process. Keeping
# this in the image avoids platform-specific parsing of chained commands.
CMD ["/bin/sh", "-c", "alembic upgrade head && if [ -n \"$BUYBETTER_TEST_USERS_PASSWORD\" ]; then python -m scripts.seed_test_users; fi && exec python -m backend"]
