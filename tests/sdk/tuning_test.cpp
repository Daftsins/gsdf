// gsdf::TuningLive (tuning.h, the dev form): the file's values play from the first block; a refused file keeps
// the previous values and names its line and value; a change reaches an audio-thread stand-in in under 500 ms
// (REQ-58), gliding without overshoot and landing exactly; the audio side allocates nothing; every snapshot is
// freed exactly once. Plain main, exit 0 = pass. Run by tests/test_sdk.sh.
#include <atomic>
#include <chrono>
#include <cstdio>
#include <cstdlib>
#include <cmath>
#include <filesystem>
#include <functional>
#include <fstream>
#include <new>
#include <string>
#include <thread>
#include <vector>

// Snapshot construction/destruction counts (tuning.h's test hook).
static std::atomic<long> g_snapMade{0}, g_snapFreed{0};
static void snapHook(int d) { (d > 0 ? g_snapMade : g_snapFreed).fetch_add(1); }
#define GSDF_TUNING_SNAPSHOT_HOOK(d) snapHook(d)

#include <gsdf/testing/scratch_dir.h>
#include <gsdf/tuning.h>

// Counts operator new on the one thread that arms it: the audio stand-in, around each call it makes.
static thread_local bool t_armed = false;
static std::atomic<long> g_audioAllocs{0};
void* operator new(std::size_t n) {
  if (t_armed) g_audioAllocs.fetch_add(1, std::memory_order_relaxed);
  if (void* p = std::malloc(n ? n : 1)) return p;
  throw std::bad_alloc();
}
void operator delete(void* p) noexcept { std::free(p); }
void operator delete(void* p, std::size_t) noexcept { std::free(p); }

namespace fs = std::filesystem;
using Clock = std::chrono::steady_clock;

static int g_failed = 0;
static void check(bool ok, const std::string& what) {
  std::printf("%s %s\n", ok ? "  ok  " : "  FAIL", what.c_str());
  if (!ok) ++g_failed;
}

static const gsdf::TuningValue kTuning[] = {
    {"drive_db", 6.0f, 0.0f, 24.0f, "dB"},
    {"release_ms", 120.0f, 10.0f, 1000.0f, "ms"},
    {"tilt", 0.0f, -1.0f, 1.0f, ""},
};
using Live = gsdf::TuningLive<3>;

// What a tool does: a temp file in the same folder, then a rename.
static void writeFile(const fs::path& p, const std::string& text) {
  const fs::path tmp = p.string() + ".w";
  { std::ofstream(tmp, std::ios::binary) << text; }
  fs::rename(tmp, p);
}
static std::string readAll(const fs::path& p) {
  std::ifstream f(p, std::ios::binary);
  return std::string((std::istreambuf_iterator<char>(f)), std::istreambuf_iterator<char>());
}
static bool waitFor(const std::function<bool()>& pred, int ms = 3000) {
  const auto end = Clock::now() + std::chrono::milliseconds(ms);
  while (Clock::now() < end) {
    if (pred()) return true;
    std::this_thread::sleep_for(std::chrono::milliseconds(5));
  }
  return pred();
}
static bool starts(const std::string& s, const char* p) { return s.rfind(p, 0) == 0; }
static bool has(const std::string& s, const std::string& p) { return s.find(p) != std::string::npos; }

// A folder whose name has a space, as a user's does.
static fs::path folder(const char* name) {
  const fs::path d = gsdf::testing::makeScratchDir("gsdf tuning ") / name;
  fs::create_directories(d);
  return d;
}

