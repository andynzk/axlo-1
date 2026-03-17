cmake_minimum_required(VERSION 3.15)
project(axlo LANGUAGES CXX)

set(PYBIND11_FINDPYTHON ON)
set(CMAKE_CXX_STANDARD 14)
set(CMAKE_CXX_STANDARD_REQUIRED ON)

# Detect packages
find_package(pybind11 REQUIRED)
find_package(Protobuf REQUIRED)

# Include the header file (where metrics.hpp is located)
include_directories(include)

# Generating C++ source code from .proto files
protobuf_generate_cpp(PROTO_SRCS PROTO_HDRS market.proto)

# Compile the logic (metrics.cpp) and the Python bridge (bridge.cpp)
pybind11_add_module(metrics 
    src/metrics.cpp 
    src/bridge.cpp
    ${PROTO_SRCS}
)

target_include_directories(metrics PRIVATE 
    ${CMAKE_CURRENT_BINARY_DIR}
    ${Protobuf_INCLUDE_DIRS}
    include
)

target_link_libraries(metrics PRIVATE 
    ${Protobuf_LIBRARIES}
)