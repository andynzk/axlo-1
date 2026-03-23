#include <pybind11/pybind11.h>
#include <pybind11/stl.h>
#include "metrics.hpp"

namespace py = pybind11;
// Custom exception
static py::exception<std::runtime_error> metrics_value_error;

PYBIND11_MODULE(metrics, m, py::mod_gil_not_used()) {
    py::class_<AggregateStats>(m, "AggregateStats")
        .def_readonly("bidEvolutionPct", &AggregateStats::bidEvolutionPct)
        .def_readonly("askEvolutionPct", &AggregateStats::askEvolutionPct)
        .def_readonly("minSpread", &AggregateStats::minSpread)
        .def_readonly("maxSpread", &AggregateStats::maxSpread)
        .def_readonly("bidImbalanceCount", &AggregateStats::bidImbalanceCount)
        .def_readonly("askImbalanceCount", &AggregateStats::askImbalanceCount);

    py::register_exception<std::runtime_error>(m, "MetricsValueError");
    // Calculate metrics derived from an order book
    m.def("get_metrics", [](const std::string& input) {
        return py::bytes(processOrderBook(input));
    }, "A function to get the metrics of an order book");
    // Calculate descriptive statistics from order book data
    m.def("compute_stats", &computeDescriptiveStats,
        "Compute stats from a list of binary Protobuf messages");
}