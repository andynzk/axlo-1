#include <pybind11/pybind11.h>
#include "metrics.hpp"

namespace py = pybind11;
// Custom exception
static py::exception<std::runtime_error> metrics_value_error;

PYBIND11_MODULE(metrics, m, py::mod_gil_not_used()) {
    py::register_exception<std::runtime_error>(m, "MetricsValueError");
    m.doc() = ""; // optional module docstring
    m.def("get_metrics", [](const std::string& input) {
        return py::bytes(processOrderBook(input));
    }, "A function to get the metrics of an order book");
}