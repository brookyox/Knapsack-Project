
#include "data_loader.hpp"

#include <fstream>
#include <sstream>
#include <unordered_map>
#include <stdexcept>

using namespace std;

// Split a CSV line using commas
vector<string> splitCSV(const string& line) {
    vector<string> fields;
    string field;
    stringstream ss(line);

    while (getline(ss, field, ',')) {
        // Remove Windows carriage return if present
        if (!field.empty() && field.back() == '\r')
            field.pop_back();

        fields.push_back(field);
    }

    return fields;
}

vector<Instance> loadInstances(
    const string& instancesFile,
    const string& itemsFile
) {
    // Map each instance ID to its corresponding items
    unordered_map<string, vector<Item>> itemsMap;

    // 1. Read the items CSV
    ifstream itemsCSV(itemsFile);

    if (!itemsCSV.is_open())
        throw runtime_error("Cannot open items file: " + itemsFile);

    string line;

    // Skip header
    getline(itemsCSV, line);

    while (getline(itemsCSV, line)) {
        if (line.empty()) 
            continue;

        vector<string> fields = splitCSV(line);

        if (fields.size() < 4)
            throw runtime_error("Invalid row in items CSV");

        string instanceID = fields[0];

        Item item;
        item.id = stoi(fields[1]);
        item.weight = stoi(fields[2]);
        item.profit = stoi(fields[3]);

        itemsMap[instanceID].push_back(item);
    }

    itemsCSV.close();

    // 2. Read the instances CSV
    ifstream instancesCSV(instancesFile);

    if (!instancesCSV.is_open())
        throw runtime_error(
            "Cannot open instances file: " + instancesFile
        );

    vector<Instance> instances;

    // Skip header
    getline(instancesCSV, line);

    while (getline(instancesCSV, line)) {
        if (line.empty())
            continue;

        vector<string> fields = splitCSV(line);

        if (fields.size() < 5)
            throw runtime_error("Invalid row in instances CSV");

        Instance instance;

        instance.instance_id = fields[0];
        instance.family = fields[1];
        instance.n = stoi(fields[2]);
        instance.capacity = stoi(fields[4]);

        // 3. Attach the corresponding items
        auto it = itemsMap.find(instance.instance_id);

        if (it != itemsMap.end())
            instance.items = it->second;

        // Verify the number of loaded items
        if (instance.items.size() != instance.n) {
            throw runtime_error(
                "Incorrect number of items for instance: "
                + instance.instance_id
            );
        }

        instances.push_back(instance);
    }

    instancesCSV.close();

    return instances;
}
