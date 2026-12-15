
#include <iostream>
#include <fstream>
#include <functional>
#include <chrono>
#include <stdexcept>
#include <string>
#include <vector>

#include "data/data_loader.hpp"
#include "benchmark/benchmark.hpp"
#include "fractional/fractional.hpp"
#include "exhaustive/exhaustive.hpp"
#include "dynamic_programming/dynamic_programming.hpp"

using namespace std;

// --------------------------------------------------
// Benchmark configuration
// --------------------------------------------------

struct BenchmarkConfig
{
    string size;

    int fractionalBatchSize;
    int dpBatchSize;
    int exhaustiveBatchSize;

    int fractionalRepetitions;
    int dpRepetitions;
    int exhaustiveRepetitions;
};

vector<BenchmarkConfig> problemSizes = {
    {"0010", 100, 100, 20, 5, 5, 1},
    {"0020", 100, 100, 10, 5, 5, 1},
    {"0030", 100, 50, 5, 3, 3, 1},
    {"0050", 100, 20, 2, 1, 1, 1},
    /*{"0075", 100, 20, 2, 1, 1, 1},

    {"0150", 50, 5, 1, 1, 1, 1},
    {"0250", 50, 2, 1, 1, 1, 1},
    {"0400", 50, 1, 1, 1, 1, 1},
    {"0650", 50, 1, 1, 1, 1, 1},

    {"1000", 20, 1, 1, 1, 1, 1}
    {"1600", 20, 1, 1, 1, 1, 1},
    {"2500", 20, 1, 1, 1, 1, 1},

    {"4000", 10, 1, 1, 1, 1, 1},
    {"10000", 10, 1, 1, 1, 1, 1}*/
};

// Timeout for each Exhaustive execution, in seconds.
// Set to 0 to disable timeout.
const double EXHAUSTIVE_TIMEOUT_SECONDS = 1.0;

// --------------------------------------------------
// Algorithm function types
// --------------------------------------------------

// Fractional algorithms.
struct Algorithm
{
    string name;
    FractionalAlgorithm function;
};

// Dynamic Programming algorithms.
struct KnapsackAlgorithmInfo
{
    string name;
    KnapsackAlgorithm function;
};

// Exhaustive algorithms with timeout support.
using TimedKnapsackAlgorithm =
    KnapsackResult (*)(
        const vector<Item> &,
        int,
        chrono::steady_clock::time_point);

struct ExhaustiveAlgorithmInfo
{
    string name;
    TimedKnapsackAlgorithm function;
};

// --------------------------------------------------
// Strategy structure
// --------------------------------------------------

struct Strategy
{
    string name;

    vector<Algorithm> fractionalAlgorithms;

    vector<KnapsackAlgorithmInfo> knapsackAlgorithms;

    vector<ExhaustiveAlgorithmInfo> exhaustiveAlgorithms;
};

// --------------------------------------------------
// All strategies and their algorithms
// --------------------------------------------------

vector<Strategy> strategies = {

    {"Fractional",

     {{"Greedy Ratio", value_weight_ratio},
      {"Highest Value", highest_value_first},
      {"Lowest Weight", lowest_weight_first}},

     {},

     {}},

    {"Dynamic Programming",

     {},

     {{"Top Down", top_down},
      {"Bottom Up", bottom_up_dp}},

     {}},

    {"Exhaustive",

     {},

     {},

     {{"Recursive DFS", KnapsackDFSRecursive},
      {"Iterative DFS", KnapsackDFSIterative},
      {"BFS", breadth_first_search}}}};

// --------------------------------------------------
// CSV header
// --------------------------------------------------

void writeCSVHeader(ofstream& output)
{
    output << "algorithm,instance_id,family,n,capacity,"
           << "average_time_us,"
           << "baseline_memory_mb,"
           << "peak_memory_mb,"
           << "additional_peak_memory_mb,"
           << "baseline_private_mb,"
           << "peak_private_mb,"
           << "additional_private_mb,"
           << "status,total_value,total_weight\n";
}

