#pragma once
#include <string>
#include <google/protobuf/repeated_field.h>
#include "market.pb.h"

using namespace std;

using OrderEntries = google::protobuf::RepeatedPtrField<MarketData::OrderEntry>;
double getTotalDepth(const OrderEntries& entries);
string processOrderBook(const string& data);