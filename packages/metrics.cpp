#include <iostream>
#include <string>
#include <pybind11/pybind11.h>
#include "market.pb.h"

namespace py = pybind11;
using namespace std;


void processOrderBook(const string& data) {
    MarketData::OrderBook ob;
    if (!ob.ParseFromString(data)) {
        // message couldn't be decoded properly
        throw;
    }
    // implement the calculations
}

PYBIND11_MODULE(metrics, m, py::mod_gil_not_used()) {
    m.doc() = ""; // optional module docstring
    m.def("processOrderBook", &processOrderBook, "A function to get the metrics of an order book");
}