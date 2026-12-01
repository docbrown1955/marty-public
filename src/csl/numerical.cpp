// This file is part of MARTY.
//
// MARTY is free software: you can redistribute it and/or modify
// it under the terms of the GNU General Public License as published by
// the Free Software Foundation, either version 3 of the License, or
// (at your option) any later version.
//
// MARTY is distributed in the hope that it will be useful,
// but WITHOUT ANY WARRANTY; without even the implied warranty of
// MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
// GNU General Public License for more details.
//
// You should have received a copy of the GNU General Public License
// along with MARTY. If not, see <https://www.gnu.org/licenses/>.

#include "numerical.h"
#include "comparison.h"
#include "error.h"
#include "interface.h"
#include "libmacros.h"
#include "mathFunctions.h"
#include "operations.h"
#include "utils.h"

#include <charconv>

using namespace std;

// Expr CSL_0 = csl::make_shared<csl::Integer>(0);
// Expr CSL_1 = csl::make_shared<csl::Integer>(1);
// Expr CSL_2 = csl::make_shared<csl::Integer>(2);
// Expr CSL_M_1 = csl::make_shared<csl::Integer>(-1);
// bool smNum->initialized = true;
//
// bool smNum->init() {
//     if (initialized)
//         return true;
//     ZERO  = csl::make_shared<csl::Integer>(0);
//     ONE   = csl::make_shared<csl::Integer>(1);
//     TWO   = csl::make_shared<csl::Integer>(2);
//     M_ONE = csl::make_shared<csl::Integer>(-1);
//
//     initialized = true;
//     return true;
// }

