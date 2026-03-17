#include <iostream>
#include <numeric>
#include <stdexcept>
#include <string>
#include <google/protobuf/repeated_field.h>
#include <pybind11/pybind11.h>
#include "market.pb.h"

namespace py = pybind11;
using namespace std;
using OrderEntries = google::protobuf::RepeatedPtrField<MarketData::OrderEntry>;
// Custom exception
static py::exception<std::runtime_error> metrics_value_error;


double getTotalDepth(const OrderEntries& entries) {
    return accumulate(entries.begin(), entries.end(), 0.0,
        [](double currSize, const MarketData::OrderEntry& entry) {
            return currSize + stod(entry.values(1));
        });
}

py::bytes processOrderBook(const string& data) {
    MarketData::OrderBook ob;
    if (!ob.ParseFromString(data)) {
        // message couldn't be decoded properly
        return py::bytes("");
    }
    // check that both price and amount are set
    if (ob.asks_size() < 1 || ob.bids_size() < 1) {
        return py::bytes("");
    }
    double bidPrice = std::stod(ob.bids(0).values(0));
    double askPrice = std::stod(ob.asks(0).values(0));
    double bidDepth = getTotalDepth(ob.bids());
    double askDepth = getTotalDepth(ob.asks());
    MarketData::ImbalanceType imb;
    bidDepth > askDepth ? imb = MarketData::ImbalanceType(1): imb = MarketData::ImbalanceType(0);
    // build protobuf message
    MarketData::OutputMetrics om;
    om.set_symbol(ob.symbol());
    om.set_best_bid(bidPrice);
    om.set_best_ask(askPrice);
    om.set_spread(1 - (bidPrice / askPrice));
    om.set_total_depth_bids(bidDepth);
    om.set_total_depth_asks(askDepth);
    om.set_timestamp(ob.timestamp());
    om.set_liquidity_imbalance(imb);
    string serialized_om;
    if (!om.SerializeToString(&serialized_om)) {
        throw std::runtime_error("Failed to serialize OutputMetrics");;
    }
    // serialize data to bytes
    return py::bytes(serialized_om);
}

PYBIND11_MODULE(metrics, m, py::mod_gil_not_used()) {
    py::register_exception<std::runtime_error>(m, "MetricsValueError");
    m.doc() = ""; // optional module docstring
    m.def("processOrderBook", &processOrderBook, "A function to get the metrics of an order book");
}