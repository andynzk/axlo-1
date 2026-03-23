# High-Frequency Data Streaming & Analytics Pipeline

## 1. Overview
This project implements a high-performance data pipeline designed to ingest, process, and analyze real-time market data (Orderbook L2) from cryptocurrency exchanges. The core architecture focuses on minimizing latency by offloading heavy computational tasks (Protobuf decoding and statistical aggregation) from Python to a **native C++ engine**.

## 2. Technical Stack
* **Language:** C++14 (Analytics), Python 3.13 (API/Ingest)
* **Communication:** Pybind11, gRPC/Protobuf
* **Storage:** Redis 7.0 (Streams)
* **Framework:** FastAPI, Uvicorn
* **DevOps:** Docker Multi-stage builds


## 3. Architectural Decisions

### A. Data Serialization: Protocol Buffers (Protobuf)
* **Decision:** Use Google Protobuf instead of JSON for data transport.
* **Rationale:** JSON parsing is a known bottleneck in Python. Protobuf provides a **reduction in message size** and offers a strict schema contract (`market.proto`), ensuring type safety between the C++ producer and Python consumers.

### B. Transport Layer: Redis Streams (`XREVRANGE`)
* **Decision:** Use Redis Streams as a message bus with a rolling buffer (`MAXLEN`).
* **Rationale:** Unlike Pub/Sub, Streams provide **temporal persistence**. By using `XREVRANGE` in the API, we prioritize **LIFO (Last-In, First-Out)** access.
* **Trade-off:** This "On-the-fly" aggregation model avoids the complexity of a permanent Time-Series Database (TSDB) while ensuring the API always serves the most recent market state (the "Live" window).

### C. Processing: C++ Hybrid Engine (Pybind11)
* **Decision:** Embed a C++ analytics module into the FastAPI application.
* **Rationale:** * **Memory Efficiency:** The C++ aggregator uses a **Zero-Allocation pattern** by reusing a single Protobuf object with `.Clear()` during iterations.
    * **Concurrency:** By using `py::mod_gil_not_used()`, the C++ engine executes outside the Python Global Interpreter Lock, allowing the API to handle multiple concurrent requests without blocking.

## 4. Data Flow & Transformation

1.  **Ingestion:** Python WebSocket client receives raw JSON, converts it to Protobuf, and pushes to Redis (`XADD`).
2.  **Retrieval:** FastAPI receives a GET request and pulls the last $N$ binary messages via `XREVRANGE`.
3.  **Aggregation (C++):** * The binary vector is passed to `computeDescriptiveStats`.
    * The engine identifies the **Anchor** (oldest) and **Latest** (newest) messages.
    * It computes the **Spread Evolution (%)**, **Min/Max Spreads**, and **Volume Imbalance**.
4.  **Response:** The structured `AggregateStats` object is returned to the user as JSON.

## 5. Performance & Reliability

### Optimization Highlights
* **Pointer Management:** The C++ module avoids unnecessary copies by using `const std::vector<std::string>&` for input.
* **Numerical Stability:** Statistical calculations include use `double` precision for financial accuracy.

### Quality Assurance
* **Unit Testing:** A dedicated suite using **GoogleTest (GTest)** validates the math logic independently of the network stack.