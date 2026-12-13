
#ifndef STRUCTURES_HPP
#define STRUCTURES_HPP

#include <string>
#include <vector>
#include <utility>
#include <chrono>

using namespace std;

// Represents one item
struct Item {
    int id;
    int weight;
    int profit;
};

// Represents one knapsack instance
struct Instance {
    string instance_id;
    string family;
    int n;
    int capacity;
    vector<Item> items;
};

// Result for 0/1 Knapsack algorithms
struct KnapsackResult
{
    int totalValue;
    int totalWeight;
    vector<int> selectedItems;
    bool timedOut;

    KnapsackResult(
        int value = 0,
        int weight = 0,
        vector<int> selected = vector<int>(),
        bool timeout = false
    )
        : totalValue(value),
          totalWeight(weight),
          selectedItems(selected),
          timedOut(timeout)
    {
    }
};

// Result for Fractional Knapsack algorithms
struct FractionalResult {
    double totalValue = 0.0;
    double totalWeight = 0.0;

    // Each pair contains: (item ID, fraction taken)
    vector<pair<int, double>> selectedItems;
};

// Function pointer types for normal algorithms
using FractionalAlgorithm =
    FractionalResult (*)(const vector<Item>&, int);

using KnapsackAlgorithm =
    KnapsackResult (*)(const vector<Item>&, int);

// Function pointer type for exhaustive algorithms with a deadline
using TimedKnapsackAlgorithm =
    KnapsackResult (*)(
        const vector<Item>&,
        int,
        chrono::steady_clock::time_point
    );

#endif
