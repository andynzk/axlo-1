cmake_minimum_required(VERSION 3.15)
project(axlo LANGUAGES CXX)

set(PYBIND11_FINDPYTHON ON)
set(CMAKE_CXX_STANDARD 14)
set(CMAKE_CXX_STANDARD_REQUIRED ON)

find_package(pybind11 REQUIRED)
find_package(Protobuf REQUIRED)

protobuf_generate_cpp(PROTO_SRCS PROTO_HDRS market.proto)

pybind11_add_module(metrics 
    metrics.cpp 
    ${PROTO_SRCS}
)

# Include headers
target_include_directories(metrics PRIVATE 
    ${CMAKE_CURRENT_BINARY_DIR} # location of .pb.h files
    ${Protobuf_INCLUDE_DIRS}
)

# Linking libraries (Linker)
target_link_libraries(metrics PRIVATE 
    ${Protobuf_LIBRARIES}
)