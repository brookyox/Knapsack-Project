
#include "dynamic_programming.hpp"
#include <algorithm>
#include <vector>

using namespace std;

// Recursive function with memoization.
int solve(
    int index,
    int remainingCapacity,
    const vector<Item>& items,
    vector<vector<int>>& memo
)
{
    // Base case: all items have been considered.
    if (index == static_cast<int>(items.size()))
    {
        return 0;
    }

    // Return the previously computed result.
    if (memo[index][remainingCapacity] != -1)
    {
        return memo[index][remainingCapacity];
    }

    // Option 1: exclude the current item.
    int exclude = solve(
        index + 1,
        remainingCapacity,
        items,
        memo
    );

    // Option 2: include the current item if it fits.
    int include = 0;

    if (items[index].weight >= 0 &&
        items[index].weight <= remainingCapacity)
    {
        include = items[index].profit + solve(
            index + 1,
            remainingCapacity - items[index].weight,
            items,
            memo
        );
    }

    // Store and return the maximum value.
    memo[index][remainingCapacity] = max(include, exclude);

    return memo[index][remainingCapacity];
}

KnapsackResult top_down(
    const vector<Item>& items,
    int capacity
)
{
    KnapsackResult result;

    if (capacity < 0 || items.empty())
    {
        return result;
    }

    int n = static_cast<int>(items.size());

    // Initialize the memoization table.
    vector<vector<int>> memo(
        n,
        vector<int>(capacity + 1, -1)
    );

    // Calculate the optimal value.
    result.totalValue = solve(0, capacity, items, memo);

    // Reconstruct the selected items.
    int remainingCapacity = capacity;

    for (int i = 0; i < n; i++)
    {
        int current = solve(i, remainingCapacity, items, memo);

        int exclude = solve(i + 1, remainingCapacity, items, memo);

        if (items[i].weight >= 0 &&
            items[i].weight <= remainingCapacity)
        {
            int include = items[i].profit +
                solve(
                    i + 1,
                    remainingCapacity - items[i].weight,
                    items,
                    memo
                );

            if (include > exclude && current == include)
            {
                result.selectedItems.push_back(items[i].id);
                result.totalWeight += items[i].weight;
                remainingCapacity -= items[i].weight;
            }
        }
    }

    return result;
}
