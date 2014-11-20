#include "test_sets.h"
#include "sets.h"

namespace math {

    void MathSetsTest::run() {

        auto i = Sets::N.iterator();
        i++;
        this->assertEqual("N - After first postincrement value should be 1", 1, *i);
        i++;
        this->assertEqual("N - After second postincrement value should be 1", 2, *i);

        this->assertEqual("N - 2 should be a member of N", true, Sets::N.is_member(2));
        this->assertEqual("N1 - 0 should NOT be a member of N1", false, Sets::N.is_member(0));

        auto j = Sets::R.iterator();
        this->assertEqual("R - We should have 0.0 before first iteration", SET_DOUBLE_MIN + SET_DOUBLE_INCR, *j);
        j++;
        this->assertEqual("R - We should have increment amount after first iteration", SET_DOUBLE_MIN + 2 * SET_DOUBLE_INCR, *j);
    }

}

