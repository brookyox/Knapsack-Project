#include "fractional.hpp"
#include <algorithm>


FractionalResult highest_value_first(const vector<Item>& items, int capacity) {
    FractionalResult result;
    if (capacity <= 0) return result;

    vector<Item> sorted = items;
    sort(sorted.begin(), sorted.end(), [](const Item& a, const Item& b) {
        if (a.profit != b.profit) return a.profit > b.profit;
        if (a.weight != b.weight) return a.weight < b.weight;
        return a.id < b.id;
    });

    double remaining = capacity;
    for (const Item& it : sorted) {
        if (it.profit <= 0) continue;
        if (it.weight <= remaining) {
            result.selectedItems.push_back({it.id, 1.0});
            result.totalValue += it.profit;
            result.totalWeight += it.weight;
            remaining -= it.weight;
        } else {
            double fraction = remaining / it.weight;
            result.selectedItems.push_back({it.id, fraction});
            result.totalValue += it.profit * fraction;
            result.totalWeight += remaining;
            break;
        }
        if (remaining <= 0) break;
    }
    return result;
}
