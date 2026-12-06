// The block list (<gsdf/blocks.h>): the four SDK blocks with their rows, a good list judged good, three planted bad
// lists each refused by name, a type registered from a static initialiser listed after the four, and every type's
// runtime instance running.
#include <gsdf/blocks.h>

#include <cmath>
#include <cstdio>
#include <cstring>
#include <string>
#include <vector>

static int failures = 0;
#define CHECK(c) do { if (!(c)) { std::printf("FAIL line %d: %s\n", __LINE__, #c); ++failures; } } while (0)

namespace {

// A type from outside the SDK, registered the way a private core registers its blocks: from a static initialiser.
const gsdf::ParamInfo kExtraRows[] = {{"level", "Level", "dB", -60.0f, 12.0f, 0.0f}};
std::unique_ptr<gsdf::BlockRuntime> makeExtra() { return gsdf::detail::blockTypeOf<gsdf::blocks::Gain>().create(); }
const gsdf::BlockType kExtra[] = {{"test_extra", "Test Extra", kExtraRows, 1, false, false, &makeExtra}};
const bool kRegistered = gsdf::registerBlocks(kExtra, 1);

bool has(const std::string& s, const char* part) { return s.find(part) != std::string::npos; }

void expectRow(const gsdf::BlockType* t, int i, const char* id, float lo, float hi, float def) {
  CHECK(i < t->numSettings);
  if (i >= t->numSettings) return;
  const gsdf::ParamInfo& r = t->settings[i];
  if (std::strcmp(r.id, id) != 0 || r.minValue != lo || r.maxValue != hi || r.defaultValue != def) {
    std::printf("FAIL block %s row %d: %s %g..%g def %g, wanted %s %g..%g def %g\n", t->id, i, r.id, r.minValue,
                r.maxValue, r.defaultValue, id, lo, hi, def);
    ++failures;
  }
}

}  // namespace

int main() {
  const std::vector<const gsdf::BlockType*> list = gsdf::blockList();
  CHECK(kRegistered);

  // The four SDK blocks first, in order, with their rows; the registered one after them.
  CHECK(list.size() == 5);
  if (list.size() < 5) return 1;
  const char* ids[] = {"gain", "tanh_saturator", "ducker", "parallel", "test_extra"};
  for (int i = 0; i < 5; ++i) CHECK(std::strcmp(list[(size_t) i]->id, ids[i]) == 0);
  expectRow(list[0], 0, "gain", -60.0f, 12.0f, 0.0f);
  expectRow(list[1], 0, "drive", 1.0f, 20.0f, 2.0f);
  expectRow(list[2], 0, "amount", 0.0f, 100.0f, 60.0f);
  expectRow(list[2], 1, "attack", 0.1f, 100.0f, 5.0f);
  expectRow(list[2], 2, "release", 10.0f, 1000.0f, 120.0f);
  expectRow(list[3], 0, "mix", 0.0f, 100.0f, 0.0f);
  CHECK(list[2]->keyed && !list[0]->keyed && !list[1]->keyed && !list[3]->keyed);
  CHECK(list[3]->holdsWetChain && !list[0]->holdsWetChain && !list[1]->holdsWetChain && !list[2]->holdsWetChain);

  // The real list is good.
  const std::string good = gsdf::blockListProblem(list);
  if (!good.empty()) std::printf("FAIL the block list: %s\n", good.c_str());
  CHECK(good.empty());

  // Planted: a block id twice.
  {
    const gsdf::BlockType again[] = {{"ducker", "Another Ducker", kExtraRows, 1, false, false, &makeExtra}};
    std::vector<const gsdf::BlockType*> bad = list;
    bad.push_back(&again[0]);
    const std::string why = gsdf::blockListProblem(bad);
    std::printf("  planted duplicate block id: %s\n", why.c_str());
    CHECK(has(why, "\"ducker\"") && has(why, "twice"));
  }
  // Planted: a setting id twice in one block.
  {
    const gsdf::ParamInfo rows[] = {{"amount", "Amount", "%", 0.0f, 100.0f, 50.0f},
                                    {"amount", "Amount Again", "%", 0.0f, 100.0f, 50.0f}};
    const gsdf::BlockType t[] = {{"twice_rows", "Twice Rows", rows, 2, false, false, &makeExtra}};
    std::vector<const gsdf::BlockType*> bad = list;
    bad.push_back(&t[0]);
    const std::string why = gsdf::blockListProblem(bad);
    std::printf("  planted duplicate setting id: %s\n", why.c_str());
    CHECK(has(why, "\"twice_rows\"") && has(why, "\"amount\"") && has(why, "twice"));
  }
  // Planted: a row with its minimum above its maximum.
  {
    const gsdf::ParamInfo rows[] = {{"ok", "Ok", "", 0.0f, 1.0f, 0.5f}, {"upside", "Upside", "Hz", 500.0f, 20.0f, 100.0f}};
    const gsdf::BlockType t[] = {{"bad_range", "Bad Range", rows, 2, false, false, &makeExtra}};
    std::vector<const gsdf::BlockType*> bad = list;
    bad.push_back(&t[0]);
    const std::string why = gsdf::blockListProblem(bad);
    std::printf("  planted min above max: %s\n", why.c_str());
    CHECK(has(why, "\"bad_range\"") && has(why, "\"upside\"") && has(why, "minimum"));
  }

  // Every type makes a runtime that prepares at its defaults and processes a block; only the parallel hands out
  // a wet block.
  gsdf::ProcessSpec spec;
  spec.sampleRate = 48000.0;
  spec.maximumBlockSize = 64;
  spec.numChannels = 2;
  for (const gsdf::BlockType* t : list) {
    std::unique_ptr<gsdf::BlockRuntime> b = t->create();
    CHECK(b != nullptr);
    if (!b) continue;
    CHECK(&b->type() == t || std::strcmp(t->id, "test_extra") == 0);
    std::vector<float> start;
    for (int s = 0; s < t->numSettings; ++s) start.push_back(t->settings[s].defaultValue);
    b->prepare(spec, start.data(), 0);
    std::vector<float> l(100, 0.25f), r(100, 0.25f), kl(100, 0.0f), kr(100, 0.0f);
    float* ch[2] = {l.data(), r.data()};
    float* kc[2] = {kl.data(), kr.data()};
    gsdf::AudioBlock<float> io(ch, 2, 100);
    const gsdf::AudioBlock<float> key(kc, 2, 100);
    b->set(start.data());
    b->process(io, gsdf::BlockIo{t->keyed ? &key : nullptr, false});
    bool finite = true;
    for (float v : l) finite = finite && std::isfinite(v);
    CHECK(finite);
    CHECK((b->beginWet(io) != nullptr) == t->holdsWetChain);
  }

  std::printf(failures ? "block_list: %d FAILED\n" : "block_list: all passed\n", failures);
  return failures ? 1 : 0;
}
