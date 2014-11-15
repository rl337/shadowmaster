#include "test_sets.h"
#include "sets.h"

namespace math {

    void MathSetsTest::run() {

        math::Int32Set s;

        Int32Set::set_iterator i = s.iterator();
        i++;

        this->assertEqual("After first postincrement value should be 1", 1, *i);
        
        i++;
        this->assertEqual("After second postincrement value should be 1", 2, *i);
    }

}

