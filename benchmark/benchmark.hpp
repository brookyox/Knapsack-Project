
#ifndef BENCHMARK_HPP
#define BENCHMARK_HPP

#ifndef NOMINMAX
#define NOMINMAX
#endif

#include "../common/structures.hpp"

#include <windows.h>
#include <psapi.h>

#include <iostream>
#include <fstream>
#include <chrono>
#include <string>
#include <vector>
#include <iomanip>
#include <stdexcept>

using namespace std;


// --------------------------------------------------
// Memory monitor
// --------------------------------------------------

class PeakMemoryMonitor
{
private:

    HANDLE monitorThread;
    HANDLE stopEvent;

    size_t baselineWorkingSet;
    size_t baselinePrivate;

    size_t peakWorkingSet;
    size_t peakPrivate;

    struct MonitorData
    {
        HANDLE stopEvent;

        size_t peakWorkingSet;
        size_t peakPrivate;
    };

    MonitorData data;

    // --------------------------------------------------
    // Monitoring thread
    // --------------------------------------------------

    static DWORD WINAPI monitorMemory(LPVOID parameter)
    {
        MonitorData* monitor =
            static_cast<MonitorData*>(parameter);

        while (true)
        {
            if (WaitForSingleObject(monitor->stopEvent, 1)
                == WAIT_OBJECT_0)
            {
                break;
            }

            PROCESS_MEMORY_COUNTERS_EX counters;
            ZeroMemory(&counters, sizeof(counters));

            counters.cb = sizeof(counters);

            if (GetProcessMemoryInfo(
                    GetCurrentProcess(),
                    reinterpret_cast<PROCESS_MEMORY_COUNTERS*>(&counters),
                    sizeof(counters)))
            {
                size_t workingSet =
                    static_cast<size_t>(counters.WorkingSetSize);

                size_t privateMemory =
                    static_cast<size_t>(counters.PrivateUsage);

                if (workingSet > monitor->peakWorkingSet)
                {
                    monitor->peakWorkingSet = workingSet;
                }

                if (privateMemory > monitor->peakPrivate)
                {
                    monitor->peakPrivate = privateMemory;
                }
            }
        }

        return 0;
    }


    // --------------------------------------------------
    // Read current memory
    // --------------------------------------------------

    static bool getMemoryInfo(
        size_t& workingSet,
        size_t& privateMemory)
    {
        PROCESS_MEMORY_COUNTERS_EX counters;
        ZeroMemory(&counters, sizeof(counters));

        counters.cb = sizeof(counters);

        if (!GetProcessMemoryInfo(
                GetCurrentProcess(),
                reinterpret_cast<PROCESS_MEMORY_COUNTERS*>(&counters),
                sizeof(counters)))
        {
            return false;
        }

        workingSet =
            static_cast<size_t>(counters.WorkingSetSize);

        privateMemory =
            static_cast<size_t>(counters.PrivateUsage);

        return true;
    }


public:

    // --------------------------------------------------
    // Constructor
    // --------------------------------------------------

    PeakMemoryMonitor()
        : monitorThread(NULL),
          stopEvent(NULL),
          baselineWorkingSet(0),
          baselinePrivate(0),
          peakWorkingSet(0),
          peakPrivate(0)
    {
        if (!getMemoryInfo(
                baselineWorkingSet,
                baselinePrivate))
        {
            throw runtime_error(
                "Could not read baseline memory");
        }

        peakWorkingSet = baselineWorkingSet;
        peakPrivate = baselinePrivate;

        stopEvent = CreateEvent(
            NULL,
            TRUE,
            FALSE,
            NULL
        );

        if (stopEvent == NULL)
        {
            throw runtime_error(
                "Could not create memory monitor event");
        }

        data.stopEvent = stopEvent;

        data.peakWorkingSet = peakWorkingSet;
        data.peakPrivate = peakPrivate;

        monitorThread = CreateThread(
            NULL,
            0,
            monitorMemory,
            &data,
            0,
            NULL
        );

        if (monitorThread == NULL)
        {
            CloseHandle(stopEvent);
            stopEvent = NULL;

            throw runtime_error(
                "Could not start memory monitor thread");
        }
    }


    // --------------------------------------------------
    // Stop monitoring
    // --------------------------------------------------

    void stop()
    {
        if (monitorThread == NULL)
        {
            return;
        }

        // Ask the monitoring thread to stop.
        SetEvent(stopEvent);

        // Wait until the thread has completely finished.
        WaitForSingleObject(
            monitorThread,
            INFINITE
        );

        // The thread no longer accesses these values.
        peakWorkingSet = data.peakWorkingSet;
        peakPrivate = data.peakPrivate;

        // Release Windows handles.
        CloseHandle(monitorThread);
        CloseHandle(stopEvent);

        monitorThread = NULL;
        stopEvent = NULL;
    }


