#pragma once
#include <string>
#include <google/protobuf/repeated_field.h>
#include <pybind11/pybind11.h>
#include "market.pb.h"

namespace py = pybind11;
using namespace std;

using OrderEntries = google::protobuf::RepeatedPtrField<MarketData::OrderEntry>;
double getTotalDepth(const OrderEntries& entries);
string processOrderBook(const string& data);