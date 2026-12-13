#ifndef DYNAMIC_PROGRAMMING_HPP
#define DYNAMIC_PROGRAMMING_HPP

#include "../common/structures.hpp"

KnapsackResult bottom_up_dp(const vector<Item>& items, int capacity);

KnapsackResult top_down(const vector<Item>& items, int capacity);

#endif