    // --------------------------------------------------
    // Destructor
    // --------------------------------------------------

    ~PeakMemoryMonitor()
    {
        stop();
    }


    // --------------------------------------------------
    // Memory getters
    // --------------------------------------------------

    size_t getBaselineBytes() const
    {
        return baselineWorkingSet;
    }

    size_t getPeakBytes() const
    {
        return peakWorkingSet;
    }

    size_t getAdditionalPeakBytes() const
    {
        return peakWorkingSet > baselineWorkingSet
            ? peakWorkingSet - baselineWorkingSet
            : 0;
    }

    size_t getBaselinePrivateBytes() const
    {
        return baselinePrivate;
    }

    size_t getPeakPrivateBytes() const
    {
        return peakPrivate;
    }

    size_t getAdditionalPrivateBytes() const
    {
        return peakPrivate > baselinePrivate
            ? peakPrivate - baselinePrivate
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
// Normal benchmark:
// Fractional and Dynamic Programming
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
    {
        throw invalid_argument(
            "Invalid benchmark configuration");
    }

    if (!output.is_open())
    {
        throw runtime_error("Output file is not open");
    }

    for (const Instance& instance : instances)
    {
        double totalTime = 0.0;

        Result result{};

        // Start memory monitoring for this instance.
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
                chrono::duration<double, micro>(
                    end - start
                ).count();

            totalTime += elapsed / BATCH_SIZE;
        }

        double averageTime =
            totalTime / repetitions;

        // Stop memory monitoring.
        memoryMonitor.stop();

        double baselineMB =
            bytesToMB(memoryMonitor.getBaselineBytes());

        double peakMB =
            bytesToMB(memoryMonitor.getPeakBytes());

        double additionalPeakMB =
            bytesToMB(memoryMonitor.getAdditionalPeakBytes());

        double baselinePrivateMB =
            bytesToMB(memoryMonitor.getBaselinePrivateBytes());

        double peakPrivateMB =
            bytesToMB(memoryMonitor.getPeakPrivateBytes());

        double additionalPrivateMB =
            bytesToMB(memoryMonitor.getAdditionalPrivateBytes());

        // Write CSV result.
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
               << baselinePrivateMB << ","
               << peakPrivateMB << ","
               << additionalPrivateMB << ","
               << "COMPLETED,"
               << result.totalValue << ","
               << result.totalWeight << "\n";

        output.flush();
    }
}


// --------------------------------------------------
// Exhaustive benchmark:
// Recursive DFS, Iterative DFS, BFS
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
    {
        throw invalid_argument(
            "Invalid benchmark configuration");
    }

    if (!output.is_open())
    {
        throw runtime_error("Output file is not open");
    }

    for (const Instance& instance : instances)
    {
        double totalTime = 0.0;
        double lastElapsed = 0.0;

        bool timedOut = false;

        KnapsackResult result{};

        // Start memory monitoring for this instance.
        PeakMemoryMonitor memoryMonitor;

        for (int r = 0; r < repetitions; r++)
        {
            auto start = chrono::steady_clock::now();

            chrono::steady_clock::time_point deadline =
                timeoutSeconds == 0
                    ? chrono::steady_clock::time_point::max()
                    : start + chrono::duration_cast<
                        chrono::steady_clock::duration>(
                            chrono::duration<double>(
                                timeoutSeconds
                            )
                        );

            result = algorithm(
                instance.items,
                instance.capacity,
                deadline
            );

            auto end = chrono::steady_clock::now();

            lastElapsed =
                chrono::duration<double, micro>(
                    end - start
                ).count();

            totalTime += lastElapsed;

            if (result.timedOut)
            {
                timedOut = true;
                break;
            }
        }

        // Stop memory monitoring.
        memoryMonitor.stop();

        double baselineMB =
            bytesToMB(memoryMonitor.getBaselineBytes());

        double peakMB =
            bytesToMB(memoryMonitor.getPeakBytes());

        double additionalPeakMB =
            bytesToMB(memoryMonitor.getAdditionalPeakBytes());

        double baselinePrivateMB =
            bytesToMB(memoryMonitor.getBaselinePrivateBytes());

        double peakPrivateMB =
            bytesToMB(memoryMonitor.getPeakPrivateBytes());

        double additionalPrivateMB =
            bytesToMB(memoryMonitor.getAdditionalPrivateBytes());

        // Write timeout result.
        if (timedOut)
        {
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
                   << baselinePrivateMB << ","
                   << peakPrivateMB << ","
                   << additionalPrivateMB << ","
                   << "TIMEOUT,,\n";
        }
        else
        {
            double averageTime =
                totalTime / repetitions;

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
                   << baselinePrivateMB << ","
                   << peakPrivateMB << ","
                   << additionalPrivateMB << ","
                   << "COMPLETED,"
                   << result.totalValue << ","
                   << result.totalWeight << "\n";
        }

        output.flush();
    }
}


#endif
