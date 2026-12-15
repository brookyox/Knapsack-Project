#include "../common/structures.hpp"
#include <queue>
#include <stack>
#include <tuple>
#include <utility>
#include <vector>

using namespace std; // Pour utiliser la nomination  Stack directement 

KnapsackResult KnapsackDFSIterative(int capacity, const vector<Item>& items) {
    int n = items.size();
    if (capacity <= 0 || n == 0) {
        return KnapsackResult{0, 0, {}};
    }
    int best_val = 0;
    int best_w = 0;
    vector<int> best_chosen;

    stack<tuple<int, int, int, int, vector<int>>> st;
    st.push({0, capacity, 0, 0, {}});

    while (!st.empty()) {
        auto [idx, rem_w, val, w, chosen] = st.top();//auto difinie le type de valeur retourner par .top()
        st.pop();

        if (idx == n || rem_w == 0) {//tous les items revues ou sac plein 
            if (val > best_val) {
                best_val = val;
                best_w = w;
                best_chosen = chosen;
            }
        } else {
           
            st.push({idx + 1, rem_w, val, w, chosen});// l'item[idx] exclue

            if (items[idx].weight <= rem_w) {//l'item[idx] est inclue
                vector<int> next_chosen = chosen;
                next_chosen.push_back(items[idx].id);
                st.push({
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
