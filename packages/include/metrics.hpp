#pragma once
#include <string>
#include <google/protobuf/repeated_field.h>
#include "market.pb.h"

using namespace std;

struct AggregateStats {
    double bidEvolutionPct;
    double askEvolutionPct;
    double minSpread;
    double maxSpread;
    int bidImbalanceCount;
    int askImbalanceCount;
};

using OrderEntries = google::protobuf::RepeatedPtrField<MarketData::OrderEntry>;
double getTotalDepth(const OrderEntries& entries);
string processOrderBook(const string& data);
AggregateStats computeDescriptiveStats(const vector<string>& data);