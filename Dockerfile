# syntax=docker/dockerfile:1
ARG PYTHON_VERSION=3.13.7
FROM python:${PYTHON_VERSION}-slim AS base

FROM base AS builder

RUN apt-get update && apt-get install -y \
    build-essential \
    cmake \
    protobuf-compiler \
    libprotobuf-dev \
    libgtest-dev \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

RUN python -m venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH"

RUN pip install --no-cache-dir pybind11 protobuf

COPY . .

RUN protoc --proto_path=packages --cpp_out=packages --python_out=packages packages/market.proto
WORKDIR /app/packages
RUN mkdir -p build && cd build && \
cmake -Dpybind11_DIR=$(python3 -m pybind11 --cmakedir) .. && \
make

# Tests
RUN ./build/run_unit_tests --gtest_color=yes

FROM base AS final

RUN apt-get update && apt-get install -y \
libprotobuf32 \
&& rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Get virtual environment and binaries
COPY --from=builder /opt/venv /opt/venv
COPY --from=builder /app/packages/build/metrics*.so /app/packages/build/
COPY --from=builder /app/packages/market_pb2.py /app/packages/

# Expose Python and its modules
ENV PATH="/opt/venv/bin:$PATH"
ENV PYTHONPATH="${PYTHONPATH}:/app/packages/build:/app/packages"
ENV PYTHONDONTWRITEBYTECODE=1
# logs in real-time
ENV PYTHONUNBUFFERED=1
# system level optimization
ENV PYTHONOPTIMIZE=1
# can be overriden by YML file
ENV EXCHANGES=bybit
ENV TOPICS=book
ENV SYMBOLS=BTC/USDT

ARG UID=10001
RUN adduser --disabled-password --gecos "" --home "/nonexistent" \
    --shell "/sbin/nologin" --no-create-home --uid "${UID}" appuser

RUN --mount=type=cache,target=/root/.cache/pip \
    --mount=type=bind,source=requirements.txt,target=requirements.txt \
    python -m pip install -r requirements.txt

COPY . .

USER appuser
EXPOSE 8000

# Run the application.
CMD ["fastapi", "dev", "app/main.py", "--host", "0.0.0.0"]
