
#include "../common/structures.hpp"
#include "exhaustive.hpp"
#include <chrono>

using namespace std;

// Recursive 0/1 Knapsack with timeout support.
KnapsackResult dfsRecursiveHelper(
    int idx,
    int rem_w,
    const vector<Item>& items,
    chrono::steady_clock::time_point deadline
)
{
    // Check timeout.
    if (chrono::steady_clock::now() >= deadline)
    {
        KnapsackResult result;
        result.timedOut = true;
        return result;
    }

    int n = static_cast<int>(items.size());

    // Base case: all items have been considered.
    if (idx == n)
    {
        return KnapsackResult();
    }

    // Option 1: exclude the current item.
    KnapsackResult exclude_res =
        dfsRecursiveHelper(idx + 1, rem_w, items, deadline);

    if (exclude_res.timedOut)
        return exclude_res;

    // Option 2: include the current item if possible.
    if (items[idx].weight < 0 || items[idx].weight > rem_w)
        return exclude_res;

    KnapsackResult include_res =
        dfsRecursiveHelper(
            idx + 1,
            rem_w - items[idx].weight,
            items,
            deadline
        );

    if (include_res.timedOut)
        return include_res;

    include_res.totalValue += items[idx].profit;
    include_res.totalWeight += items[idx].weight;
    include_res.selectedItems.push_back(items[idx].id);

    if (include_res.totalValue > exclude_res.totalValue)
        return include_res;

    return exclude_res;
}

KnapsackResult KnapsackDFSRecursive(
    const vector<Item>& items,
    int capacity,
    chrono::steady_clock::time_point deadline
)
{
    if (capacity < 0)
        return KnapsackResult();

    return dfsRecursiveHelper(0, capacity, items, deadline);
}
