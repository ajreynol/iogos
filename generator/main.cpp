// iogos's generator: the upstream desugar/trim passes and our Isabelle backend.
#include <cstdlib>
#include <iostream>
#include <memory>
#include <string>
#include <vector>

#include "base/output.h"
#include "desugar/desugar.h"
#include "isabelle_meta/isabelle_meta_reduce.h"
#include "state.h"
#include "trim_defs/trim_defs.h"

using namespace ethos;

int main(int argc, char* argv[])
{
  Options opts;
  std::string file, pass;
  std::vector<std::string> includes;
  for (int i = 1; i < argc; ++i)
  {
    std::string arg(argv[i]);
    if (arg == "--help")
    {
      std::cout << "Usage: iogos-eoc [--plugin.desugar|--plugin.trim-defs|"
                   "--plugin.isabelle-meta] [--include=FILE] FILE\n";
      return 0;
    }
    if (arg.compare(0, 9, "--plugin.") == 0)
    {
      if (!pass.empty()) EO_FATAL() << "Multiple plugins specified";
      pass = arg.substr(9);
    }
    else if (arg.compare(0, 10, "--include=") == 0)
    {
      includes.push_back(arg.substr(10));
    }
    else if (arg.compare(0, 2, "--") == 0)
    {
      bool negative = arg.compare(0, 5, "--no-") == 0;
      std::string key = arg.substr(negative ? 5 : 2);
      if (!opts.setOption(key, !negative))
        EO_FATAL() << "Unknown option " << arg;
    }
    else if (!arg.empty() && arg[0] == '-')
      EO_FATAL() << "Unknown option " << arg;
    else if (file.empty()) file = arg;
    else EO_FATAL() << "Multiple input files specified";
  }
  if (file.empty()) EO_FATAL() << "No input file specified";
  Stats stats;
  State state(opts, stats);
  std::unique_ptr<Plugin> plugin;
  if (pass == "desugar") plugin = std::make_unique<Desugar>(state);
  else if (pass == "trim-defs") plugin = std::make_unique<TrimDefs>(state);
  else if (pass == "isabelle-meta")
    plugin = std::make_unique<IsabelleMetaReduce>(state);
  else if (!pass.empty()) EO_FATAL() << "Unknown plugin " << pass;
  if (plugin) state.setPlugin(plugin.get());
  for (const auto& path : includes)
    if (!state.includeFile(path, true)) EO_FATAL() << "Cannot include " << path;
  bool signature = file.size() >= 3 && file.substr(file.size() - 3) == ".eo";
  if (!state.includeFile(file, signature)) EO_FATAL() << "Cannot include " << file;
  if (plugin) plugin->finalize();
  // Like ethos-eoc, avoid walking the entire expression graph on exit.
  std::exit(0);
}
