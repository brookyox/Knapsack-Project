
#include "dynamic_programming.hpp"
#include <algorithm>
#include <vector>
// Bottom-Up Dynamic Programming (Tabulation) for the 0/1 knapsack.
// dp[w] = best value reachable with capacity w using the items seen so far.
// keep[i][w] = true if item i was taken to reach dp[w] (used to rebuild the solution).
// Time   : O(n * W)
// Memory : O(W) values + O(n * W) bits

using namespace std;

KnapsackResult bottom_up_dp(const vector<Item> &items, int capacity)
{
    KnapsackResult result;
    int n = items.size();
    if (capacity < 0 || n == 0)
        return result;

    vector<vector<long long>> dp(n + 1, vector<long long>(capacity + 1, 0));
    vector<vector<bool>> keep(n + 1, vector<bool>(capacity + 1, false));

    for (int i = 1; i <= n; i++)
    {
        int wi = items[i - 1].weight;
        int vi = items[i - 1].profit;
        for (int w = 0; w <= capacity; w++)
        {
            // Option 1: Exclude the item
            dp[i][w] = dp[i - 1][w];
            // Option 2: Include the item
            if (wi >= 0 && wi <= w && vi > 0)
            { // never useful
                long long include = dp[i - 1][w - wi] + vi;
                if (include > dp[i][w])
                {
                    dp[i][w] = include;
                    keep[i][w] = true;
                }
            }
        }
    }
    // Reconstruct the solution
    int w = capacity;
    for (int i = n; i >= 1; i--)
    {
        if (keep[i][w])
        {
            result.selectedItems.push_back(items[i - 1].id);
            result.totalWeight += items[i - 1].weight;
            w -= items[i - 1].weight;
        }
    }

    reverse(result.selectedItems.begin(), result.selectedItems.end());
    result.totalValue = static_cast<int>(dp[n][capacity]);
    return result;
}
