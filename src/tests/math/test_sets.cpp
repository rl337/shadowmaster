#include "test_sets.h"
#include "sets.h"
#include <string>

namespace math {

    void MathSetsTest::run() {

        auto i = Sets::N.iterator();
        i++;
        this->assertEqual("N - After first postincrement value should be 1", 1, *i);
        i++;
        this->assertEqual("N - After second postincrement value should be 1", 2, *i);

        this->assertEqual("N - 2 should be a member of N", true, Sets::N.isMember(2));
        this->assertEqual("N1 - 0 should NOT be a member of N1", false, Sets::N.isMember(0));

        auto j = Sets::R.iterator();
        this->assertEqual("R - We should have 0.0 before first iteration", SET_DOUBLE_MIN + SET_DOUBLE_INCR, *j);
        j++;
        this->assertEqual("R - We should have increment amount after first iteration", SET_DOUBLE_MIN + 2 * SET_DOUBLE_INCR, *j);

        size_t count = 10000;
        auto localR = Sets::R;
        auto v = localR.randomVector(count);
        bool all_passed = true;
        for(auto n : v) {
            if (!localR.isMember(n)) {
                std::stringstream txt;
                txt << "R - random value " << n << " wasn't a member of Sets::R";
                this->fail(txt.str());
                all_passed = false;
            }
        }
        if (all_passed) {
            this->asserted("Verified membership of random values");
            this->assertEqual("Expected vector of specific size", count, v.size());
        }
    }

}

