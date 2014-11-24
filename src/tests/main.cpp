#include "test.h"
#include "suite.h"
#include "testing/test_testing.h"
#include "math/test_bitsets.h"
#include "math/test_sets.h"
#include "math/test_functions.h"

#include <vector>
#include <set>
#include <cstdbool>
#include <iostream>

int main (int argc, char *argv[]) {

     testing::Suite testingSuite("Who Tests the Testers?");

     bool is_verbose = false;
     std::set<std::string> run_only;
     for(int i=1; i < argc; i++) {
         std::string arg = std::string(argv[i]);
         if (arg.size() < 1) {
             continue;
         }

         if (arg[0] == '-' && arg.substr(1) == "verbose") {
             is_verbose = true;
             continue;
         }

         run_only.insert(arg);
     }

     std::vector<testing::Test*> tests;
     tests.push_back(new testing::TestingStatusTest());
     tests.push_back(new math::MathBitSetsTest());
     tests.push_back(new math::MathSetsTest());
     tests.push_back(new math::MathFunctionsTest());

     for(int i=0; i < tests.size(); i++) {
         if (run_only.size() < 1 || run_only.count(tests[i]->getName()) > 0) {
             testingSuite.add(tests[i]);
         }
     }

     testing::StdoutReport report;
     report.verbose(is_verbose);
     testingSuite.add(&report);

     testingSuite.run();

     return 0;
}
