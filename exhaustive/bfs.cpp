#include "../common/structures.hpp"
#include "exhaustive.hpp"
#include <chrono>
#include <queue>
#include <vector>

using namespace std;

struct BFSNode
{
    int level;
    int totalWeight;
    int totalValue;
    vector<int> selectedItems;
};

KnapsackResult breadth_first_search(
    const vector<Item>& items,
    int capacity,
    chrono::steady_clock::time_point deadline
)
{
    KnapsackResult result;

    if (capacity < 0)
        return result;

    queue<BFSNode> q;

    q.push({0, 0, 0, vector<int>()});

    while (!q.empty())
    {
        // Check timeout.
        if (chrono::steady_clock::now() >= deadline)
        {
            result.timedOut = true;
            return result;
        }

        BFSNode current = q.front();
        q.pop();

        if (current.level == static_cast<int>(items.size()))
        {
            if (current.totalValue > result.totalValue)
            {
                result.totalValue = current.totalValue;
                result.totalWeight = current.totalWeight;
                result.selectedItems = current.selectedItems;
            }

            continue;
        }

        const Item& item = items[current.level];

        // Option 1: exclude the current item.
        BFSNode excludeNode = current;
        excludeNode.level++;

        q.push(excludeNode);

        // Option 2: include the current item if capacity allows.
        if (item.weight >= 0 &&
            current.totalWeight + item.weight <= capacity)
        {
            BFSNode includeNode = current;

            includeNode.level++;
            includeNode.totalWeight += item.weight;
            includeNode.totalValue += item.profit;
            includeNode.selectedItems.push_back(item.id);

            q.push(includeNode);
        }
    }

    return result;
}
