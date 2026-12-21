#include "db.h"
#include "explorer.h"

#include <cassert>
#include <iostream>

SeedPolicy seedPolicy;
std::atomic<int> explorerHeight{-1};
int cfg_protocol_version = 70243;
int cfg_wallet_port = 8192;
int cfg_outdated_peer_retry_seconds = 3600;
int cfg_caddr_time_version = 31402;
unsigned char cfg_message_start[4] = {};
bool fDumpAll = false;
std::string sForceIP = "a";

static bool HasDnsResults(CAddrDb& db) {
  bool nets[NET_MAX] = {};
  nets[NET_IPV4] = true;
  std::set<CNetAddr> ips;
  db.GetIPs(ips, NODE_NETWORK, 25, nets);
  return !ips.empty();
}

int main() {
  seedPolicy.minProtocol = 70243;
  seedPolicy.checkClient = true;
  assert(ParseVersion("23.1.1", seedPolicy.minClient));
  seedPolicy.minHeight = 191232;
  seedPolicy.maxDistance = 6;
  assert(!seedPolicy.AcceptsVersion(70242, "/DeFCoN:23.1.1/"));
  for (const char* agent : {"/DeFCoN:23.1.0/", "/DeFCoN:23.0.99/", "/DeFCoN:23.1.0(23.1.1)/",
                            "/Other:23.1.2/", "/DeFCoN:23.1/", "/DeFCoN:23.1.1-rc1/",
                            "/DeFCoN:23.1.1(x)/other/", "/DeFCoN:23.1.2147483648/", ""}) {
    assert(!seedPolicy.AcceptsVersion(70243, agent));
  }
  for (const char* agent : {"/DeFCoN:23.1.1/", "/DeFCoN:23.1.1(my node; mainnet)/",
                            "/DeFCoN:23.1.10/", "/DeFCoN:23.2.0/", "/DeFCoN:24.0.0/"}) {
    assert(seedPolicy.AcceptsVersion(70243, agent));
  }
  assert(!seedPolicy.AcceptsHeight(191231, -1));
  assert(seedPolicy.AcceptsHeight(191232, 191238));
  assert(!seedPolicy.AcceptsHeight(191232, 191239));
  assert(!seedPolicy.AcceptsHeight(191250, 191238));
  assert(ParseExplorerHeight("191350\n") == 191350);
  assert(ParseExplorerHeight(R"({"success":true,"data":{"headerHeight":200000,"blockHeight":191350}})") == 191350);
  for (const char* body : {"", "191232foo", "2147483648", "-1", "{", "<html>",
                           R"({"success":false,"data":{"blockHeight":191350}})",
                           R"({"success":true,"data":{"headerHeight":191350}})"}) {
    assert(ParseExplorerHeight(body) == -1);
  }

  // Exercise the real crawler database and DNS selector without making a connection.
  CAddrDb db{};
  CAddrDbStats stats;
  db.GetStats(stats);
  assert(stats.nAge == 0);
  db.Add(CAddress(CService("192.0.2.1", 8192)), true);
  assert(!HasDnsResults(db));
  CServiceResult probe{};
  int wait = 0;
  assert(db.Get(probe, wait));
  probe.fGood = true;
  probe.services = NODE_NETWORK;
  probe.nClientV = 70243;
  probe.strClientV = "/DeFCoN:23.1.1/";
  probe.nHeight = 191240;
  probe.bInSync = true;
  explorerHeight = 191240;
  db.ResultMany({probe});
  assert(HasDnsResults(db));
  assert(db.GetAll(191240).at(0).fGood);
  explorerHeight = 191247;
  assert(!HasDnsResults(db));
  assert(db.GetAll(191247).empty());

  // A previously good address can come back with the withdrawn release.
  explorerHeight = 191240;
  probe.strClientV = "/DeFCoN:23.1.0/";
  db.ResultMany({probe});
  assert(!HasDnsResults(db));
  assert(db.GetAll(191240).empty());
  fDumpAll = true;
  assert(!db.GetAll(191240).at(0).fGood);
  std::cout << "Seed policy, explorer and DNS checks passed\n";
}
