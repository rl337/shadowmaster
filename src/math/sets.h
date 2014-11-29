#ifndef __JV_SETS_H__
#define __JV_SETS_H__

#include <cstdbool>
#include <vector>
#include <iterator>
#include <cstdint>
#include <climits>
#include <random>
#include <cfloat>
#include <cmath>

namespace math {

    template<class NumericType>
    class SetIterator : public std::iterator<std::input_iterator_tag, NumericType> {
        private:
            NumericType idx;
            NumericType resolution;
            NumericType min;
            NumericType max;

        public:
            SetIterator(NumericType emin, NumericType emax, NumericType eres, NumericType x);
            SetIterator(NumericType emin, NumericType emax, NumericType eres);
            SetIterator(NumericType emin, NumericType emax, NumericType eres, const SetIterator<NumericType> &it);
            ~SetIterator();

            SetIterator<NumericType> &operator=(const SetIterator<NumericType> &it);
            bool operator==(const SetIterator<NumericType> &it) const;
            bool operator!=(const SetIterator<NumericType> &it) const;
            SetIterator<NumericType> &operator++();
            SetIterator<NumericType> operator++(int);
            NumericType &operator*();
    };

    template<class NumericType>
    class Set {
        private:
            NumericType min;
            NumericType max;
            NumericType res;

            std::mt19937 gen;
            std::uniform_real_distribution<double> dis;

        protected:
            virtual NumericType from_double(double d) { return (NumericType) d; };

        public:
            Set(NumericType emin, NumericType emax, NumericType eres) : min(emin), max(emax), res(eres), gen(), dis(0.0, 1.0) {}

            virtual bool isMember(const NumericType &key) const { return key > min && key < max;}
            virtual SetIterator<NumericType> &iterator() const ;
            virtual bool isFinite() const { return false; }

            virtual NumericType random();
            virtual std::vector<NumericType> &randomVector(size_t size);

            virtual NumericType effectiveMin() const { return min; }
            virtual NumericType effectiveMax() const { return max; }
            virtual NumericType effectiveResolution() const { return res; }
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
        static const Set<int> Z = Set<int>(
                                      INT_MIN + SET_INTEGER_INCR,
                                      INT_MAX - SET_INTEGER_INCR,
                                      SET_INTEGER_INCR
                                  );
        static const Set<int> W = Z;
        static const Set<unsigned> N = Set<unsigned>(
                                           0,
                                           INT_MAX - SET_INTEGER_INCR,
                                           SET_INTEGER_INCR
                                       );

        static const Set<unsigned> N0 = N;
        static const Set<unsigned> N1 = Set<unsigned>(
                                            1,
                                            INT_MAX - SET_INTEGER_INCR,
                                            SET_INTEGER_INCR
                                        );

        static const Set<double> R = Set<double>(
                                         SET_DOUBLE_MIN + SET_DOUBLE_INCR,
                                         SET_DOUBLE_MAX - SET_DOUBLE_INCR,
                                         SET_DOUBLE_INCR
                                     );

        static const Set<double> Unit = Set<double>(
                                            SET_UNIT_MIN + SET_UNIT_INCR,
                                            SET_UNIT_MAX - SET_UNIT_INCR,
                                            SET_UNIT_INCR
                                        );
    }

}

#endif
