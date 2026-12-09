#pragma once

#include "routing/cb6_c_tariff.hpp"
#include "platform/platform.hpp"
#include "coding/reader.hpp"
#include "base/logging.hpp"
#include <mutex>

namespace routing::cb6
{
inline Table const & Asset(int region)
{
  static std::array<Table, kRegions.size()> tables;
  static std::array<std::once_flag, kRegions.size()> once;
  std::call_once(once[region], [region] {
    try
    {
      auto name = "cb6_r3l_" + std::string(kRegions[region]) + ".bin";
      auto reader = GetPlatform().GetReader(name, "r");
      std::string bytes;
      if (reader->Size() <= 128 * 1024 * 1024)
        reader->ReadAsString(bytes);
      tables[region] = Table(std::move(bytes));
    }
    catch (RootException const & e)
    {
      LOG(LWARNING, ("CB6 tariff index unavailable", region, e.Msg()));
    }
  });
  return tables[region];
}
}
