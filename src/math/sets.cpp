#include "sets.h"

namespace math {

    Int32Set::set_iterator::set_iterator(int x) : idx(x) {}
    Int32Set::set_iterator::set_iterator() : Int32Set::set_iterator(0) {}
    Int32Set::set_iterator::set_iterator(const Int32Set::set_iterator& it) : Int32Set::set_iterator(it.idx) {}

    Int32Set::set_iterator::~set_iterator() {}


    Int32Set::set_iterator& Int32Set::set_iterator::operator=(const set_iterator& it) {
        this->idx = it.idx;
        return *this;
    }

    bool Int32Set::set_iterator::operator==(const set_iterator& rhs) {
        return idx == rhs.idx;
    }
    
    bool Int32Set::set_iterator::operator!=(const set_iterator& rhs) {
        return idx != rhs.idx;
    }

    Int32Set::set_iterator& Int32Set::set_iterator::operator++() {
        this->idx++;
        return *this;
    }

    Int32Set::set_iterator Int32Set::set_iterator::operator++(int) {
        Int32Set::set_iterator tmp(*this);
        operator++();
        return tmp;
    }

    std::int32_t& Int32Set::set_iterator::operator *() {
        return this->idx;
    }

    bool Int32Set::is_member(const std::int32_t& key) {
        return true;
    }

    Int32Set::set_iterator& Int32Set::iterator() {
        Int32Set::set_iterator *result = new Int32Set::set_iterator();
         return *result;
     }


}
