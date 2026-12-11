// gsdf::Tuning without GSDF_TUNING_FILE (tuning.h, the release form): the table's own constants. The type is
// TuningConst, usable in a constant expression, holds only the table's address, and prepare/advance change
// nothing. The task's verify also checks that this binary carries no reader tag. Plain main, exit 0 = pass.
#include <cstdio>
#include <type_traits>

#ifdef GSDF_TUNING_FILE
#error "the release test must be built without GSDF_TUNING_FILE"
#endif
#include <gsdf/tuning.h>

static constexpr gsdf::TuningValue kTuning[] = {
    {"drive_db", 6.0f, 0.0f, 24.0f, "dB"},
    {"release_ms", 120.0f, 10.0f, 1000.0f, "ms"},
    {"tilt", 0.0f, -1.0f, 1.0f, ""},
};

static_assert(std::is_same<gsdf::Tuning<3>, gsdf::TuningConst<3>>::value, "a release is the constant");
static_assert(sizeof(gsdf::TuningConst<3>) <= sizeof(const gsdf::TuningValue*), "no state beyond the table");
static constexpr gsdf::TuningConst<3> kConst{kTuning};
static_assert(kConst[1] == 120.0f, "operator[] is a constant expression");
static_assert(kConst[0] == 6.0f && kConst[2] == 0.0f, "every row");

static int g_failed = 0;
static void check(bool ok, const char* what) {
  std::printf("%s %s\n", ok ? "  ok  " : "  FAIL", what);
  if (!ok) ++g_failed;
}

int main() {
  gsdf::Tuning<3> t{kTuning};
  t.prepare(48000.0);
  t.advance(64);
  check(t[0] == 6.0f && t[1] == 120.0f && t[2] == 0.0f, "values equal the table's after prepare and advance");
  for (int i = 0; i < 100; ++i) t.advance(512);
  check(t[0] == 6.0f && t[1] == 120.0f && t[2] == 0.0f, "advance changes nothing");
  return g_failed ? 1 : 0;
}
