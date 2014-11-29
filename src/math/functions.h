#ifndef __JV_FUNCTION_H__
#define __JV_FUNCTION_H__

#include <vector>
#include <functional>
#include "sets.h"

namespace math {

    template<class DomainType, class CodomainType>
    class CartesianElement {
        public:
            CartesianElement(DomainType px, CodomainType py) : x(px), y(py) {}
            DomainType x;
            CodomainType y;
    };

    template<class DomainType, class CodomainType>
    using FunctionMapping = typename std::function<CodomainType(DomainType)>;

    template<class DomainType, class CodomainType>
    using FunctionImage = typename std::vector<CartesianElement<DomainType, CodomainType>>;

    template<class DomainSetType, class DomainType, class CodomainSetType, class CodomainType>
    class Function {
        private:
            DomainSetType domain;
            CodomainSetType codomain;
            FunctionMapping<DomainType, CodomainType> mapping;
        public:
            Function(const DomainSetType &d, const CodomainSetType &c, FunctionMapping<DomainType, CodomainType> m) : domain(d), codomain(c), mapping(m) {};
            FunctionImage<DomainType, CodomainType> &image(const size_t size);
    };

    namespace Functions {
        const Function<Set<double>, double, Set<double>, double> Sine = Function<Set<double>, double, Set<double>, double>(Sets::R, Sets::Unit, FunctionMapping<double, double>(sin));
    }


}

#endif
