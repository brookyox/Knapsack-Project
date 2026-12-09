#include "../common/structures.hpp"
#include <queue>
#include <stack>
#include <tuple>
#include <utility>
#include <vector>

using namespace std; // Pour utiliser la nomination  Queue directement 

KnapsackResult KnapsackBFS(int capacity, const vector<Item>& items) {
    int n = items.size();
    int best_val = 0;
    int best_w = 0;
    vector<int> best_chosen;

    queue<tuple<int, int, int, int, vector<int>>> q;
    q.push({0, capacity, 0, 0, {}});

    while (!q.empty()) {
        auto [idx, rem_w, val, w, chosen] = q.front();
        q.pop();

        if (idx == n || rem_w == 0) {
            if (val > best_val) {
                best_val = val;
                best_w = w;
                best_chosen = chosen;
            }
        } else {
            // Exclude items[idx]
            q.push({idx + 1, rem_w, val, w, chosen});

            // Include items[idx]
            if (items[idx].weight <= rem_w) {
                vector<int> next_chosen = chosen;
                next_chosen.push_back(items[idx].id);
                q.push({
                    idx + 1,
                    rem_w - items[idx].weight,
                    val + items[idx].profit,
                    w + items[idx].weight,
                    next_chosen
                });
            }
        }
    }

    return KnapsackResult{best_val, best_w, best_chosen};
}