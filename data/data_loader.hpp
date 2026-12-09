
#ifndef DATA_LOADER_HPP
#define DATA_LOADER_HPP

#include "../common/structures.hpp"
#include <string>
#include <vector>

vector<Instance> loadInstances(
    const string& instancesFile,
    const string& itemsFile
);

#endif