// --------------------------------------------------
// Main
// --------------------------------------------------

int main()
{
    for (const BenchmarkConfig &size : problemSizes)
    {
        cout << "\n========== Processing n = "
             << size.size << " ==========" << endl;

        string instancesFile =
            "knapsack_dataset_students/knapsack_n" + size.size +
            "/instances_n" + size.size + ".csv";

        string itemsFile =
            "knapsack_dataset_students/knapsack_n" + size.size +
            "/items_n" + size.size + ".csv";

        try
        {
            // Load dataset.
            vector<Instance> instances =
                loadInstances(instancesFile, itemsFile);

            cout << "Loaded instances: "
                 << instances.size() << endl;

            // Loop through strategies.
            for (const Strategy &strategy : strategies)
            {
                cout << "\nStrategy: "
                     << strategy.name << endl;

                // ------------------------------------------
                // Fractional algorithms
                // ------------------------------------------

                for (const Algorithm &algorithm :
                     strategy.fractionalAlgorithms)
                {
                    string resultsFile =
                        "results/fractional/" + algorithm.name +
                        "_n" + size.size + "memory.csv";

                    ofstream output(resultsFile);

                    if (!output.is_open())
                        throw runtime_error(
                            "Cannot create results file: " + resultsFile);

                    writeCSVHeader(output);

                    cout << "\nStarting: "
                         << algorithm.name << endl;

                    benchmark<FractionalResult>(
                        instances,
                        algorithm.name,
                        algorithm.function,
                        size.fractionalRepetitions,
                        size.fractionalBatchSize,
                        output);

                    output.close();

                    cout << algorithm.name
                         << " completed!" << endl;
                }

                // ------------------------------------------
                // Dynamic Programming algorithms
                // ------------------------------------------

                for (const KnapsackAlgorithmInfo &algorithm :
                     strategy.knapsackAlgorithms)
                {
                    string resultsFile =
                        "results/dynamic_programming/" +
                        algorithm.name +
                        "_n" + size.size + "memory.csv";

                    ofstream output(resultsFile);

                    if (!output.is_open())
                        throw runtime_error(
                            "Cannot create results file: " + resultsFile);

                    writeCSVHeader(output);

                    cout << "\nStarting: "
                         << algorithm.name << endl;

                    benchmark<KnapsackResult>(
                        instances,
                        algorithm.name,
                        algorithm.function,
                        size.dpRepetitions,
                        size.dpBatchSize,
                        output);

                    output.close();

                    cout << algorithm.name
                         << " completed!" << endl;
                }

                // ------------------------------------------
                // Exhaustive algorithms
                // ------------------------------------------

                for (const ExhaustiveAlgorithmInfo &algorithm :
                     strategy.exhaustiveAlgorithms)
                {
                    string resultsFile =
                        "results/exhaustive/" +
                        algorithm.name +
                        "_n" + size.size + "memory.csv";

                    ofstream output(resultsFile);

                    if (!output.is_open())
                        throw runtime_error(
                            "Cannot create results file: " + resultsFile);

                    writeCSVHeader(output);

                    cout << "\nStarting: "
                         << algorithm.name << endl;

                    cout << "Timeout: "
                         << EXHAUSTIVE_TIMEOUT_SECONDS
                         << " seconds per execution" << endl;

                    benchmarkExhaustive(
                        instances,
                        algorithm.name,
                        algorithm.function,
                        size.exhaustiveRepetitions,
                        output,
                        EXHAUSTIVE_TIMEOUT_SECONDS);

                    output.close();

                    cout << algorithm.name
                         << " completed!" << endl;
                }
            }
        }

        catch (const exception &e)
        {
            cerr << "Error: " << e.what() << endl;
        }
    }

    return 0;
}
