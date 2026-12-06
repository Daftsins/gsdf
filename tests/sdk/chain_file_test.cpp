// The .gsdf chain file (<gsdf/chain_file.h>): GSDF Test's chain and an awkward one read -> write -> read bit-exact,
// comments gone after the write; every refusal on its own planted file with its line and name; a failed write leaves
// the old file byte-identical.
#include <gsdf/chain_file.h>

#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <string>
#include <vector>

#include <sys/stat.h>
#include <unistd.h>

static int failures = 0;
#define CHECK(c) do { if (!(c)) { std::printf("FAIL line %d: %s\n", __LINE__, #c); ++failures; } } while (0)

namespace {

bool has(const std::string& s, const char* part) { return s.find(part) != std::string::npos; }

bool sameChain(const std::vector<gsdf::ChainBlock>& a, const std::vector<gsdf::ChainBlock>& b) {
  if (a.size() != b.size()) return false;
  for (size_t i = 0; i < a.size(); ++i) {
    if (a[i].id != b[i].id || a[i].block != b[i].block || a[i].settings.size() != b[i].settings.size()) return false;
    // Bit for bit, not ==: a -0 for a 0 or a value one ulp away is a different file.
    if (!a[i].settings.empty() &&
        std::memcmp(a[i].settings.data(), b[i].settings.data(), a[i].settings.size() * sizeof(float)) != 0)
      return false;
    if (!sameChain(a[i].wet, b[i].wet)) return false;
  }
  return true;
}

std::string readAll(const std::string& path) {
  std::string out;
  std::FILE* f = std::fopen(path.c_str(), "rb");
  if (!f) return out;
  char buf[4096];
  size_t n;
  while ((n = std::fread(buf, 1, sizeof(buf), f)) > 0) out.append(buf, n);
  std::fclose(f);
  return out;
}

// read -> write -> read: equal chains, every value bit for bit, the written text free of comments and read back to
// the same text again.
void roundTrip(const char* name, const std::string& text, const std::vector<const gsdf::BlockType*>& list) {
  const gsdf::ChainRead first = gsdf::readChain(text, list);
  if (!first.ok) std::printf("FAIL %s: %s\n", name, first.error.c_str());
  CHECK(first.ok);
  const std::string written = gsdf::chainText(first.file, list);
  const gsdf::ChainRead second = gsdf::readChain(written, list);
  if (!second.ok) std::printf("FAIL %s written back: %s\n%s", name, second.error.c_str(), written.c_str());
  CHECK(second.ok);
  CHECK(sameChain(first.file.chain, second.file.chain));
  CHECK(second.file.format == 1);
  CHECK(!has(written, "//") && !has(written, "/*"));
  CHECK(gsdf::chainText(second.file, list) == written);
  CHECK(!written.empty() && written.back() == '\n');
  std::printf("  %s round trip:\n%s", name, written.c_str());
}

// A planted file is refused on `line` with every `part` in its words.
void refused(const char* name, const std::string& text, int line, std::vector<const char*> parts,
             const std::vector<const gsdf::BlockType*>& list) {
  const gsdf::ChainRead r = gsdf::readChain(text, list);
  std::printf("  planted %s: %s\n", name, r.error.c_str());
  bool ok = !r.ok && r.line == line && has(r.error, ("line " + std::to_string(line) + ": ").c_str());
  for (const char* p : parts) ok = ok && has(r.error, p);
  if (!ok) std::printf("FAIL planted %s: wanted line %d naming the problem, got ok=%d line %d \"%s\"\n", name, line,
                       (int) r.ok, r.line, r.error.c_str());
  CHECK(ok);
}

}  // namespace

