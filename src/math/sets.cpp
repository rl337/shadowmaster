#include "sets.h"

namespace math {

    template<class IntegerType>
    set_iterator<IntegerType>::set_iterator(IntegerType x) : idx(x) {}

    template<class IntegerType>
    set_iterator<IntegerType>::set_iterator() : set_iterator<IntegerType>((IntegerType) 0) {}

    template<class IntegerType>
    set_iterator<IntegerType>::set_iterator(const set_iterator<IntegerType>& it) : set_iterator<IntegerType>(it.idx) {}

    template<class IntegerType>
    set_iterator<IntegerType>::~set_iterator() {}

    template<class IntegerType>
    set_iterator<IntegerType>& set_iterator<IntegerType>::operator=(const set_iterator<IntegerType>& it) {
        this->idx = it.idx;
        return *this;
    }

    template<class IntegerType>
    bool set_iterator<IntegerType>::operator==(const set_iterator<IntegerType>& rhs) {
        return idx == rhs.idx;
    }
    
    template<class IntegerType>
    bool set_iterator<IntegerType>::operator!=(const set_iterator<IntegerType>& rhs) {
        return idx != rhs.idx;
    }

    template<class IntegerType>
    set_iterator<IntegerType>& set_iterator<IntegerType>::operator++() {
        this->idx++;
        return *this;
    }

    template<class IntegerType>
    set_iterator<IntegerType> set_iterator<IntegerType>::operator++(int) {
        set_iterator tmp(*this);
        operator++();
        return tmp;
    }

    template <class IntegerType>
    IntegerType& set_iterator<IntegerType>::operator *() {
        return this->idx;
    }

    template <class IntegerType>
    bool IntegerSet<IntegerType>::is_member(const IntegerType& key) {
        return true;
    }

    template <class IntegerType>
    set_iterator<IntegerType>& IntegerSet<IntegerType>::iterator() {
        set_iterator<IntegerType> *result = new set_iterator<IntegerType>();
         return *result;
     }

    template class IntegerSet<int>;
    template class set_iterator<int>;

    template class IntegerSet<long>;
    template class set_iterator<long>;

    template class IntegerSet<short>;
    template class set_iterator<short>;

    template class IntegerSet<char>;
    template class set_iterator<char>;

}
