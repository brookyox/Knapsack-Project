#include "../common/structures.hpp"
#include <chrono>
#include <fstream>
#include <iomanip>
#include <iostream>
#include <sstream>
#include <string>
#include <vector>

using namespace std;
using Clock = chrono::steady_clock;

KnapsackResult KnapsackDFSRecursive(int idx, int rem_w, const vector<Item>& items);
KnapsackResult KnapsackDFSIterative(int capacity, const vector<Item>& items);
KnapsackResult KnapsackBFS(int capacity, const vector<Item>& items);

// Fabrique le chemin du fichier CSV pour la taille n (ex: 10 -> 0010).
string makePath(int n) {
    ostringstream oss;
    oss << R"(C:\Users\RYZEN 5\Documents\A&A Project\knapsack_dataset_students\knapsack_n)"
        << setw(4) << setfill('0') << n
        << R"(\items_n)" << setw(4) << setfill('0') << n << ".csv";
    return oss.str();
}

// Lit le fichier CSV et regroupe les lignes qui ont le même id en un seul sac
vector<Instance> loadInstances(const string& path, size_t limit) {
    ifstream file(path);
    vector<Instance> instances;
    if (!file) return instances;

    string line;
    getline(file, line); // saute la première ligne du tritre

    Instance cur;
    int total_w = 0;

    while (getline(file, line) && instances.size() < limit) {
        if (line.empty()) continue;

        stringstream ss(line);
        string id, idx_s, w_s, p_s;
        getline(ss, id, ',');
        getline(ss, idx_s, ',');
        getline(ss, w_s, ',');
        getline(ss, p_s, ',');

        // Quand on arrive a la fin de la ligne 
        if (!cur.items.empty() && id != cur.instance_id) {
            cur.n = static_cast<int>(cur.items.size());
            cur.capacity = max(1, total_w / 2);
            instances.push_back(move(cur));
            cur = Instance{};
            total_w = 0;
            if (instances.size() >= limit) break;
        }

        int w = stoi(w_s);
        cur.instance_id = id;
        cur.items.push_back({stoi(idx_s), w, stoi(p_s)});
        total_w += w;
    }

    // Quand on arrive a la derrniere ligne ou depasse la taille limite 
    if (!cur.items.empty() && instances.size() < limit) {
        cur.n = static_cast<int>(cur.items.size());
        cur.capacity = max(1, total_w / 2);
        instances.push_back(move(cur));
    }

    return instances;
}

// Calcule le nombre de secondes prises par une function 
template <typename Func>
double measureMs(Func&& fn) {
    auto start = Clock::now();
    fn();
    auto end = Clock::now();
    return chrono::duration<double, milli>(end - start).count();
}

int main() {
    const vector<int> sizes = {10, 20, 30, 50, 75, 100, 150, 250, 400, 650, 1000, 1600, 2500, 4000, 10000};
    const int max_n = 25;//Limite de tille pour eviter de prendre des minutes ou heure ou que mon PC plante 
    const size_t instances_per_size = 3;

    for (int n : sizes) {
        auto insts = loadInstances(makePath(n), instances_per_size);
        if (insts.empty()) {
            cout << "n=" << n << " -> missing\n";
            continue;
        }
        if (n > max_n) {
            cout << "n=" << n << " -> skipped\n";
            continue;
        }

        double t_rec = 0.0, t_iter = 0.0, t_bfs = 0.0;
        for (const auto& inst : insts) {
            t_rec  += measureMs([&]() { KnapsackDFSRecursive(0, inst.capacity, inst.items); });
            t_iter += measureMs([&]() { KnapsackDFSIterative(inst.capacity, inst.items); });
            t_bfs  += measureMs([&]() { KnapsackBFS(inst.capacity, inst.items); });
        }

        double count = static_cast<double>(insts.size());
        cout << "n=" << n
             << " | DFS Recursive="  << (t_rec / count)  << " ms"
             << " | DFS Iterative=" << (t_iter / count) << " ms"
             << " | BFS="  << (t_bfs / count)  << " ms\n";
    }

    return 0;
}