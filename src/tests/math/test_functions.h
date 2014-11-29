#include "test.h"

namespace math {

    class MathFunctionsTest : public testing::Test {

        public:
            MathFunctionsTest() : testing::Test("MathFunctionsTest") {}

            void run();
            void init() {};
            void cleanup() {};
    };

}
