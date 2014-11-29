#include "functions.h"

#include <cmath>

namespace math {

    template<class DomainSetType, class DomainType, class CodomainSetType, class CodomainType>
    FunctionImage<DomainType, CodomainType> &Function<DomainSetType, DomainType, CodomainSetType, CodomainType>::image(const size_t size) {
        FunctionImage<DomainType, CodomainType>* result = new FunctionImage<DomainType, CodomainType>();
        std::vector<DomainType> domainVector = this->domain.randomVector(size);
    for (DomainType x : domainVector) {
            auto y = this->mapping(x);
            result->push_back(CartesianElement<DomainType, CodomainType>(x, y));
        }
        return *result;
    }

    template class CartesianElement<double, double>;
    template class Function<Set<double>, double, Set<double>, double>;
    template class Function<Set<int>, int, Set<int>, int>;
    template class Function<Set<long>, long, Set<long>, long>;

}

