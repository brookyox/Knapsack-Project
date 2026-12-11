#include "bottom_up.hpp"
#include <algorithm>

// Bottom-Up Dynamic Programming (Tabulation) for the 0/1 knapsack.
// dp[w] = best value reachable with capacity w using the items seen so far.
// keep[i][w] = true if item i was taken to reach dp[w] (used to rebuild the solution).
// Time   : O(n * W)
// Memory : O(W) values + O(n * W) bits
KnapsackResult bottom_up_dp(const vector<Item>& items, int capacity) {
    KnapsackResult result;
    int n = (int)items.size();
    if (capacity <= 0 || n == 0) return result;

    vector<long long> dp(capacity + 1, 0);
    vector<vector<bool>> keep(n, vector<bool>(capacity + 1, false));

    for (int i = 0; i < n; i++) {
        int wi = items[i].weight;
        long long vi = items[i].profit;
        if (vi <= 0 || wi > capacity) continue;   // never useful
        // right to left so each item is used at most once
        for (int w = capacity; w >= wi; w--) {
            if (dp[w - wi] + vi > dp[w]) {
                dp[w] = dp[w - wi] + vi;
                keep[i][w] = true;
            }
        }
    }

    // Reconstruction: walk the items backwards
    int w = capacity;
    for (int i = n - 1; i >= 0; i--) {
        if (keep[i][w]) {
            result.selectedItems.push_back(items[i].id);
            result.totalWeight += items[i].weight;
            w -= items[i].weight;
        }
    }
    reverse(result.selectedItems.begin(), result.selectedItems.end());
    result.totalValue = (int)dp[capacity];
    return result;
}