int main() {
  const std::vector<const gsdf::BlockType*> list = gsdf::blockList();

  // GSDF Test's chain: a parallel at mix 0 holding the saturator at drive 2, the gain at 0 dB, the ducker at
  // 0 % / 5 ms / 120 ms (tests/plugins/test/plugin.cpp: its control defaults and fixed attack and release).
  const std::string test =
      "// GSDF Test, as a chain\n"
      "{\n"
      "  \"format\": 1,\n"
      "  \"chain\": [\n"
      "    {\"id\": \"mix\", \"block\": \"parallel\", \"settings\": {\"mix\": 0},  /* the dry/wet */\n"
      "     \"wet\": [{\"id\": \"drive\", \"block\": \"tanh_saturator\", \"settings\": {\"drive\": 2}}]},\n"
      "    {\"id\": \"out\", \"block\": \"gain\", \"settings\": {\"gain\": 0}},\n"
      "    {\"id\": \"duck\", \"block\": \"ducker\", \"settings\": {\"amount\": 0, \"attack\": 5, \"release\": 120}}\n"
      "  ]\n"
      "}\n";
  roundTrip("GSDF Test", test, list);
  {
    const gsdf::ChainRead r = gsdf::readChain(test, list);
    CHECK(r.ok && r.file.chain.size() == 3 && r.file.chain[0].wet.size() == 1);
    if (r.ok && r.file.chain.size() == 3) {
      CHECK(r.file.chain[2].settings == std::vector<float>({0.0f, 5.0f, 120.0f}));
      CHECK(r.file.chain[0].wet[0].block == "tanh_saturator" && r.file.chain[0].wet[0].settings[0] == 2.0f);
    }
  }

  // An awkward one: values with no short decimal, a nested parallel, a missing setting (its row's default), an
  // empty wet chain, keys in another order.
  const std::string awkward =
      "{\"chain\": [\n"
      "  {\"block\": \"gain\", \"id\": \"a\", \"settings\": {\"gain\": 0.1}},\n"
      "  {\"id\": \"p1\", \"block\": \"parallel\", \"settings\": {\"mix\": 99.99999}, \"wet\": [\n"
      "    {\"id\": \"sat\", \"block\": \"tanh_saturator\", \"settings\": {\"drive\": 1.001}},\n"
      "    {\"id\": \"p2\", \"block\": \"parallel\", \"settings\": {\"mix\": 1.0e-3}, \"wet\": [\n"
      "      {\"id\": \"inner\", \"block\": \"ducker\", \"settings\": {\"release\": 999.99994}}]},\n"
      "    {\"id\": \"empty\", \"block\": \"parallel\", \"wet\": []}]},\n"
      "  {\"id\": \"last\", \"block\": \"gain\", \"settings\": {\"gain\": -59.999996}}\n"
      "], \"format\": 1}\n";
  roundTrip("awkward", awkward, list);
  {
    const gsdf::ChainRead r = gsdf::readChain(awkward, list);
    CHECK(r.ok);
    if (r.ok) {
      const float a = 0.1f, m = 99.99999f, e = 1.0e-3f;
      CHECK(std::memcmp(&r.file.chain[0].settings[0], &a, sizeof a) == 0);
      CHECK(std::memcmp(&r.file.chain[1].settings[0], &m, sizeof m) == 0);
      CHECK(std::memcmp(&r.file.chain[1].wet[1].settings[0], &e, sizeof e) == 0);
      // The missing ducker settings take the rows' defaults (amount 60, attack 5).
      CHECK(r.file.chain[1].wet[1].wet[0].settings[0] == 60.0f && r.file.chain[1].wet[1].wet[0].settings[1] == 5.0f);
    }
  }
  // Every float the shortest-text writer could meet near the awkward ones survives too: a sweep of neighbours.
  {
    gsdf::ChainFile f;
    int bad = 0;
    for (float start : {0.1f, 1.0e-3f, 99.99999f, 19.999998f}) {
      float v = start;
      for (int k = 0; k < 2000; ++k) {
        f.chain.assign(1, gsdf::ChainBlock{"g", "parallel", {v}, {}});
        const gsdf::ChainRead r = gsdf::readChain(gsdf::chainText(f, list), list);
        if (!r.ok || std::memcmp(&r.file.chain[0].settings[0], &v, sizeof v) != 0) ++bad;
        v = std::nextafter(v, 200.0f);
        if (v > 100.0f) break;
      }
    }
    if (bad) std::printf("FAIL %d neighbouring floats did not survive the round trip\n", bad);
    CHECK(bad == 0);
  }

  // Each refusal on its own planted file: the line and what broke.
  refused("bad JSON", "{\n  \"format\": 1,\n  \"chain\": [,]\n}\n", 3, {"expected a value"}, list);
  refused("no format", "{\n  \"chain\": []\n}\n", 1, {"no \"format\""}, list);
  refused("newer format", "{\n  \"chain\": [],\n  \"format\": 2\n}\n", 3,
          {"format 2 is newer than this Bench reads (1)"}, list);
  refused("unknown block", "{\"format\": 1, \"chain\": [\n  {\"id\": \"x\", \"block\": \"gain\"},\n"
          "  {\"id\": \"y\", \"block\": \"reverb\"}\n]}\n", 3,
          {"block \"reverb\" is not in this Bench's block list"}, list);
  refused("setting its type lacks", "{\"format\": 1, \"chain\": [\n  {\"id\": \"g\", \"block\": \"gain\",\n"
          "   \"settings\": {\n     \"drive\": 3}}]}\n", 4, {"\"gain\" has no setting \"drive\""}, list);
  refused("value outside its range", "{\"format\": 1, \"chain\": [\n  {\"id\": \"s\", \"block\": \"tanh_saturator\",\n"
          "   \"settings\": {\"drive\": 25}}]}\n", 3, {"\"drive\"", "is 25", "1..20"}, list);
  refused("id used twice", "{\"format\": 1, \"chain\": [\n  {\"id\": \"p\", \"block\": \"parallel\", \"wet\": [\n"
          "    {\"id\": \"g\", \"block\": \"gain\"}]},\n  {\"id\": \"g\", \"block\": \"gain\"}]}\n", 4,
          {"\"g\" is used twice", "first on line 3"}, list);
  refused("wet on a block that holds none", "{\"format\": 1, \"chain\": [\n  {\"id\": \"g\", \"block\": \"gain\",\n"
          "   \"wet\": []}]}\n", 3, {"\"g\"", "holds no wet chain"}, list);
  refused("chain not an array", "{\"format\": 1,\n \"chain\": {}}\n", 2, {"\"chain\" must be a [ ]"}, list);
  refused("unknown key", "{\"format\": 1, \"chain\": [\n  {\"id\": \"g\", \"block\": \"gain\",\n"
          "   \"notes\": \"loud\"}]}\n", 3, {"unknown key \"notes\""}, list);
  refused("unknown top key", "{\"format\": 1,\n \"controls\": [],\n \"chain\": []}\n", 2,
          {"unknown key \"controls\""}, list);

  // A write that fails leaves the old file byte-identical.
  const char* tmp = std::getenv("TMPDIR");
  std::string dirTemplate = std::string(tmp && tmp[0] ? tmp : "/tmp") + "/gsdf_chain_file_XXXXXX";
  const char* dir = mkdtemp(&dirTemplate[0]);
  CHECK(dir != nullptr);
  if (dir) {
    const std::string old = std::string(dir) + "/old.gsdf";
    const gsdf::ChainRead r = gsdf::readChain(test, list);
    std::string why;
    CHECK(gsdf::writeChainFile(old, r.file, list, &why));
    const std::string before = readAll(old);
    CHECK(before == gsdf::chainText(r.file, list));
    const gsdf::ChainRead back = gsdf::readChainFile(old, list);
    CHECK(back.ok && sameChain(back.file.chain, r.file.chain));

    // Onto a path that is a folder: refused, the folder still a folder, the old file untouched.
    const std::string folder = std::string(dir) + "/folder.gsdf";
    CHECK(mkdir(folder.c_str(), 0755) == 0);
    gsdf::ChainRead other = gsdf::readChain(awkward, list);
    why.clear();
    const bool wrote = gsdf::writeChainFile(folder, other.file, list, &why);
    std::printf("  write onto a folder: %s (%s)\n", wrote ? "written" : "refused", why.c_str());
    CHECK(!wrote);
    struct stat st {};
    CHECK(stat(folder.c_str(), &st) == 0 && S_ISDIR(st.st_mode));
    // Under the old file as if it were a folder: refused, the old file byte-identical.
    why.clear();
    CHECK(!gsdf::writeChainFile(old + "/inside.gsdf", other.file, list, &why));
    CHECK(readAll(old) == before);
    // Reading a folder is refused with line 0.
    const gsdf::ChainRead fromFolder = gsdf::readChainFile(folder, list);
    std::printf("  read a folder: %s\n", fromFolder.error.c_str());
    CHECK(!fromFolder.ok && fromFolder.line == 0 && has(fromFolder.error, "folder"));
    // A chain the format cannot hold is refused before anything is written.
    gsdf::ChainFile broken = r.file;
    broken.chain[1].settings[0] = 40.0f;  // gain row tops out at 12 dB
    why.clear();
    CHECK(!gsdf::writeChainFile(old, broken, list, &why) && has(why, "outside its range"));
    CHECK(readAll(old) == before);
    std::remove(old.c_str());
    rmdir(folder.c_str());
    rmdir(dir);
  }

  if (failures) {
    std::printf("chain_file: %d FAILED\n", failures);
    return 1;
  }
  std::printf("chain_file: all passed\n");
  return 0;
}
