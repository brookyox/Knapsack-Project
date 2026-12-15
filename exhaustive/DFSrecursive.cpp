#include "../common/structures.hpp"
#include <vector>


// 1. Recursive 0/1 Knapsack
KnapsackResult KnapsackDFSRecursive(int idx, int rem_w, const vector<Item>& items) {
    int n = items.size();

    if (idx == n || rem_w == 0) { //Base case 
        return KnapsackResult{0, 0, {}};
    }

    if (items[idx].weight > rem_w) { //L'item est trop lourd
        return KnapsackDFSRecursive(idx + 1, rem_w, items);
    }

    KnapsackResult exclude_res = KnapsackDFSRecursive(idx + 1, rem_w, items);// resultat exclu

    KnapsackResult include_res = KnapsackDFSRecursive(idx + 1, rem_w - items[idx].weight, items);// resultat inclue
    include_res.totalValue += items[idx].profit; // Ajouter valeur incluse
    include_res.totalWeight += items[idx].weight;// Ajouter poids inclue
    include_res.selectedItems.push_back(items[idx].id);//Ajouter l'item inclue

    if (include_res.totalValue > exclude_res.totalValue) { //Comparer le max
        return include_res;
    }
    return exclude_res;
}
