
#ifndef FRACTIONAL_HPP
#define FRACTIONAL_HPP

#include "../common/structures.hpp"

FractionalResult value_weight_ratio(
    const vector<Item>& items,
    int capacity
);
FractionalResult highest_value_first(const vector<Item>& items, int capacity);
FractionalResult lowest_weight_first(const vector<Item>& items, int capacity);

#endif