int main() {
  // 1. No file: every value is its default.
  {
    const fs::path d = folder("one");
    const std::string path = (d / "values.json").string();
    Live t(kTuning, path.c_str());
    t.prepare(48000.0);
    check(t[0] == 6.0f && t[1] == 120.0f && t[2] == 0.0f, "1 no file: every value is its default");
    const std::string s = t.status();
    check(starts(s, "no file ") && has(s, "defaults playing"), "1 status() says no file, defaults playing: " + s);
    const std::string f = readAll(d / "status.txt");
    check(starts(f, "gsdf-tuning-reader/1\nno file ") && has(f, "defaults playing"), "1 the status file says so too");
  }

  // 2. A file at construction plays from the first call, snapped.
  {
    const fs::path d = folder("two");
    const fs::path file = d / "values.json";
    writeFile(file, "{ \"release_ms\": 300 }");
    Live t(kTuning, file.string().c_str());
    check(t[1] == 300.0f && t[0] == 6.0f && t[2] == 0.0f, "2 file at construction: 300 at once, others default");
    t.prepare(48000.0);
    t.advance(64);
    check(t[1] == 300.0f, "2 and it stays 300 after prepare and a block");
    const std::string s = t.status();
    check(starts(s, "loaded ") && s.size() > 7 + 16 && s[7 + 16] == ' ', "2 status: loaded <16-digit hash> <time>: " + s);
  }

  // 3. Refusals keep the previous values and name the line and value.
  {
    const fs::path d = folder("three");
    const fs::path file = d / "values.json";
    const std::string good = "{\n  \"drive_db\": 3,\n  \"release_ms\": 200,\n  \"tilt\": 0.5\n}\n";
    writeFile(file, good);
    Live t(kTuning, file.string().c_str());
    t.prepare(48000.0);
    struct Case { const char* what; std::string text; std::vector<std::string> mustHave; };
    const Case cases[] = {
        {"a broken file", "{ \"release_ms\": 300,, }", {"line 1"}},
        {"an unknown name", "{\n  \"drive_db\": 3,\n  \"relase_ms\": 300\n}\n", {"line 3", "relase_ms"}},
        {"a value out of range", "{\n  \"release_ms\": 5000\n}\n", {"line 2", "release_ms", "5000", "10 to 1000 ms"}},
        {"a non-number", "{\n  \"drive_db\": 3,\n  \"tilt\": \"x\"\n}\n", {"line 3", "tilt"}},
        {"a duplicate key", "{\n  \"tilt\": 0.1,\n  \"tilt\": 0.2\n}\n", {"line 3", "tilt"}},
        {"a file that is not an object", "[1, 2]", {"line 1"}},
    };
    for (const Case& c : cases) {
      writeFile(file, c.text);
      const bool refused = waitFor([&] { return starts(t.status(), "refused "); });
      const std::string s = t.status();
      bool named = refused;
      for (const auto& m : c.mustHave) named = named && has(s, m);
      check(named, std::string("3 ") + c.what + " is refused, naming it: " + s);
      for (int i = 0; i < 100; ++i) t.advance(512);
      check(t[0] == 3.0f && t[1] == 200.0f && t[2] == 0.5f, std::string("3 ") + c.what + ": the previous values keep playing");
      check(has(readAll(d / "status.txt"), "still playing the previous values"), std::string("3 ") + c.what + ": the status file says so");
      writeFile(file, good);  // back to a good file: the status leaves "refused"
      waitFor([&] { return starts(t.status(), "loaded "); });
    }
    float keep[3] = {1.0f, 2.0f, 3.0f};
    std::string err;
    check(!gsdf::readTuningText("{\"drive_db\": 1, \"tilt\": 9}", kTuning, 3, keep, &err) && keep[0] == 1.0f &&
              keep[1] == 2.0f && keep[2] == 3.0f && has(err, "tilt") && has(err, "-1 to 1"),
          "3 readTuningText leaves out untouched on a refusal: " + err);
    // A row's own end, written as a decimal the float cannot hold exactly, is inside the range (0.1f is above the
    // double 0.1): the ends of GSDF Test's attack row are 0.1 and 100.
    static const gsdf::TuningValue ends[] = {{"attack_ms", 5.0f, 0.1f, 100.0f, "ms"}, {"gain", 0.0f, -0.3f, 0.7f, ""}};
    float got[2] = {5.0f, 0.0f};
    check(gsdf::readTuningText("{\"attack_ms\": 0.1, \"gain\": 0.7}", ends, 2, got, &err) && got[0] == 0.1f && got[1] == 0.7f,
          "3 a row's own end, written as a decimal, is accepted: " + err);
    check(gsdf::readTuningText("{\"attack_ms\": 100, \"gain\": -0.3}", ends, 2, got, &err) && got[0] == 100.0f && got[1] == -0.3f,
          "3 the other ends are accepted: " + err);
    check(!gsdf::readTuningText("{\"attack_ms\": 0.09}", ends, 2, got, &err) && has(err, "attack_ms"), "3 a value below the row is still refused: " + err);
  }

  // 4. A live change: latency under 500 ms, a monotonic glide, landing exactly.
  {
    const fs::path d = folder("four");
    const fs::path file = d / "values.json";
    writeFile(file, "{ \"release_ms\": 120 }");
    Live t(kTuning, file.string().c_str());
    struct Sample { Clock::time_point at; float v; };
    std::vector<Sample> seen;
    seen.reserve(4000);
    std::atomic<bool> stop{false}, ready{false};
    std::thread audio([&] {
      t.prepare(48000.0);
      ready = true;
      auto next = Clock::now();
      const auto block = std::chrono::nanoseconds(64LL * 1000000000LL / 48000);
      while (!stop.load()) {
        t.advance(64);
        if (seen.size() < seen.capacity()) seen.push_back({Clock::now(), t[1]});
        next += block;
        std::this_thread::sleep_until(next);
      }
    });
    while (!ready) std::this_thread::sleep_for(std::chrono::milliseconds(1));
    std::this_thread::sleep_for(std::chrono::milliseconds(300));
    const auto t0 = Clock::now();
    writeFile(file, "{ \"release_ms\": 600 }");
    std::this_thread::sleep_for(std::chrono::milliseconds(2000));
    stop = true;
    audio.join();
    // Way-left 95 % of the way from 120 to 600.
    const float reach = 120.0f + 0.95f * 480.0f;  // 576
    double ms = -1;
    for (const auto& s : seen)
      if (s.at >= t0 && s.v >= reach) {
        ms = std::chrono::duration<double, std::milli>(s.at - t0).count();
        break;
      }
    check(ms >= 0 && ms < 500.0, "4 the change reaches 95 % in " + std::to_string(ms) + " ms (< 500)");
    bool mono = true, noOvershoot = true;
    // One block's largest step: (1 - a^64) of the whole 480 distance, a = exp(-1/(0.010 * 48000)).
    const double maxStep = (1.0 - std::exp(-64.0 / (0.010 * 48000.0))) * 480.0 * 1.001;
    for (size_t i = 1; i < seen.size(); ++i) {
      if (seen[i].v < seen[i - 1].v) mono = false;
      if (seen[i].v > 600.0f) noOvershoot = false;
      if (seen[i].v - seen[i - 1].v > maxStep) noOvershoot = false;
    }
    check(mono, "4 the value moves monotonically");
    check(noOvershoot, "4 no overshoot, no jump larger than one block of the one-pole allows");
    check(!seen.empty() && seen.back().v == 600.0f, "4 the glide lands on 600 exactly");
  }

  // 5. The audio side allocates nothing across 20 file changes.
  {
    const fs::path d = folder("five");
    const fs::path file = d / "values.json";
    writeFile(file, "{ \"release_ms\": 100 }");
    Live t(kTuning, file.string().c_str());
    std::atomic<bool> stop{false};
    std::atomic<float> last{0};
    std::thread audio([&] {
      t.prepare(48000.0);
      while (!stop.load()) {
        t_armed = true;
        t.advance(64);
        const float v = t[1];
        t_armed = false;
        last.store(v);
        std::this_thread::sleep_for(std::chrono::microseconds(200));
      }
    });
    for (int i = 0; i < 20; ++i) {
      writeFile(file, "{ \"release_ms\": " + std::to_string(150 + i * 40) + " }");
      std::this_thread::sleep_for(std::chrono::milliseconds(130));
    }
    waitFor([&] { return last.load() == 150.0f + 19 * 40; }, 3000);
    stop = true;
    audio.join();
    check(g_audioAllocs.load() == 0, "5 the audio side allocated " + std::to_string(g_audioAllocs.load()) + " times (0)");
    check(last.load() == 150.0f + 19 * 40, "5 and every change was heard: the last one landed");
  }

  // 6. Every snapshot is freed exactly once.
  {
    const long made0 = g_snapMade.load(), freed0 = g_snapFreed.load();
    for (int withAudio = 0; withAudio < 2; ++withAudio) {
      const fs::path d = folder(withAudio ? "six_audio" : "six_idle");
      const fs::path file = d / "values.json";
      writeFile(file, "{ \"release_ms\": 100 }");
      {
        Live t(kTuning, file.string().c_str());
        std::atomic<bool> stop{false};
        std::thread audio;
        if (withAudio)
          audio = std::thread([&] {
            t.prepare(48000.0);
            while (!stop.load()) {
              t.advance(64);
              std::this_thread::sleep_for(std::chrono::microseconds(300));
            }
          });
        for (int i = 0; i < 200; ++i) {
          writeFile(file, "{ \"release_ms\": " + std::to_string(100 + i) + " }");
          std::this_thread::sleep_for(std::chrono::milliseconds(3));
        }
        std::this_thread::sleep_for(std::chrono::milliseconds(300));
        stop = true;
        if (audio.joinable()) audio.join();
      }
      const long made = g_snapMade.load() - made0, freed = g_snapFreed.load() - freed0;
      check(made > 1 && made == freed,
            std::string("6 ") + (withAudio ? "with" : "without") + " an audio thread: " + std::to_string(made) +
                " snapshots made, " + std::to_string(freed) + " freed");
    }
  }
  return g_failed ? 1 : 0;
}
