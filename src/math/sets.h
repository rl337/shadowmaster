#ifndef __JV_SETS__
#define __JV_SETS__

#include <cstdbool>
#include <iterator>
#include <cstdint>

namespace math {

    template<class IntegerType>
    class set_iterator : public std::iterator<std::input_iterator_tag,IntegerType> {
        private:
            IntegerType idx;

        public:
            set_iterator(IntegerType x);
            set_iterator();
            set_iterator(const set_iterator& it);
            ~set_iterator();

            set_iterator& operator=(const set_iterator& it);
            bool operator==(const set_iterator& it);
            bool operator!=(const set_iterator& it);
            set_iterator& operator++();
            set_iterator operator++(int);
            IntegerType& operator*();
    };

    template<class Key>
    class Set {
        public:
            virtual bool is_member(const Key& key) = 0;
            virtual set_iterator<Key>& iterator() = 0;
            virtual bool is_finite() = 0;
    };

    template<class IntegerType>
    class IntegerSet : public Set<IntegerType> {
        public:
            virtual bool is_member(const IntegerType& key);
            virtual bool is_finite() { return false; };
            virtual set_iterator<IntegerType>& iterator();

    };

}

#endif
