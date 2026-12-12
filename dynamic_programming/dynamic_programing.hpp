#ifndef DYNAMIC_PROGRAMING_HPP
#define DYNAMIC_PROGRAMING_HPP

#include "../common/structures.hpp"

KnapsackResult bottom_up_dp(const vector<Item>& items, int capacity);

KnapsackResult top_down(const vector<Item>& items, int capacity);

#endif
