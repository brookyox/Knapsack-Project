#ifndef EXHAUSTIVE_HPP
#define EXHAUSTIVE_HPP

#include "../common/structures.hpp"
#include <chrono>

KnapsackResult breadth_first_search(
    const vector<Item>& items,
    int capacity,
    chrono::steady_clock::time_point deadline
);

KnapsackResult KnapsackDFSRecursive(
    const vector<Item>& items,
    int capacity,
    chrono::steady_clock::time_point deadline
);

KnapsackResult KnapsackDFSIterative(
    const vector<Item>& items,
    int capacity,
    chrono::steady_clock::time_point deadline
);

#endif
