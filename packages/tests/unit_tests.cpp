#include <gtest/gtest.h>
#include "metrics.hpp"
#include "market.pb.h"

class MarketMetricsTest : public ::testing::Test {
protected:
    MarketData::OrderBook book;

    void SetUp() override {
        book.set_symbol("ETH/USDT");
        
        // Configure asks with valid entries
        auto* a1 = book.add_asks();
        a1->add_values("2500.0");
        a1->add_values("10.0");

        auto* a2 = book.add_asks();
        a2->add_values("2501.0");
        a2->add_values("5.5");

        // Configure bids with valid entries
        auto* b1 = book.add_bids();
        b1->add_values("2499.0");
        b1->add_values("8.0");
    }
};

TEST_F(MarketMetricsTest, TestGetTotalDepth) {
    double ask_depth = getTotalDepth(book.asks());
    double bid_depth = getTotalDepth(book.bids());

    EXPECT_DOUBLE_EQ(ask_depth, 15.5);
    EXPECT_DOUBLE_EQ(bid_depth, 8.0);
}

TEST_F(MarketMetricsTest, TestProcessOrderBook) {
    std::string input_bytes;
    book.SerializeToString(&input_bytes);

    std::string output_bytes = processOrderBook(input_bytes);

    MarketData::OutputMetrics final_metrics;
    ASSERT_TRUE(final_metrics.ParseFromString(output_bytes));

    EXPECT_EQ(final_metrics.symbol(), "ETH/USDT");
    EXPECT_DOUBLE_EQ(final_metrics.total_depth_asks(), 15.5);
    EXPECT_DOUBLE_EQ(final_metrics.total_depth_bids(), 8.0);
    EXPECT_EQ(final_metrics.liquidity_imbalance(), MarketData::ImbalanceType(0));
}

TEST(MetricsSecurity, TestIncompleteOrderEntry) {
    MarketData::OrderEntry entry;
    // Invalid entry
    entry.add_values("2500.0");
    
    google::protobuf::RepeatedPtrField<MarketData::OrderEntry> entries;
    *entries.Add() = entry;

    EXPECT_DOUBLE_EQ(getTotalDepth(entries), 0.0);
}

std::string createSerializedMsg(double bid, double ask, double depthBids, double depthAsks) {
    MarketData::OutputMetrics m;
    m.set_best_bid(bid);
    m.set_best_ask(ask);
    m.set_total_depth_bids(depthBids);
    m.set_total_depth_asks(depthAsks);
    
    std::string out;
    m.SerializeToString(&out);
    return out;
}

class MetricsTest : public ::testing::Test {
protected:
};

TEST_F(MetricsTest, TestSpreadCalculation) {
    std::vector<std::string> data;
    data.push_back(createSerializedMsg(100.0, 105.0, 10, 10));
    data.push_back(createSerializedMsg(100.0, 102.0, 10, 10));
    data.push_back(createSerializedMsg(100.0, 108.0, 10, 10));

    auto stats = computeDescriptiveStats(data);

    EXPECT_NEAR(stats.minSpread, 0.0196, 1e-2);
    EXPECT_NEAR(stats.maxSpread, 0.0740, 1e-2);
}

TEST_F(MetricsTest, TestPriceEvolution) {
    std::vector<std::string> data;
    data.push_back(createSerializedMsg(110.0, 115.0, 10, 10));
    data.push_back(createSerializedMsg(105.0, 110.0, 10, 10)); 
    data.push_back(createSerializedMsg(100.0, 105.0, 10, 10));

    auto stats = computeDescriptiveStats(data);

    EXPECT_NEAR(stats.bidEvolutionPct, 0.1000, 1e-2);
    EXPECT_NEAR(stats.askEvolutionPct, 0.0952, 1e-2);
}

TEST_F(MetricsTest, TestBookImbalance) {
    std::vector<std::string> data;
    data.push_back(createSerializedMsg(100, 101, 200, 100));
    data.push_back(createSerializedMsg(100, 101, 50, 150));
    data.push_back(createSerializedMsg(100, 101, 300, 50));

    auto stats = computeDescriptiveStats(data);

    EXPECT_EQ(stats.bidImbalanceCount, 2);
    EXPECT_EQ(stats.askImbalanceCount, 1);
}

TEST_F(MetricsTest, TestEmptyData) {
    std::vector<std::string> data;
    auto stats = computeDescriptiveStats(data);

    EXPECT_DOUBLE_EQ(stats.bidEvolutionPct, 0.0);
}