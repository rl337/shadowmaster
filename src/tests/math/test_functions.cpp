#include "test_functions.h"
#include "functions.h"
#include <string>

namespace math {

    void MathFunctionsTest::run() {

        auto f = Functions::Sine;
        const size_t items = 10000;
        auto image = f.image(items);
        bool all_passed = true;
        for (size_t i = 0; i < image.size(); i++) {
            if (!Sets::R.isMember(image[i].x) || !Sets::Unit.isMember(image[i].y)) {
                this->fail("domain or codomain result from image wasn't member of set");
                std::stringstream txt;
                txt << "Sine - x: " << image[i].x << " y: " << image[i].y << " not in expected domain or codomain";
                this->fail(txt.str());
                all_passed = false;
            }
        }

        if (all_passed) {
            this->asserted("Sine - passed domain/codomain validation");
        }

    }

}

