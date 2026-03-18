#include <numeric>
#include <stdexcept>
#include <string>
#include "metrics.hpp"
#include "market.pb.h"

double getTotalDepth(const OrderEntries& entries) {
    return std::accumulate(entries.begin(), entries.end(), 0.0,
        [](double currSize, const MarketData::OrderEntry& entry) {
            return entry.values_size() > 1 ? currSize + std::stod(entry.values(1)) : currSize;
        });
}

string processOrderBook(const std::string& data) {
    MarketData::OrderBook ob;
    if (!ob.ParseFromString(data)) {
        // message couldn't be decoded properly
        return "";
    }
    // check that both price and amount are set
    if (ob.asks_size() < 1 || ob.bids_size() < 1) {
        return "";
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
    std::string serialized_om;
    if (!om.SerializeToString(&serialized_om)) {
        throw std::runtime_error("Failed to serialize OutputMetrics");;
    }
    return serialized_om;
}