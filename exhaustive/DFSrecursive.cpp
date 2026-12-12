#include "../common/structures.hpp"
#include "exhaustive.hpp"
#include <queue>
#include <stack>
#include <tuple>
#include <utility>
#include <vector>


// 1. Recursive 0/1 Knapsack
KnapsackResult dfsRecursiveHelper(
    int idx,
    int rem_w,
    const vector<Item>& items
) {
    int n = items.size();

    if (idx == n || rem_w == 0) {
        return KnapsackResult{0, 0, {}};
    }

    if (items[idx].weight > rem_w) {
        return dfsRecursiveHelper(idx + 1, rem_w, items);
    }

    KnapsackResult exclude_res = dfsRecursiveHelper(idx + 1, rem_w, items);

    KnapsackResult include_res = dfsRecursiveHelper(idx + 1, rem_w - items[idx].weight, items);
    include_res.totalValue += items[idx].profit;
    include_res.totalWeight += items[idx].weight;
    include_res.selectedItems.push_back(items[idx].id);

    if (include_res.totalValue > exclude_res.totalValue) {
        return include_res;
    }
    return exclude_res;
}
KnapsackResult KnapsackDFSRecursive(const vector<Item>& items,int capacity
) {
    return dfsRecursiveHelper(0, capacity, items);
}
