#include "bfs.hpp"
#include <queue>

using namespace std;

struct BFSNode {
    int level;
    int totalWeight;
    int totalValue;
    vector<int> selectedItems;
};

KnapsackResult breadth_first_search(
            int capacity,
            const vector<Item>& items)
{
    KnapsackResult result;

    if (capacity < 0)
        return result;

    queue<BFSNode> q;

    q.push({0, 0, 0, {}});

    while (!q.empty())
    {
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

        // Exclude the current item.
        BFSNode excludeNode = current;
        excludeNode.level++;
        q.push(excludeNode);

        // Include the current item if capacity allows.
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
