#include "sets.h"

namespace math {

    template<class NumericType>
    SetIterator<NumericType>::SetIterator(NumericType emin, NumericType emax, NumericType eres, NumericType x) : idx(x), resolution(eres), min(emin), max(emax) {}

    template<class NumericType>
    SetIterator<NumericType>::SetIterator(NumericType emin, NumericType emax, NumericType eres) : SetIterator<NumericType>(emin, emax, eres, emin) {}

    template<class NumericType>
    SetIterator<NumericType>::SetIterator(NumericType emin, NumericType emax, NumericType eres, const SetIterator<NumericType>& it) : SetIterator<NumericType>(emin, emax, eres, it.idx) {}
    
    template<class NumericType>
    SetIterator<NumericType>::~SetIterator() {}

    template<class NumericType>
    SetIterator<NumericType>& SetIterator<NumericType>::operator=(const SetIterator<NumericType>& it) {
        this->idx = it.idx;
        return *this;
    }

    template<class NumericType>
    bool SetIterator<NumericType>::operator==(const SetIterator<NumericType>& rhs) const {
        return idx == rhs.idx;
    }
    
    template<class NumericType>
    bool SetIterator<NumericType>::operator!=(const SetIterator<NumericType>& rhs) const {
        return idx != rhs.idx;
    }

    template<class NumericType>
    SetIterator<NumericType>& SetIterator<NumericType>::operator++() {
        this->idx += this->resolution;
        return *this;
    }

    template<class NumericType>
    SetIterator<NumericType> SetIterator<NumericType>::operator++(int) {
        SetIterator tmp(*this);
        operator++();
        return tmp;
    }

    template <class NumericType>
    NumericType& SetIterator<NumericType>::operator *() {
        return this->idx;
    }

    template<class NumericType>
    SetIterator<NumericType>& Set<NumericType>::iterator() const {
        SetIterator<NumericType> *result = new SetIterator<NumericType>(this->min, this->max, this->res);
         return *result;
     }


    template<class NumericType>
    NumericType Set<NumericType>::random() {
        double range = this->max - this->min;
        double d = this->min + range * this->dis(this->gen);
        return this->from_double(d);
    }

    template<class NumericType>
    std::vector<NumericType>& Set<NumericType>::randomVector(size_t size) {
        std::vector<NumericType>* result = new std::vector<NumericType>();
        result->reserve(size);
        for (size_t i = 0; i < size; i++) {
            NumericType n = this->random();
            result->push_back(n);
        }

        return *result;
    }

    template class Set<char>;
    template class Set<float>;
    template class Set<double>;
    template class Set<int>;
    template class Set<unsigned int>;
    template class Set<long>;

    template class SetIterator<char>;
    template class SetIterator<float>;
    template class SetIterator<double>;
    template class SetIterator<int>;
    template class SetIterator<unsigned int>;
    template class SetIterator<long>;
}

