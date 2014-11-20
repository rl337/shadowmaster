#include "sets.h"

namespace math {

    template<class NumericType>
    set_iterator<NumericType>::set_iterator(NumericType emin, NumericType emax, NumericType eres, NumericType x) : idx(x), resolution(eres), min(emin), max(emax) {}

    template<class NumericType>
    set_iterator<NumericType>::set_iterator(NumericType emin, NumericType emax, NumericType eres) : set_iterator<NumericType>(emin, emax, eres, emin) {}

    template<class NumericType>
    set_iterator<NumericType>::set_iterator(NumericType emin, NumericType emax, NumericType eres, const set_iterator<NumericType>& it) : set_iterator<NumericType>(emin, emax, eres, it.idx) {}
    
    template<class NumericType>
    set_iterator<NumericType>::~set_iterator() {}

    template<class NumericType>
    set_iterator<NumericType>& set_iterator<NumericType>::operator=(const set_iterator<NumericType>& it) {
        this->idx = it.idx;
        return *this;
    }

    template<class NumericType>
    bool set_iterator<NumericType>::operator==(const set_iterator<NumericType>& rhs) const {
        return idx == rhs.idx;
    }
    
    template<class NumericType>
    bool set_iterator<NumericType>::operator!=(const set_iterator<NumericType>& rhs) const {
        return idx != rhs.idx;
    }

    template<class NumericType>
    set_iterator<NumericType>& set_iterator<NumericType>::operator++() {
        this->idx += this->resolution;
        return *this;
    }

    template<class NumericType>
    set_iterator<NumericType> set_iterator<NumericType>::operator++(int) {
        set_iterator tmp(*this);
        operator++();
        return tmp;
    }

    template <class NumericType>
    NumericType& set_iterator<NumericType>::operator *() {
        return this->idx;
    }

    template<class NumericType>
    set_iterator<NumericType>& Set<NumericType>::iterator() const {
        set_iterator<NumericType> *result = new set_iterator<NumericType>(this->min, this->max, this->res);
         return *result;
     }

     template class Set<char>;
     template class Set<float>;
     template class Set<double>;
     template class Set<int>;
     template class Set<unsigned int>;
     template class Set<long>;

     template class set_iterator<char>;
     template class set_iterator<float>;
     template class set_iterator<double>;
     template class set_iterator<int>;
     template class set_iterator<unsigned int>;
     template class set_iterator<long>;
}

