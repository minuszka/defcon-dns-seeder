#ifndef DEFCON_SEED_POLICY_H
#define DEFCON_SEED_POLICY_H

#include <array>
#include <atomic>
#include <climits>
#include <cstdlib>
#include <string>

using ClientVersion = std::array<int, 3>;

inline bool ParseNumber(const std::string& text, int& result) {
  if (text.empty()) return false;
  int value = 0;
  for (const char c : text) {
    if (c < '0' || c > '9' || value > (INT_MAX - (c - '0')) / 10) return false;
    value = value * 10 + (c - '0');
  }
  result = value;
  return true;
}

inline bool ParseVersion(const std::string& text, ClientVersion& version) {
  size_t start = 0;
  for (size_t i = 0; i + 1 < version.size(); ++i) {
    const size_t end = text.find('.', start);
    if (end == std::string::npos || !ParseNumber(text.substr(start, end - start), version[i])) return false;
    start = end + 1;
  }
  return ParseNumber(text.substr(start), version.back());
}

// Core's FormatSubVersion adds an optional parenthesized -uacomment.
inline bool ParseDefconAgent(const std::string& agent, ClientVersion& version) {
  const std::string prefix = "/DeFCoN:";
  if (agent.compare(0, prefix.size(), prefix) != 0 || agent.back() != '/') return false;
  const size_t end = agent.find_first_of("(/", prefix.size());
  if (end == std::string::npos) return false;
  if (agent[end] == '(') {
    if (agent[agent.size() - 2] != ')' ||
        agent.find_first_of("()/\r\n\"", end + 1) != agent.size() - 2) return false;
  } else if (end != agent.size() - 1) {
    return false;
  }
  return ParseVersion(agent.substr(prefix.size(), end - prefix.size()), version);
}

struct SeedPolicy {
  int minProtocol = 0;
  ClientVersion minClient{};
  bool checkClient = false;
  int minHeight = 0;
  int maxDistance = 5;

  bool AcceptsVersion(int protocol, const std::string& agent) const {
    if (protocol < minProtocol) return false;
    ClientVersion version;
    return !checkClient || (ParseDefconAgent(agent, version) && version >= minClient);
  }

  bool AcceptsHeight(int height, int reference) const {
    return height >= minHeight &&
           (reference < 0 || std::abs(static_cast<long long>(height) - reference) <= maxDistance);
  }
};

extern SeedPolicy seedPolicy;
extern std::atomic<int> explorerHeight; // -1 when no explorer supplied a usable height
extern int nDefaultBlockHeight;

#endif
