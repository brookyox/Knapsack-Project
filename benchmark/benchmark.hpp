
#ifndef BENCHMARK_HPP
#define BENCHMARK_HPP

#include "../common/structures.hpp"

#include <chrono>
#include <fstream>
#include <iomanip>
#include <stdexcept>
#include <string>
#include <vector>

#include <windows.h>
#include <psapi.h>

using namespace std;


// --------------------------------------------------
// Memory monitor
// --------------------------------------------------

class PeakMemoryMonitor
{
private:
    size_t baselineBytes;
    size_t baselinePeakBytes;
    size_t peakBytes;

    static bool getMemoryInfo(
        size_t& workingSet,
        size_t& peakWorkingSet
    )
    {
        PROCESS_MEMORY_COUNTERS counters;
        counters.cb = sizeof(counters);

        if (!GetProcessMemoryInfo(
                GetCurrentProcess(),
                &counters,
                sizeof(counters)))
        {
            return false;
        }

        workingSet =
            static_cast<size_t>(counters.WorkingSetSize);

        peakWorkingSet =
            static_cast<size_t>(counters.PeakWorkingSetSize);

        return true;
    }

public:

    PeakMemoryMonitor()
    {
        size_t currentPeak = 0;

        if (!getMemoryInfo(baselineBytes, currentPeak))
            throw runtime_error("Could not read baseline memory");

        baselinePeakBytes = currentPeak;
        peakBytes = currentPeak;
    }

    void stop()
    {
        size_t currentWorkingSet = 0;
        size_t currentPeak = 0;

        if (!getMemoryInfo(currentWorkingSet, currentPeak))
            throw runtime_error("Could not read peak memory");

        peakBytes = currentPeak;
    }

    size_t getBaselineBytes() const
    {
        return baselineBytes;
    }

    size_t getPeakBytes() const
    {
        return peakBytes;
    }

    size_t getAdditionalPeakBytes() const
    {
        return peakBytes > baselinePeakBytes
            ? peakBytes - baselinePeakBytes
            : 0;
    }
};


// --------------------------------------------------
// Memory conversion
// --------------------------------------------------

inline double bytesToMB(size_t bytes)
{
    return static_cast<double>(bytes) /
           (1024.0 * 1024.0);
}


// --------------------------------------------------
// Normal benchmark: Fractional and Dynamic Programming
// --------------------------------------------------

template <typename Result, typename Algorithm>
void benchmark(
    const vector<Instance>& instances,
    const string& algorithmName,
    Algorithm algorithm,
    int repetitions,
    int BATCH_SIZE,
    ofstream& output
)
{
    if (repetitions <= 0 || BATCH_SIZE <= 0)
        throw invalid_argument("Invalid benchmark configuration");

    if (!output.is_open())
        throw runtime_error("Output file is not open");

    for (const Instance& instance : instances)
    {
        double totalTime = 0.0;

        Result result{};

        // Start memory measurement.
        PeakMemoryMonitor memoryMonitor;

        for (int r = 0; r < repetitions; r++)
        {
            auto start = chrono::steady_clock::now();

            for (int i = 0; i < BATCH_SIZE; i++)
            {
                result = algorithm(
                    instance.items,
                    instance.capacity
                );
            }

            auto end = chrono::steady_clock::now();

            double elapsed =
                chrono::duration<double, micro>(end - start).count();

            totalTime += elapsed / BATCH_SIZE;
        }

        double averageTime = totalTime / repetitions;

        // Finish memory measurement.
        memoryMonitor.stop();

        double baselineMB =
            bytesToMB(memoryMonitor.getBaselineBytes());

        double peakMB =
            bytesToMB(memoryMonitor.getPeakBytes());

        double additionalPeakMB =
            bytesToMB(memoryMonitor.getAdditionalPeakBytes());

        output << algorithmName << ","
               << instance.instance_id << ","
               << instance.family << ","
               << instance.n << ","
               << instance.capacity << ","
               << fixed << setprecision(6)
               << averageTime << ","
               << baselineMB << ","
               << peakMB << ","
               << additionalPeakMB << ","
               << "COMPLETED,"
               << result.totalValue << ","
               << result.totalWeight << "\n";
    }
}


// --------------------------------------------------
// Exhaustive benchmark: Recursive DFS, Iterative DFS, BFS
// --------------------------------------------------

template <typename Algorithm>
void benchmarkExhaustive(
    const vector<Instance>& instances,
    const string& algorithmName,
    Algorithm algorithm,
    int repetitions,
    ofstream& output,
    double timeoutSeconds
)
{
    if (repetitions <= 0 || timeoutSeconds < 0)
        throw invalid_argument("Invalid benchmark configuration");

    if (!output.is_open())
        throw runtime_error("Output file is not open");

    for (const Instance& instance : instances)
    {
        double totalTime = 0.0;
        double lastElapsed = 0.0;

        bool timedOut = false;

        KnapsackResult result{};

        // Start memory measurement.
        PeakMemoryMonitor memoryMonitor;

        for (int r = 0; r < repetitions; r++)
        {
            auto start = chrono::steady_clock::now();

            // Zero means no timeout.
            chrono::steady_clock::time_point deadline =
                timeoutSeconds == 0
                    ? chrono::steady_clock::time_point::max()
                    : start + chrono::duration_cast<
                        chrono::steady_clock::duration>(
                            chrono::duration<double>(timeoutSeconds)
                      );

            result = algorithm(
                instance.items,
                instance.capacity,
                deadline
            );

            auto end = chrono::steady_clock::now();

            lastElapsed =
                chrono::duration<double, micro>(end - start).count();

            totalTime += lastElapsed;

            if (result.timedOut)
            {
                timedOut = true;
                break;
            }
        }

        // Finish memory measurement.
        memoryMonitor.stop();

        double baselineMB =
            bytesToMB(memoryMonitor.getBaselineBytes());

        double peakMB =
            bytesToMB(memoryMonitor.getPeakBytes());

        double additionalPeakMB =
            bytesToMB(memoryMonitor.getAdditionalPeakBytes());

        if (timedOut)
        {
            // Record the actual duration of the timed-out execution.
            output << algorithmName << ","
                   << instance.instance_id << ","
                   << instance.family << ","
                   << instance.n << ","
                   << instance.capacity << ","
                   << fixed << setprecision(6)
                   << lastElapsed << ","
                   << baselineMB << ","
                   << peakMB << ","
                   << additionalPeakMB << ","
                   << "TIMEOUT,,\n";
        }
        else
        {
            double averageTime = totalTime / repetitions;

            output << algorithmName << ","
                   << instance.instance_id << ","
                   << instance.family << ","
                   << instance.n << ","
                   << instance.capacity << ","
                   << fixed << setprecision(6)
                   << averageTime << ","
                   << baselineMB << ","
                   << peakMB << ","
                   << additionalPeakMB << ","
                   << "COMPLETED,"
                   << result.totalValue << ","
                   << result.totalWeight << "\n";
        }
    }
}

#endif