namespace csl {

///////////////////////////////////////////////////
/*************************************************/
// Class AbstractNumerical                       //
/*************************************************/
///////////////////////////////////////////////////

Expr AbstractNumerical::getNumericalFactor() const
{
    return copy();
}

optional<Expr> AbstractNumerical::getTerm() const
{
    return CSL_1;
}

void AbstractNumerical::printCode(int mode, std::ostream &out) const
{
    print(mode, out);
}

std::vector<Parent> AbstractNumerical::getSubSymbols() const
{
    return {};
}

std::optional<Expr> AbstractNumerical::getComplexArgument() const
{
    return evaluateScalar() < 0 ? CSL_PI : CSL_0;
}

std::optional<Expr> AbstractNumerical::getComplexModulus() const
{
    return evaluateScalar() < 0 ? -copy() : copy();
}

///////////////////////////////////////////////////
/*************************************************/
// Class Float                                  //
/*************************************************/
///////////////////////////////////////////////////

csl::Type Float::getType() const
{
    return csl::Type::Float;
}

bool Float::isInteger() const
{
    return value == round(value);
}

void Float::setValue(long double t_value)
{
    value = t_value;
}

// MTY_LIT pastes a suffix onto its argument, so C literals must be fixed-format
// pp-numbers (no exponent). Shortest round-trip digits keep decimal inputs exact.
static std::string fixedCLiteral(long double absValue)
{
    char buf[6000];
    auto res = std::to_chars(buf, buf + sizeof(buf), absValue, std::chars_format::fixed);
    std::string text(buf, res.ptr);
    if (text.find('.') == std::string::npos)
        text += ".0";
    return text;
}

void Float::print(int mode, std::ostream &out) const
{
    if (mode == 0)
        out << value << endl;
    else if (mode > 0 and value < 0)
        out << "(" << value << ")";
    else
        out << value;
    printProp(out);
}

void Float::printLib(int mode, std::ostream &out) const
{
    std::string lit = std::string(value < 0 ? "-" : "") + libmacro::lit + "(" + fixedCLiteral(std::fabs(value)) + ")";
    if (mode == 0)
        out << lit << endl;
    else if (mode > 0 and value < 0)
        out << "(" << lit << ")";
    else
        out << lit;
    printProp(out);
}

string Float::printLaTeX(int mode) const
{
    ostringstream sout;
    if (value < 0 and mode >= 2)
        sout << "\\left(" << value << "\\right)";
    else
        sout << value;

    return sout.str();
}

long double Float::evaluateScalar() const
{
    return value;
}

optional<Expr> Float::evaluate(csl::eval::mode) const
{
    return nullopt;
}

unique_Expr Float::copy_unique() const
{
    return make_unique<Float>(value);
}

Expr Float::refresh() const
{
    return autonumber_s(value);
}

bool Float::operator==(Expr_info expr) const
{
    if (expr->getName() == Comparator::dummyName())
        return expr->operator==(this);
    if (expr->getPrimaryType() != csl::PrimaryType::Numerical)
        return 0;
    const auto type = expr->getType();
    if (type == csl::Type::Complex) {
        if (expr->getImaginaryPart() != CSL_0)
            return false;
        auto real = expr->getRealPart();
        if (!real && value == 0)
            return true;
        else if (real && (**real).evaluateScalar() == value)
            return true;
        return false;
    }

    return (value == expr->evaluateScalar());
}

Expr Float::multiplication_own(const Expr &expr, bool) const
{
    if (expr->getType() == csl::Type::Complex)
        return expr->multiplication_own(copy());

    switch (expr->getType()) {
    case csl::Type::Integer:
        return autonumber_s(value * expr->evaluateScalar());
        break;

    case csl::Type::Float:
        return autonumber_s(value * expr->evaluateScalar());
        break;

    case csl::Type::IntFraction:
        if (value == round(value))
            return intfraction_s(value * expr->getNum(), expr->getDenom());
        return float_s(value * expr->evaluateScalar());
        break;

    default:
        CALL_SMERROR(CSLError::TypeError);
        return CSL_UNDEF;
    }
}

Expr Float::division_own(const Expr &expr) const
{
    if (expr->getType() == csl::Type::Complex) {
        return copy() * GetComplexConjugate(expr)
               / (pow_s(GetComplexModulus(expr), CSL_2));
    }

    switch (expr->getType()) {
    case csl::Type::Integer:
    case csl::Type::Float:
        return autonumber_s(value * 1 / expr->evaluateScalar());
        break;

    case csl::Type::IntFraction:
        if (value == round(value))
            return intfraction_s(value * expr->getDenom(), expr->getNum());
        return float_s(value * 1 / expr->evaluateScalar());
        break;

    default:
        CALL_SMERROR(CSLError::TypeError);
        return CSL_UNDEF;
    }
}

Expr Float::exponentiation_own(const Expr &expr) const
{
    if (expr->getType() == csl::Type::Complex)
        return csl::make_shared<Pow, alloc_pow>(copy(), expr);

    double value2 = expr->evaluateScalar();
    switch (expr->getType()) {
    case csl::Type::Integer:
    case csl::Type::Float:
        if (value2 > 0)
            return autonumber_s(pow(value, expr->evaluateScalar()));
        else {
            long double res = pow(value, -value2);
            if (res == std::round(res))
                return intfraction_s(1, res);
            return float_s(1 / res);
        }
        break;

    case csl::Type::IntFraction:
    case csl::Type::Complex:
        return csl::make_shared<Pow, alloc_pow>(float_s(value), expr);
        break;

    default:
        CALL_SMERROR(CSLError::TypeError);
        return CSL_UNDEF;
    }
}

Expr Float::addition_own(const Expr &expr) const
{
    if (expr->getType() == csl::Type::Complex)
        return expr->addition_own(copy());

    switch (expr->getType()) {
    case csl::Type::Integer:
        return autonumber_s(value + expr->evaluateScalar());
        break;

    case csl::Type::Float:
        return autonumber_s(value + expr->evaluateScalar());
        break;

    case csl::Type::IntFraction:
        if (value == round(value))
            return intfraction_s(value * expr->getDenom() + expr->getNum(),
                                 expr->getDenom());
        return float_s(value + expr->evaluateScalar());
        break;

    default:
        CALL_SMERROR(CSLError::TypeError);
        return CSL_UNDEF;
    }
}

optional<Expr> Float::derive(Expr_info) const
{
    return CSL_0;
}

///////////////////////////////////////////////////
/*************************************************/
// Class Integer                                 //
/*************************************************/
///////////////////////////////////////////////////

csl::Type Integer::getType() const
{
    return csl::Type::Integer;
}

void Integer::setValue(long double t_value)
{
    value = round(t_value);
}

void Integer::print(int mode, std::ostream &out) const
{
    std::string text = std::to_string(value);
    if (mode == 0)
        out << text << endl;
    else if (mode > 1 and value < 0)
        out << "(" << text << ")";
    else
        out << text;
    printProp(out);
}

void Integer::printLib(int mode, std::ostream &out) const
{
    std::string text = std::to_string(value);
    bool neg         = value < 0;
    if (neg)
        text.erase(0, 1);
    text = std::string(neg ? "-" : "") + libmacro::lit + "(" + text + ".0)";
    if (mode == 0)
        out << text << endl;
    else if (mode > 1 and value < 0)
        out << "(" << text << ")";
    else
        out << text;
    printProp(out);
}

string Integer::printLaTeX(int mode) const
{
    ostringstream sout;
    if (value < 0 and mode >= 2)
        sout << "\\left(" << value << "\\right)";
    else
        sout << value;

    return sout.str();
}

long double Integer::evaluateScalar() const
{
    return value;
}

optional<Expr> Integer::evaluate(csl::eval::mode) const
{
    return nullopt;
}

unique_Expr Integer::copy_unique() const
{
    return make_unique<Integer>(value);
}

bool Integer::operator==(Expr_info expr) const
{
    if (expr == this)
        return true;
    if (Comparator::getDummyComparisonActive()) {
        if (int test = testDummy(expr); test != -1)
            return test;
    }
    const auto type = expr->getType();
    if (type == csl::Type::Integer)
        return value == static_cast<int>(expr->evaluateScalar());
    else if (type == csl::Type::Float)
        return value == expr->evaluateScalar();
    else if (type == csl::Type::IntFraction)
        return value == expr->getNum() && expr->getDenom() == 1;

    return false;
}

Expr Integer::multiplication_own(const Expr &expr, bool) const
{
    if (expr->getType() == csl::Type::Complex)
        return expr->multiplication_own(copy());

    switch (expr->getType()) {
    case csl::Type::Integer:
        return autonumber_s(value * expr->evaluateScalar());
        break;

    case csl::Type::Float:
        return autonumber_s(value * expr->evaluateScalar());
        break;

    case csl::Type::IntFraction:
        return intfraction_s(value * expr->getNum(), expr->getDenom());
        break;

    default:
        CALL_SMERROR(CSLError::TypeError);
        return CSL_UNDEF;
    }
}

Expr Integer::addition_own(const Expr &expr) const
{
    if (expr->getType() == csl::Type::Complex)
        return expr->addition_own(copy());

    switch (expr->getType()) {
    case csl::Type::Integer:
        return autonumber_s(value + expr->evaluateScalar());

    case csl::Type::Float:
        return autonumber_s(value + expr->evaluateScalar());

    case csl::Type::IntFraction:
        return intfraction_s(value * expr->getDenom() + expr->getNum(),
                             expr->getDenom());

    default:
        CALL_SMERROR(CSLError::TypeError);
        return CSL_UNDEF;
    }
}

Expr Integer::division_own(const Expr &expr) const
{
    if (expr->getType() == csl::Type::Complex) {
        return copy() * GetComplexConjugate(expr)
               / (pow_s(GetComplexModulus(expr), CSL_2));
    }

    switch (expr->getType()) {
    case csl::Type::Integer:
    case csl::Type::Float:
        return autonumber_s(value * 1. / expr->evaluateScalar());

    case csl::Type::IntFraction:
        return intfraction_s(value * expr->getDenom(), expr->getNum());

    default:
        CALL_SMERROR(CSLError::TypeError);
        return CSL_UNDEF;
    }
}

Expr Integer::exponentiation_own(const Expr &expr) const
{
    if (expr->getType() == csl::Type::Complex)
        return expr->exponentiation_own(copy());

    double value2 = expr->evaluateScalar();
    switch (expr->getType()) {
    case csl::Type::Integer:
        if (value2 > 0)
            return autonumber_s(pow(value, expr->evaluateScalar()));
        else
            return intfraction_s(1, pow(value, -value2));

    case csl::Type::Float:
        if (value2 > 0 or value2 != round(value2))
            return autonumber_s(pow(value, expr->evaluateScalar()));
        else
            return intfraction_s(1, pow(value, -value2));

    case csl::Type::IntFraction:
    case csl::Type::Complex:
        return pow_s(copy(), expr);

    default:
        CALL_SMERROR(CSLError::TypeError);
        return CSL_UNDEF;
    }
}

optional<Expr> Integer::derive(Expr_info) const
{
    return CSL_0;
}

///////////////////////////////////////////////////
/*************************************************/
// Class IntFraction                               //
/*************************************************/
///////////////////////////////////////////////////

IntFraction::IntFraction(long long int t_num, long long int t_denom)
    : AbstractNumerical()
{
    if (t_num < 0) {
        if (t_denom < 0) {
            t_num *= -1;
            t_denom *= -1;
        }
    }
    else if (t_denom < 0) {
        t_num *= -1;
        t_denom *= -1;
    }

    const long long int pgcd = PGCD(t_num, t_denom);
    if (pgcd != 1) {
        t_num /= pgcd;
        t_denom /= pgcd;
    }
    num   = t_num;
    denom = t_denom;
}

csl::Type IntFraction::getType() const
{
    return csl::Type::IntFraction;
}
long long int IntFraction::getNum() const
{
    return num;
}
long long int IntFraction::getDenom() const
{
    return denom;
}

void IntFraction::print(int mode, std::ostream &out) const
{
    std::string numText = std::to_string(num);
    if (mode == 0)
        out << "Fraction: " << numText << "/" << denom << endl;
    else if (mode > 3)
        out << "(" << numText << "/" << denom << ")";
    else
        out << numText << "/" << denom;

    printProp(out);
}

void IntFraction::printLib(int mode, std::ostream &out) const
{
    // The numerator is a MTY_LIT so that the division is done in the library precision
    std::string numText = std::to_string(num);
    std::string sep     = "/";
    bool neg            = num < 0;
    if (neg)
        numText.erase(0, 1);
    numText = std::string(neg ? "-" : "") + libmacro::lit + "(" + numText + ".0)";
    if (mode == 0)
        out << numText << sep << denom << endl;
    else if (mode > 3)
        out << "(" << numText << sep << denom << ")";
    else
        out << numText << sep << denom;

    printProp(out);
}

void IntFraction::printCode(int, std::ostream &out) const
{
    out << "csl::intfraction_s(" << num << ", " << denom << ")";
}

string IntFraction::printLaTeX(int mode) const
{
    std::string frac
        = "\\frac{" + std::to_string(num) + "}{" + std::to_string(denom) + "}";
    if (mode >= 4)
        return "\\left(" + frac + "\\right)";
    return frac;
}

long double IntFraction::evaluateScalar() const
{
    return (num * 1.) / denom;
}

optional<Expr> IntFraction::evaluate(csl::eval::mode user_mode) const
{
    if (csl::eval::isContained(user_mode, csl::eval::numerical))
        return float_s(num * 1. / denom);
    return nullopt;
}

unique_Expr IntFraction::copy_unique() const
{
    return make_unique<IntFraction>(num, denom);
}

Expr IntFraction::refresh() const
{
    return intfraction_s(num, denom);
}

Expr IntFraction::multiplication_own(const Expr &expr, bool) const
{
    if (expr->getType() == csl::Type::Complex)
        return expr->multiplication_own(copy());
    double value = expr->evaluateScalar();
    if (expr->isInteger()) // Integer
        return intfraction_s(num * value, denom);
    else if (expr->getType() == csl::Type::Float)
        return float_s(evaluateScalar() * value);
    else if (expr->getType() != csl::Type::IntFraction)
        CALL_SMERROR(CSLError::TypeError);

    // Fraction
    int t_num   = expr->getNum();
    int t_denom = expr->getDenom();

    return intfraction_s(num * t_num, denom * t_denom);
}

Expr IntFraction::addition_own(const Expr &expr) const
{
    if (expr->getType() == csl::Type::Complex)
        return expr->addition_own(copy());
    double value = expr->evaluateScalar();
    if (expr->isInteger())
        return intfraction_s(num + denom * value, denom);
    else if (expr->getType() == csl::Type::Float)
        return float_s(evaluateScalar() + value);
    else if (expr->getType() != csl::Type::IntFraction)
        CALL_SMERROR(CSLError::TypeError);

    // Fraction
    int t_num   = expr->getNum();
    int t_denom = expr->getDenom();

    return intfraction_s(num * t_denom + t_num * denom, denom * t_denom);
}

Expr IntFraction::division_own(const Expr &expr) const
{
    if (expr->getType() == csl::Type::Complex) {
        return copy() * GetComplexConjugate(expr)
               / (pow_s(GetComplexModulus(expr), CSL_2));
    }

    double value = expr->evaluateScalar();
    if (expr->isInteger()) // Integer
        return intfraction_s(num, denom * value);
    else if (expr->getType() == csl::Type::Float)
        return float_s(evaluateScalar() * 1. / value);
    else if (expr->getType() != csl::Type::IntFraction)
        CALL_SMERROR(CSLError::TypeError);

    // Fraction
    int t_num   = expr->getNum();
    int t_denom = expr->getDenom();

    return intfraction_s(num * t_denom, denom * t_num);
}

Expr IntFraction::exponentiation_own(const Expr &expr) const
{
    if (expr->getType() == csl::Type::Complex)
        return csl::make_shared<Pow, alloc_pow>(copy(), expr);

    double value = expr->evaluateScalar();
    if (expr->isInteger() and value > 0) // Integer
        return intfraction_s(pow(num, (int) value), pow(denom, int(value)));
    else if (expr->isInteger())
        return intfraction_s(pow(denom, (int) (-value)),
                             pow(num, (int) (-value)));
    else if (expr->getType() == csl::Type::Float)
        return float_s(pow(evaluateScalar(), value));
    else if (!csl::IsNumerical(expr))
        CALL_SMERROR(CSLError::TypeError);

    return csl::make_shared<Pow, alloc_pow>(intfraction_s(num, denom), expr);
}

optional<Expr> IntFraction::derive(Expr_info) const
{
    return CSL_0;
}
bool IntFraction::operator==(Expr_info expr) const
{
    if (expr == this)
        return true;
    if (Comparator::getDummyComparisonActive()) {
        if (int test = testDummy(expr); test != -1)
            return test;
    }
    if (expr->getPrimaryType() == csl::PrimaryType::Numerical) {
        if (expr->getType() == csl::Type::Complex) {
            if (expr->getImaginaryPart() != CSL_0)
                return false;
            auto real = (expr->getRealPart()).value_or(CSL_0);
            return (*this == real.get());
        }
        return (expr->evaluateScalar() == (num * 1. / denom));
    }

    return 0;
}

Expr float_s(long double value)
{
    if (abs(value) < abs(
            static_cast<long double>(std::numeric_limits<long long>::min()))
        && value == round(value))
        return int_s(value);
    return csl::make_shared<Float, alloc_float>(value);
}

Expr int_s(long long int value)
{
    if (value == 0)
        return CSL_0;
    if (value == 1)
        return CSL_1;
    if (value == -1)
        return CSL_M_1;
    if (value == 2)
        return CSL_2;
    if (value == -2)
        return CSL_M_2;
    return csl::make_shared<Integer, alloc_integer>(value);
}

Expr autonumber_s(long double value)
{
    return float_s(value);
}

Expr intfraction_s(long long int num, long long int denom)
{
    if (denom == 0)
        return CSL_INF;
    if (denom < 0) {
        num   = -num;
        denom = -denom;
    }
    if (num % denom == 0)
        return int_s(num / denom);
    if (num == 1) {
        if (denom == 2)
            return CSL_HALF;
        if (denom == 3)
            return CSL_THIRD;
    }
    if (num == -1) {
        if (denom == 2)
            return CSL_M_HALF;
        if (denom == 3)
            return CSL_M_THIRD;
    }

    return csl::make_shared<IntFraction, alloc_intfraction>(num, denom);
}

///////////////////////////////////////////////////
/*************************************************/
// Class Complex                                 //
/*************************************************/
///////////////////////////////////////////////////

Complex::Complex() : real(CSL_0), imag(CSL_0)
{
}

Complex::Complex(Expr t_real) : AbstractNumerical(), real(t_real), imag(CSL_0)
{
    checkNumerical(real);
    if (real->getType() == csl::Type::Complex)
        *this = Complex(GetRealPart(real), GetImaginaryPart(real));
}

Complex::Complex(Expr t_real, Expr t_imag)
    : AbstractNumerical(), real(t_real), imag(t_imag)
{
    checkNumerical(real);
    checkNumerical(imag);
    if (real->getType() == csl::Type::Complex
        or imag->getType() == csl::Type::Complex) {
        t_real = GetRealPart(real) - GetImaginaryPart(imag);
        t_imag = GetImaginaryPart(real) + GetRealPart(imag);
        *this  = Complex(t_real, t_imag);
    }
}

void Complex::checkNumerical(Expr const &expr) const
{
    CSL_ASSERT_SPEC(expr->getPrimaryType() == csl::PrimaryType::Numerical,
                    CSLError::TypeError,
                    "Expected numerical type in complex, "
                        + toString(expr->getType()) + " given.");
}

csl::Type Complex::getType() const
{
    return csl::Type::Complex;
}

void Complex::print(int mode, std::ostream &out) const
{
    if (mode > 1 and imag != CSL_0)
        out << "(";
    if (imag == CSL_0) {
        real->print(1, out);
    }
    else {
        real->print(1, out);
        out << " + i*";
        imag->print(1, out);
    }
    if (mode > 1 and imag != CSL_0)
        out << ")";
    if (mode == 0)
        out << endl;
}

void Complex::printLib(int mode, std::ostream &out) const
{
    if (mode > 1 and imag != CSL_0)
        out << "(";
    if (imag == CSL_0) {
        real->printLib(1, out);
    }
    else {
        out << libmacro::cplx << "(";
        real->printLib(1, out);
        out << ", ";
        imag->printLib(1, out);
        out << ")";
    }
    if (mode > 1 and imag != CSL_0)
        out << ")";
    if (mode == 0)
        out << endl;
}

void Complex::printCode(int, std::ostream &out) const
{
    out << "csl::complex_s(" << real << ", " << imag << ")";
}

std::string Complex::printLaTeX(int mode) const
{
    ostringstream sout;
    bool          hasImag    = imag != CSL_0;
    bool          realIsZero = IsNumerical(real) and real->evaluateScalar() == 0;
    if (mode >= 2 and hasImag)
        sout << "\\left(";
    if (!(realIsZero and hasImag))
        sout << real->printLaTeX(1);
    if (hasImag) {
        if (IsNumerical(imag) and imag->evaluateScalar() < 0) {
            sout << (realIsZero ? "-" : " - ");
            sout << (-imag)->printLaTeX(2) << "i";
        }
        else if (IsNumerical(imag)) {
            sout << (realIsZero ? "" : " + ");
            sout << imag->printLaTeX(2) << "i";
        }
        else {
            sout << (realIsZero ? "" : " + ") << "i\\,";
            sout << imag->printLaTeX(2);
        }
    }
    if (mode >= 2 and hasImag)
        sout << "\\right)";
    return sout.str();
}

long double Complex::evaluateScalar() const
{
    CSL_ASSERT_SPEC(false,
                    CSLError::ValueError,
                    "Cannot get value for a complex number. Use getRealPart() "
                    "instead.")
    return real->evaluateScalar();
}

std::optional<Expr> Complex::evaluate(csl::eval::mode) const
{
    return std::nullopt;
}

bool Complex::isReal() const
{
    return imag == CSL_0;
}

bool Complex::isPurelyImaginary() const
{
    return imag != CSL_0 and real == CSL_0;
}

std::optional<Expr> Complex::getRealPart() const
{
    return real;
}

Expr Complex::getImaginaryPart() const
{
    return imag;
}

std::optional<Expr> Complex::getComplexArgument() const
{
    if (imag == CSL_0)
        return (real->evaluateScalar() >= 0) ? CSL_0 : CSL_PI;
    if (real == CSL_0)
        return imag->evaluateScalar() < 0 ? -CSL_PI / 2 : CSL_PI / 2;
    return csl::make_shared<Angle>(real, imag);
}

std::optional<Expr> Complex::getComplexModulus() const
{
    return sqrt_s(real * real + imag * imag);
}

std::optional<Expr> Complex::getComplexConjugate() const
{
    if (imag == CSL_0)
        return real;
    return complex_s(real, -imag);
}

unique_Expr Complex::copy_unique() const
{
    return std::make_unique<Complex>(real, imag);
}

Expr Complex::refresh() const
{
    return complex_s(real, imag);
}

Expr Complex::multiplication_own(const Expr &expr, bool) const
{
    if (expr->getType() != csl::Type::Complex)
        return complex_s(real->multiplication_own(expr),
                         imag->multiplication_own(expr));

    Expr t_real = GetRealPart(expr);
    Expr t_imag = GetImaginaryPart(expr);
    return complex_s(real * t_real - imag * t_imag,
                     real * t_imag + imag * t_real);
}

Expr Complex::addition_own(const Expr &expr) const
{
    if (expr->getType() != csl::Type::Complex)
        return complex_s(real->addition_own(expr), imag);

    Expr t_real = GetRealPart(expr);
    Expr t_imag = GetImaginaryPart(expr);
    return complex_s(real + t_real, imag + t_imag);
}

Expr Complex::division_own(const Expr &expr) const
{
    if (expr->getType() != csl::Type::Complex) {
        return complex_s(real->division_own(expr), imag->division_own(expr));
    }

    return copy() * multiplication_own(GetComplexConjugate(expr))
           / pow_s(GetComplexModulus(expr), CSL_2);
}

Expr Complex::exponentiation_own(const Expr &expr) const
{
    if (!csl::IsNumerical(expr))
        CALL_SMERROR(CSLError::TypeError);
    if (expr->getType() == csl::Type::Complex)
        return csl::make_shared<Pow, alloc_pow>(copy(), expr);
    if (IsInteger(expr) and expr->evaluateScalar() >= 0) {
        auto  n   = static_cast<long long>(expr->evaluateScalar());
        Expr  res = CSL_1;
        for (long long i = 0; i < n; ++i)
            res = res * copy();
        return res;
    }
    csl::Expr arg = getComplexArgument().value();
    csl::Expr mod = getComplexModulus().value();
    arg *= expr;
    csl::Expr new_real, new_imag;
    if (mod->getPrimaryType() == csl::PrimaryType::Numerical) {
        new_real = mod->exponentiation_own(expr) * csl::cos_s(arg);
        new_imag = mod->exponentiation_own(expr) * csl::sin_s(arg);
    }
    else {
        new_real = csl::pow_s(mod, expr) * csl::cos_s(arg);
        new_imag = csl::pow_s(mod, expr) * csl::sin_s(arg);
    }
    if (csl::IsNumerical(new_real) && csl::IsNumerical(new_imag)) {
        auto res = complex_s(new_real, new_imag);
        return res;
    }
    else {
        auto res = new_real + CSL_I * new_imag;
        return res;
    }
}

std::optional<Expr> Complex::derive(Expr_info) const
{
    return CSL_0;
}

bool Complex::operator==(Expr_info expr) const
{
    return expr->getType() == csl::Type::Complex
           and expr->getImaginaryPart() == imag
           and expr->getRealPart().value() == real;
}

Expr complex_s(Expr const &real, Expr const &imag)
{
    if (imag == CSL_0)
        return real;
    return csl::make_shared<Complex, alloc_complex>(real, imag);
}

} // End of namespace csl
