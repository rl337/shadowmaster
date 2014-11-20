#ifndef __JV_SETS_H__
#define __JV_SETS_H__

#include <cstdbool>
#include <iterator>
#include <cstdint>
#include <climits>
#include <cfloat>
#include <cmath>

namespace math {

    template<class NumericType>
    class set_iterator : public std::iterator<std::input_iterator_tag,NumericType> {
        private:
            NumericType idx;
            NumericType resolution;
            NumericType min;
            NumericType max;

        public:
            set_iterator(NumericType emin, NumericType emax, NumericType eres, NumericType x);
            set_iterator(NumericType emin, NumericType emax, NumericType eres);
            set_iterator(NumericType emin, NumericType emax, NumericType eres, const set_iterator<NumericType>& it);
            ~set_iterator();

            set_iterator& operator=(const set_iterator<NumericType>& it);
            bool operator==(const set_iterator<NumericType>& it) const;
            bool operator!=(const set_iterator<NumericType>& it) const;
            set_iterator<NumericType>& operator++();
            set_iterator<NumericType> operator++(int);
            NumericType& operator*();
    };

    template<class NumericType>
    class Set {
        private:
            NumericType min;
            NumericType max;
            NumericType res;
        public:
            Set(NumericType emin, NumericType emax, NumericType eres) : min(emin), max(emax), res(eres){};
            
            virtual bool is_member(const NumericType& key) const { return key > min && key < max;}
            virtual set_iterator<NumericType>& iterator() const ;
            virtual bool is_finite() const { return false; }

            virtual NumericType effective_min() const { return min; }
            virtual NumericType effective_max() const { return max; }
            virtual NumericType effective_resolution() const { return res; }
    };

    const double SET_DOUBLE_INCR = 1.0;
    const double SET_DOUBLE_MAX = std::pow(10, DBL_DIG);
    const double SET_DOUBLE_MIN = -SET_DOUBLE_MAX;

    const double SET_UNIT_INCR = 1.0 / SET_DOUBLE_MAX;
    const double SET_UNIT_MAX = 1.0;
    const double SET_UNIT_MIN = -1.0;

    const int SET_INTEGER_INCR = 1;
    const unsigned SET_UNSIGNED_INCR = (unsigned) 1;

    namespace Sets {
        static const Set<int> Z = Set<int>(INT_MIN + SET_INTEGER_INCR, INT_MAX - SET_INTEGER_INCR, SET_INTEGER_INCR);
        static const Set<int> W = Z;
        static const Set<unsigned> N = Set<unsigned>((unsigned) 0, UINT_MAX - SET_UNSIGNED_INCR, SET_UNSIGNED_INCR);
        static const Set<unsigned> N0 = N;
        static const Set<unsigned> N1 = Set<unsigned>(1, UINT_MAX - SET_UNSIGNED_INCR, SET_UNSIGNED_INCR);
        static const Set<double> R = Set<double>(SET_DOUBLE_MIN + SET_DOUBLE_INCR, SET_DOUBLE_MAX - SET_DOUBLE_INCR, SET_DOUBLE_INCR);
        static const Set<double> Unit = Set<double>(SET_UNIT_MIN + SET_UNIT_INCR, SET_UNIT_MAX - SET_UNIT_INCR, SET_UNIT_INCR);
    }

}

#endif
