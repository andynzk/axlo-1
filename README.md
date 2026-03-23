# High-Frequency Data Streaming & Analytics Pipeline

## 1. Overview
This project implements a high-performance data pipeline designed to ingest, process, and analyze real-time market data (Orderbook L2) from cryptocurrency exchanges. The core architecture focuses on minimizing latency by offloading heavy computational tasks (Protobuf decoding and statistical aggregation) from Python to a **native C++ engine**.

## 2. Technical Stack
* **Language:** C++14 (Analytics), Python 3.13 (API/Ingest)
* **Communication:** Pybind11, gRPC/Protobuf
* **Storage:** Redis 7.0 (Streams)
* **Framework:** FastAPI, Uvicorn
* **DevOps:** Docker Multi-stage builds

## 3. Getting Started
### Clone the repository
`git clone https://github.com/andynzk/axlo-1.git `
`cd axlo-1`

### Set up environment variables
Clone the example environment file and adjust values if necessary
`cp app/.env.example app/.env`

### Build and start the stackThis command compiles the C++ module, installs Python dependencies, and starts the services (Redis + API).
`docker compose up --build -d`

This command stops the system
`docker compose down`

### Access the API
This command lets you view the interactive Swagger documentation
Open `http://localhost:8000/docs`

## 4. Architectural Decisions

### Data Serialization: Protocol Buffers (Protobuf)
* **Decision:** Use Google Protobuf instead of JSON for data transport.
* **Rationale:** JSON parsing is a known bottleneck in Python. Protobuf provides a **reduction in message size** and offers a strict schema contract (`market.proto`), ensuring type safety between the C++ producer and Python consumers.

### Transport Layer: Redis Streams (`XREVRANGE`)
* **Decision:** Use Redis Streams as a message bus with a rolling buffer (`MAXLEN`).
* **Rationale:** Unlike Pub/Sub, Streams provide **temporal persistence**. By using `XREVRANGE` in the API, we prioritize **LIFO (Last-In, First-Out)** access.
* **Trade-off:** This "On-the-fly" aggregation model avoids the complexity of a permanent Time-Series Database (TSDB) while ensuring the API always serves the most recent market state (the "Live" window).

### Processing: C++ Hybrid Engine (Pybind11)
* **Decision:** Embed a C++ analytics module into the FastAPI application.
* **Rationale:** * **Memory Efficiency:** The C++ aggregator uses a **Zero-Allocation pattern** by reusing a single Protobuf object with `.Clear()` during iterations.
    * **Concurrency:** By using `py::mod_gil_not_used()`, the C++ engine executes outside the Python Global Interpreter Lock, allowing the API to handle multiple concurrent requests without blocking.

## 5. Data Flow & Transformation

1.  **Ingestion:** Python WebSocket client receives raw JSON, converts it to Protobuf, and pushes to Redis (`XADD`).
2.  **Retrieval:** FastAPI receives a GET request and pulls the last $N$ binary messages via `XREVRANGE`.
3.  **Aggregation (C++):** * The binary vector is passed to `computeDescriptiveStats`.
    * The engine identifies the **Anchor** (oldest) and **Latest** (newest) messages.
    * It computes the **Spread Evolution (%)**, **Min/Max Spreads**, and **Volume Imbalance**.
4.  **Response:** The structured `AggregateStats` object is returned to the user as JSON.

## 6. Performance & Reliability

### Optimization Highlights
* **Pointer Management:** The C++ module avoids unnecessary copies by using `const std::vector<std::string>&` for input.
* **Numerical Stability:** Statistical calculations include use `double` precision for financial accuracy.

### Quality Assurance
* **Unit Testing:** A dedicated suite using **GoogleTest (GTest)** validates the math logic independently of the network stack.

## 7. Testing Strategy
### C++ Core Logic Tests (Unit Testing)
The analytics engine is tested in isolation using GoogleTest (GTest). These tests simulate Protobuf message streams to validate mathematical calculations without network latency.

* **Spread Calculation:**: Ensures min_spread and max_spread are accurately captured within a given data window.

* **Market Evolution:**: Validates the percentage change logic while respecting the reverse chronological order of XREVRANGE.

* **Volume Imbalance:**: Tests the detection of volume surplus (Buyers vs. Sellers) across multiple frames.

### Python API & Integration Tests (Functional Testing)
Using Pytest and Httpx, these tests verify that the FastAPI server communicates correctly with the binary module and Redis.