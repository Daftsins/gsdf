// The Bench extras hook (<gsdf/bench_extras.h>): none registered gives null; one registered is returned; a second is
// refused and the first kept.
#include <gsdf/bench_extras.h>

#include <cstdio>

static int failures = 0;
#define CHECK(c) do { if (!(c)) { std::printf("FAIL line %d: %s\n", __LINE__, #c); ++failures; } } while (0)

namespace {

struct Extras final : gsdf::BenchExtras {
  explicit Extras(float h) : height(h) {}
  float preferredHeight() const override { return height; }
  void attach(gsdf::gfx::Widget&, const gsdf::BenchView& v) override { seen = v; }
  void update(const gsdf::BenchView& v) override { seen = v; }
  void detach() override {}
  float height;
  gsdf::BenchView seen;
};

}  // namespace

int main() {
  CHECK(gsdf::benchExtras() == nullptr);
  static Extras first(120.0f), second(80.0f);
  CHECK(gsdf::registerBenchExtras(first));
  CHECK(gsdf::benchExtras() == &first);
  CHECK(!gsdf::registerBenchExtras(second));
  CHECK(gsdf::benchExtras() == &first);
  CHECK(gsdf::benchExtras()->preferredHeight() == 120.0f);
  gsdf::benchExtras()->update(gsdf::BenchView{"a.gsdf", "a.extras.json", "duck"});
  CHECK(first.seen.selectedBlockId == "duck" && second.seen.chainPath.empty());

  if (failures) {
    std::printf("bench_extras: %d FAILED\n", failures);
    return 1;
  }
  std::printf("bench_extras: all passed\n");
  return 0;
}
