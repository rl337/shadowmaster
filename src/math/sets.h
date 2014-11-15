#ifndef __JV_SETS__
#define __JV_SETS__

#include <cstdbool>
#include <iterator>
#include <cstdint>

namespace math {


    template<class Key>
    class Set {
        public:
            virtual bool is_member(const Key& key) = 0;
            virtual std::iterator<std::input_iterator_tag,Key>& iterator() = 0;

    };

    class Int32Set : public Set<std::int32_t> {
        public:
             class set_iterator : public std::iterator<std::input_iterator_tag,std::int32_t> {
                 private:
                     std::int32_t idx;

                 public:
                     set_iterator(int x);
                     set_iterator();
                     set_iterator(const set_iterator& it);
                     ~set_iterator();

                     set_iterator& operator=(const set_iterator& it);
                     bool operator==(const set_iterator& it);
                     bool operator!=(const set_iterator& it);
                     set_iterator& operator++();
                     set_iterator operator++(int);
                     std::int32_t& operator*();
             };

            virtual bool is_member(const std::int32_t& key);
            virtual set_iterator& iterator();

    };

}

#endif
