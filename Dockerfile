# Runs the tests and the demo app without a GPU and without patient data.
#   docker build -t tmai .
#   docker run --rm tmai                                        # tests
#   docker run --rm -p 127.0.0.1:8600:8600 tmai demo            # demo app
# For the experiments: --build-arg TORCH_INDEX=https://download.pytorch.org/whl/cu118, --gpus all, and mount data, cache and runs.
FROM python:3.12-slim
ARG TORCH_INDEX=https://download.pytorch.org/whl/cpu
WORKDIR /app
RUN apt-get update && apt-get install -y --no-install-recommends git && rm -rf /var/lib/apt/lists/*
RUN pip install --no-cache-dir torch==2.7.1 torchvision==0.22.1 --index-url ${TORCH_INDEX}
COPY requirements/docker.txt requirements/docker.txt
RUN pip install --no-cache-dir -r requirements/docker.txt
COPY . .
RUN useradd --create-home app && chown -R app /app && printf '#!/bin/sh\ncase "$1" in\n  demo) exec python -m http.server 8600 --directory web ;;\n  "") exec python -m pytest -p no:cacheprovider ;;\n  *) exec "$@" ;;\nesac\n' > /usr/local/bin/start && chmod +x /usr/local/bin/start
USER app
ENV PYTHONPATH=/app OMP_NUM_THREADS=2
ENTRYPOINT ["start"]
