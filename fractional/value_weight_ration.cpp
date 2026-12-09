
#include "fractional.hpp"

#include <algorithm>
#include <vector>

using namespace std;

FractionalResult value_weight_ratio(
    const vector<Item> &items,
    int capacity)
{
    FractionalResult result;

    if (capacity <= 0)
        return result;

    // Work on a copy to avoid modifying the original items
    vector<Item> sortedItems = items;

    // Sort items by profit/weight ratio (descending)
    sort(sortedItems.begin(), sortedItems.end(), [](const Item &a, const Item &b)
         {

        // Handle zero-weight items
        if (a.weight == 0 && b.weight != 0)
            return true;

        if (b.weight == 0 && a.weight != 0)
            return false;

        if (a.weight == 0 && b.weight == 0)
            return a.id < b.id;

        //instead of comparing a/b<c/d we do a*d<b*c
        long long left =
            1LL * a.profit * b.weight;

        long long right =
            1LL * b.profit * a.weight;

        if (left != right)
            return left > right;

        return a.id < b.id; });

    int remainingCapacity = capacity;

    // Select items in descending ratio order
    for (const Item &item : sortedItems)
    {

        if (item.profit <= 0)
            continue;

        if (remainingCapacity <= 0)
            break;

        // Take the entire item if possible
        if (item.weight <= remainingCapacity)
        {

            result.totalValue += item.profit;
            result.totalWeight += item.weight;

            result.selectedItems.push_back(
                {item.id, 1.0});

            remainingCapacity -= item.weight;
        }

        // Otherwise, take only the available fraction
        else
        {

            double fraction =
                static_cast<double>(remainingCapacity) / item.weight;

            result.totalValue += item.profit * fraction;
            result.totalWeight += remainingCapacity;

            result.selectedItems.push_back(
                {item.id, fraction});

            remainingCapacity = 0;
        }
    }

    return result;
}
