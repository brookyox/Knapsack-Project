
#include "../common/structures.hpp"
#include "exhaustive.hpp"
#include <chrono>
#include <stack>
#include <tuple>
#include <vector>

using namespace std;

KnapsackResult KnapsackDFSIterative(
    const vector<Item>& items,
    int capacity,
    chrono::steady_clock::time_point deadline
)
{
    KnapsackResult result;

    if (capacity < 0)
        return result;

    int n = static_cast<int>(items.size());

    stack<tuple<int, int, int, int, vector<int>>> st;

    // Initial state:
    // index, remaining capacity, value, weight, selected items.
    st.push(make_tuple(0, capacity, 0, 0, vector<int>()));

    while (!st.empty())
    {
        // Check timeout.
        if (chrono::steady_clock::now() >= deadline)
        {
            result.timedOut = true;
            return result;
        }

        int idx = get<0>(st.top());
        int rem_w = get<1>(st.top());
        int val = get<2>(st.top());
        int w = get<3>(st.top());
        vector<int> chosen = get<4>(st.top());

        st.pop();

        // All items have been considered.
        if (idx == n)
        {
            if (val > result.totalValue)
            {
                result.totalValue = val;
                result.totalWeight = w;
                result.selectedItems = chosen;
            }
        }
        else
        {
            // Option 1: exclude the current item.
            st.push(make_tuple(
                idx + 1,
                rem_w,
                val,
                w,
                chosen
            ));

            // Option 2: include the current item.
            if (items[idx].weight >= 0 &&
                items[idx].weight <= rem_w)
            {
                vector<int> next_chosen = chosen;
                next_chosen.push_back(items[idx].id);

                st.push(make_tuple(
                    idx + 1,
                    rem_w - items[idx].weight,
                    val + items[idx].profit,
                    w + items[idx].weight,
                    next_chosen
                ));
            }
        }
    }

    return result;
}

