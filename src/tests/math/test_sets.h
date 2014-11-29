#include "test.h"

namespace math {

    class MathSetsTest : public testing::Test {

        public:
            MathSetsTest() : testing::Test("MathSetsTest") {}

            void run();
            void init() {};
            void cleanup() {};
    };

}
