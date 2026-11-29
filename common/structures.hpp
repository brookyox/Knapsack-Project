
#ifndef STRUCTURES_HPP
#define STRUCTURES_HPP

#include <string>
#include <vector>
#include <utility>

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
struct KnapsackResult {
    int totalValue = 0;
    int totalWeight = 0;
    vector<int> selectedItems;
};

// Result for Fractional Knapsack algorithms
struct FractionalResult {
    double totalValue = 0.0;
    double totalWeight = 0.0;

    // Each pair contains: (item ID, fraction taken)
    vector<pair<int, double>> selectedItems;
};

#endif
