#include "explorer.h"
#include "seed_policy.h"

#include <boost/property_tree/json_parser.hpp>
#include <boost/algorithm/string/trim.hpp>
#include <curl/curl.h>
#include <sstream>

int ParseExplorerHeight(const std::string& body) {
  // Keep support for plain getblockcount endpoints alongside DefTrack /api/network.
  const std::string text = boost::algorithm::trim_copy(body);
  int height;
  if (ParseNumber(text, height)) return height;
  if (text.empty() || text.front() != '{') return -1;
  try {
    std::istringstream input(text);
    boost::property_tree::ptree response;
    boost::property_tree::read_json(input, response);
    if (response.get<std::string>("success", "") == "true" &&
        ParseNumber(response.get<std::string>("data.blockHeight", ""), height)) return height;
  } catch (const boost::property_tree::ptree_error&) {
    return -1;
  }
  return -1;
}

static size_t WriteBody(char* buf, size_t size, size_t count, void* data) {
  std::string& body = *static_cast<std::string*>(data);
  const size_t bytes = size * count;
  if (bytes > 1024 * 1024 - body.size()) return 0;
  body.append(buf, bytes);
  return bytes;
}

int ReadExplorerHeight(const std::string& url) {
  CURL* curl = curl_easy_init();
  if (!curl) return -1;
  std::string body;
  curl_easy_setopt(curl, CURLOPT_URL, url.c_str());
  curl_easy_setopt(curl, CURLOPT_WRITEFUNCTION, WriteBody);
  curl_easy_setopt(curl, CURLOPT_WRITEDATA, &body);
  curl_easy_setopt(curl, CURLOPT_NOSIGNAL, 1L);
  curl_easy_setopt(curl, CURLOPT_CONNECTTIMEOUT, 5L);
  curl_easy_setopt(curl, CURLOPT_TIMEOUT, 10L);
  CURLcode result = curl_easy_perform(curl);
  long status = 0;
  curl_easy_getinfo(curl, CURLINFO_RESPONSE_CODE, &status);
  curl_easy_cleanup(curl);
  return result == CURLE_OK && status == 200 ? ParseExplorerHeight(body) : -1;
}
