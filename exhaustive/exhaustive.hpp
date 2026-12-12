#ifndef EXHAUSTIVE_HPP
#define EXHAUSTIVE_HPP

#include "../common/structures.hpp"

KnapsackResult breadth_first_search(const vector<Item>& items, int capacity);

KnapsackResult KnapsackDFSRecursive(const vector<Item>& items, int capacity);

KnapsackResult KnapsackDFSIterative(const vector<Item>& items, int capacity);

#endif
