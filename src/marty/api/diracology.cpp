#include "diracology.h"
#include "marty/api/common/error.h"
#include "marty/core/diracology.h"
#include "marty/sgl/cslconverter.h"
#include "marty/sgl/sgl.h"
#include "marty/sgl/sgloptions.h"

#include <cmath>
#include <iostream>
#include <map>
#include <set>
#include <string>

namespace mty::api::diracology {

namespace {

void requireNonNegative(int index, char const *role)
{
    if (index < 0) {
        throw ValueError(std::string(role) + " must be non-negative, got "
                         + std::to_string(index));
    }
}

// Translates the algebra core's GammaAPIError into the typed ValueError.
template <class F>
auto translateFierzErrors(F &&f) -> decltype(f())
{
    try {
        return f();
    }
    catch (GammaAPIError const &ex) {
        throw ValueError(ex.what());
    }
}

} // namespace

class IndexManager {

  public:
    static csl::Index getMinkoIndex(int mu);
    static csl::Index getDiracIndex(int mu);
    static Expr       renameIndices(Expr expr);

    static bool isMinkoIndexName(std::string_view indexName);

  private:
    IndexManager() = delete;
    static std::string createDiracIndexName(int mu);
    static std::string createMinkoIndexName(int mu);
    static void        renameIndicesImpl(Expr                             &expr,
                                         std::map<csl::Index, csl::Index> &renaming,
                                         std::set<int> &goodIndices);

    static constexpr char                   minkoIndexPrefix = 'm';
    static constexpr char                   diracIndexPrefix = 'd';
    static inline std::map<int, csl::Index> diracIndices     = {};
    static inline std::map<int, csl::Index> minkoIndices     = {};
};

Expr DMinko()
{
    const static Expr D = sgl::cslexpr_s(sgl::DMinko);
    return D;
}

Expr imaginaryUnit()
{
    const static Expr ii = sgl::cslexpr_s(CSL_I);
    return ii;
}

void keepSymbolic4D(bool symbolic)
{
    sgl::option::keepEvanescentOperators = symbolic;
}

Expr g(int mu, int nu)
{
    return sgl::metricindex_s(IndexManager::getMinkoIndex(mu),
                              IndexManager::getMinkoIndex(nu));
}

Expr eps(int mu, int nu, int rho, int sig)
{
    return sgl::epsilonindex_s(IndexManager::getMinkoIndex(mu),
                               IndexManager::getMinkoIndex(nu),
                               IndexManager::getMinkoIndex(rho),
                               IndexManager::getMinkoIndex(sig));
}

Expr gamma(int mu)
{
    return sgl::gammaindex_s(IndexManager::getMinkoIndex(mu));
}

Expr gamma(int mu, int nu)
{
    return sgl::gammaindex_s(
        {IndexManager::getMinkoIndex(mu), IndexManager::getMinkoIndex(nu)});
}

Expr gamma5()
{
    return sgl::gammaindex_s(5);
}

Expr P_L()
{
    return sgl::gammaindex_s(6);
}

Expr P_R()
{
    return sgl::gammaindex_s(7);
}

Expr C()
{
    return sgl::gammaindex_s(8);
}

Expr current(std::vector<Expr> const &gammas, int iLeft, int iRight)
{
    return sgl::indexchain_s(gammas,
                             IndexManager::getDiracIndex(iLeft),
                             IndexManager::getDiracIndex(iRight));
}

Expr trace(std::vector<Expr> const &gammas)
{
    return simplified(current(gammas, 0, 0));
}

Expr relative_chain_order(Expr expr)
{
    auto mustSwap = [](Expr const &l, Expr const &r) {
        auto lchain = dynamic_cast<sgl::IndexChain const *>(l.get());
        auto rchain = dynamic_cast<sgl::IndexChain const *>(r.get());
        if (!lchain || !rchain) {
            return false;
        }
        auto [al, bl] = lchain->getBorderIndices();
        auto [ar, br] = rchain->getBorderIndices();
        return csl::IndexStructure({ar, br}) < csl::IndexStructure({al, bl});
    };
    if (dynamic_cast<sgl::Prod const *>(expr.get())) {
        for (std::size_t i = 0; i != expr->size(); ++i) {
            for (std::size_t j = i + 1; j < expr->size(); ++j) {
                if (mustSwap(expr->argument(i), expr->argument(j))) {
                    std::swap(expr->argument(i), expr->argument(j));
                }
            }
        }
    }
    else {
        for (std::size_t i = 0; i != expr->size(); ++i) {
            relative_chain_order(expr->argument(i));
        }
    }
    return expr;
}

Expr simplified(Expr const &expr)
{
    Expr res   = sgl::DeepCopy(expr);
    Expr clean = IndexManager::renameIndices(
        relative_chain_order(sgl::CSLSimplified(sgl::Simplified(res, false))));
    return IndexManager::renameIndices(
        sgl::Simplified(sgl::DeepRefreshed(clean), false));
}

// A single OrderChains + Simplify pass is not idempotent (anticommutation can
// create new out-of-order chains), so the pass is repeated until it reaches a
// fixed point. The bound guards against non-terminating rewrites.
Expr ordered(Expr const &expr)
{
    constexpr int maxPasses = 10;
    Expr          current   = expr;
    for (int pass = 0; pass < maxPasses; ++pass) {
        Expr res = sgl::DeepCopy(current);
        sgl::OrderChains(res);
        Expr next = IndexManager::renameIndices(
            relative_chain_order(simplified(res)));
        if (sgl::sgl_to_csl(next, mty::defaultSGLTensorSet())
            == sgl::sgl_to_csl(current, mty::defaultSGLTensorSet())) {
            return next;
        }
        current = next;
    }
    return current;
}

Expr project(Expr const &expr, FierzBasis basis)
{
    Expr res = sgl::DeepCopy(expr);
    sgl::transform<sgl::IndexChain>(res, [&](sgl::GExpr &el) {
        auto current = sgl::ConvertTo<sgl::IndexChain>(el);
        if (!current->isOnBasis(basis == FierzBasis::Chiral)) {
            auto transfo
                = current->projectOnBasis(basis == FierzBasis::Chiral);
            if (transfo) {
                el = transfo.value();
                return true;
            }
        }
        return false;
    });
    return simplified(res);
}

std::pair<Expr, sgl::IndexChain const *> getIndexChainAssert(Expr const &expr);

static Expr
applySingleFierz(Expr const &chain1, Expr const &chain2, FierzBasis basis)
{
    auto [fl, left]  = getIndexChainAssert(chain1);
    auto [fr, right] = getIndexChainAssert(chain2);
    return fl * fr
           * IndexManager::renameIndices(
               project(simplified(left->applyGeneralFierz(
                           *right, basis == FierzBasis::Chiral)),
                       basis));
}

static Expr
applyDoubleFierz(Expr const &chain1, Expr const &chain2, FierzBasis basis)
{
    auto [fl, left]  = getIndexChainAssert(chain1);
    auto [fr, right] = getIndexChainAssert(chain2);
    return fl * fr
           * IndexManager::renameIndices(
               project(simplified(left->applyGeneralFierzTwice(
                           *right, basis == FierzBasis::Chiral)),
                       basis));
}

FierzResult
singleFierz(Expr const &chain1, Expr const &chain2, FierzBasis basis)
{
    return translateFierzErrors([&] {
        // lhs is copied first: the Fierz rearrangement may modify its inputs.
        Expr lhs = sgl::DeepCopy(chain1) * sgl::DeepCopy(chain2);
        return FierzResult{applySingleFierz(chain1, chain2, basis), lhs};
    });
}

FierzResult
doubleFierz(Expr const &chain1, Expr const &chain2, FierzBasis basis)
{
    return translateFierzErrors([&] {
        Expr lhs = sgl::DeepCopy(chain1) * sgl::DeepCopy(chain2);
        return FierzResult{applyDoubleFierz(chain1, chain2, basis), lhs};
    });
}

std::pair<Expr, sgl::IndexChain const *> getIndexChainAssert(Expr const &expr)
{
    if (!expr.get()) {
        throw GammaAPIError("Invalid expression error (null).");
    }
    auto ptr = dynamic_cast<sgl::IndexChain const *>(expr.get());
    if (!ptr) {
        if (auto prod = dynamic_cast<sgl::Prod const *>(expr.get());
            !prod || prod->size() != 2) {
            throw GammaAPIError("Expression given is not a pure gamma-index "
                                "current: ",
                                expr);
        }
        else {
            auto expr
                = dynamic_cast<sgl::CSLExpr const *>(prod->argument(0).get());
            auto current = dynamic_cast<sgl::IndexChain const *>(
                prod->argument(1).get());
            if (!expr || !current) {
                throw GammaAPIError("Expression given is not a pure "
                                    "gamma-index "
                                    "current: ",
                                    expr);
            }
            return {expr->copy(), current};
        }
    }
    return {sgl::cslexpr_s(CSL_1), ptr};
}

////
// Standard printing
////

std::string generateString(Expr const &expr)
{
    std::ostringstream sout;
    sout << expr;
    return sout.str();
}

////
// Latex conversion
////

struct LatexGenerationInfo {
    int  precedence;
    bool aligned;
};

static std::string generateLatexImpl(Expr const         &expr,
                                     LatexGenerationInfo info);

static std::string generateLatex(csl::Expr const &expr)
{
    return expr->printLaTeX(0);
}

// True if the leading coefficient is negative, e.g. -2 or -D.
static bool hasNegativeCoefficient(csl::Expr const &factor)
{
    csl::Expr coef = factor->getNumericalFactor();
    return csl::IsNumerical(coef) && coef->evaluateScalar() < 0;
}

static std::string generateLatex(sgl::Sum const     *func,
                                 LatexGenerationInfo info)
{
    std::string res;
    bool        add_paren = (info.precedence == 1);
    if (add_paren) {
        res += "\\bigg(";
    }
    bool        printNextNegative = false;
    std::string alignSep          = (!info.aligned ? "\\\\&" : "");
    info.aligned                  = true;
    for (std::size_t i = 0; i != func->size(); ++i) {
        auto childInfo  = info;
        info.precedence = 0;
        if (printNextNegative) {
            res += generateLatexImpl(-func->argument(i), childInfo);
        }
        else {
            res += generateLatexImpl(func->argument(i), childInfo);
        }
        if (i + 1 < func->size()) {
            if (hasNegativeCoefficient(func->argument(i + 1)->getFactor())) {
                res += alignSep + " - ";
                printNextNegative = true;
            }
            else {
                res += alignSep + " + ";
                printNextNegative = false;
            }
        }
    }
    if (add_paren) {
        res += "\\bigg)";
    }
    return res;
}

static std::string generateLatex(sgl::AbstractMultiFunction const *func,
                                 std::string const                &sep,
                                 LatexGenerationInfo               info)
{
    std::string res;
    for (std::size_t i = 0; i != func->size(); ++i) {
        auto childInfo  = info;
        info.precedence = 1;
        res += generateLatexImpl(func->argument(i), childInfo);
        if (!sep.empty() && i + 1 < func->size()) {
            res += sep;
        }
    }
    return res;
}

static std::string generateLatex(csl::Index const &index)
{
    std::string_view name = index.getName();
    return "\\mu_{" + std::string(name.begin() + 1, name.end()) + "}";
}

static std::string generateLatex(std::vector<csl::Index> const &indices)
{
    std::string res;
    for (const auto &index : indices) {
        res += generateLatex(index);
    }
    return res;
}

static std::string generateLatex(sgl::GammaIndex const *index)
{
    if (index->isDelta()) {
        return "";
    }
    if (index->isGamma5()) {
        return "\\gamma^{5}";
    }
    if (index->isGammaMu()) {
        return "\\gamma^{" + generateLatex(index->indices()) + "}";
    }
    if (index->isSigma()) {
        return "\\gamma^{" + generateLatex(index->indices()) + "}";
    }
    if (index->isP_L()) {
        return "P_L";
    }
    if (index->isP_R()) {
        return "P_R";
    }
    if (index->isC()) {
        return "C";
    }
    throw GammaAPIError(
        "Gamma index ", index->copy(), " is invalid for latex printing.");
}

static std::string generateLatex(sgl::MetricIndex const *index)
{
    return "g^{" + generateLatex(index->indices()) + "}";
}

static std::string generateLatex(sgl::EpsilonIndex const *index)
{
    return "\\epsilon^{" + generateLatex(index->indices()) + "}";
}

static std::string generateLatex(sgl::IndexChain const *current)
{
    const auto [a, b] = current->getBorderIndices();
    std::string body  = generateLatex(current, "", {});
    if (body.empty()) {
        body = "\\mathbb{1}";
    }
    if (a != b) {
        std::string_view a_str = a.getName();
        std::string_view b_str = b.getName();
        std::string      indexString
            = std::string(a_str.begin() + 1, a_str.end())
              + std::string(b_str.begin() + 1, b_str.end());
        return "\\left(" + body + "\\right)_{" + indexString + "}";
    }
    else {
        return "\\mathrm{Tr}\\left(" + body + "\\right)";
    }
}

static std::string generateLatexImpl(Expr const         &expr,
                                     LatexGenerationInfo info)
{
    if (auto p = dynamic_cast<sgl::Sum const *>(expr.get()); p) {
        if (info.aligned) {
            return generateLatex(p, info);
        }
        return "&" + generateLatex(p, info);
    }
    if (auto p = dynamic_cast<sgl::Prod const *>(expr.get()); p) {
        return generateLatex(p, "", info);
    }
    if (auto p = dynamic_cast<sgl::IndexChain const *>(expr.get()); p) {
        return generateLatex(p);
    }
    if (auto p = dynamic_cast<sgl::GammaIndex const *>(expr.get()); p) {
        return generateLatex(p);
    }
    if (auto p = dynamic_cast<sgl::MetricIndex const *>(expr.get()); p) {
        return generateLatex(p);
    }
    if (auto p = dynamic_cast<sgl::EpsilonIndex const *>(expr.get()); p) {
        return generateLatex(p);
    }
    if (auto p = dynamic_cast<sgl::CSLExpr const *>(expr.get()); p) {
        // A sum used as a scalar factor needs its own parentheses.
        return csl::IsSum(p->expr()) ? p->expr()->printLaTeX(2)
                                     : generateLatex(p->expr());
    }
    throw GammaAPIError(
        "Expression ", expr, " is invalid for latex printing.");
}

// Factors of a product, each index chain counting for its gammas.
static std::size_t displaySize(sgl::Prod const *prod)
{
    std::size_t size = prod->size();
    for (std::size_t i = 0; i != prod->size(); ++i) {
        if (auto chain
            = dynamic_cast<sgl::IndexChain const *>(prod->argument(i).get())) {
            size += chain->size();
        }
    }
    return size;
}

// Display size of a sum term: products by their factors, chains by their
// gammas.
static std::size_t termDisplaySize(Expr const &term)
{
    if (auto prod = dynamic_cast<sgl::Prod const *>(term.get())) {
        return displaySize(prod);
    }
    if (auto chain = dynamic_cast<sgl::IndexChain const *>(term.get())) {
        return chain->size();
    }
    return 1;
}

// A sum is broken over lines only when it has many terms and long terms.
static bool isLargeSum(sgl::Sum const *sum)
{
    constexpr std::size_t maxTerms   = 3;
    constexpr std::size_t maxFactors = 4;
    if (sum->size() <= maxTerms) {
        return false;
    }
    for (std::size_t i = 0; i != sum->size(); ++i) {
        if (termDisplaySize(sum->argument(i)) > maxFactors) {
            return true;
        }
    }
    return false;
}

std::string generateLatex(Expr const &expr)
{
    if (auto p = dynamic_cast<sgl::Sum const *>(expr.get());
        p && isLargeSum(p)) {
        return "\\begin{aligned}"
               + generateLatexImpl(expr, LatexGenerationInfo{0, false})
               + "\\end{aligned}";
    }
    return generateLatexImpl(expr, LatexGenerationInfo{0, true});
}

////
// IndexManager implementation
////

csl::Index IndexManager::getMinkoIndex(int mu)
{
    requireNonNegative(mu, "Lorentz index");
    auto pos = minkoIndices.find(mu);
    if (pos == minkoIndices.end()) {
        minkoIndices[mu]
            = csl::Index(createMinkoIndexName(mu), &csl::Minkowski);
    }
    return minkoIndices[mu];
}

csl::Index IndexManager::getDiracIndex(int mu)
{
    requireNonNegative(mu, "Dirac index");
    auto pos = diracIndices.find(mu);
    if (pos == diracIndices.end()) {
        diracIndices[mu] = csl::Index(createDiracIndexName(mu), &mty::dirac4);
    }
    return diracIndices[mu];
}

std::string IndexManager::createMinkoIndexName(int mu)
{
    return IndexManager::minkoIndexPrefix + std::to_string(mu);
}

std::string IndexManager::createDiracIndexName(int mu)
{
    return IndexManager::diracIndexPrefix + std::to_string(mu);
}

bool IndexManager::isMinkoIndexName(std::string_view indexName)
{
    if (indexName.empty()) {
        return false;
    }
    return indexName[0] == IndexManager::minkoIndexPrefix
           && std::any_of(indexName.begin() + 1, indexName.end(), [](char c) {
                  return isdigit(c);
              });
}

Expr IndexManager::renameIndices(Expr expr)
{
    std::map<csl::Index, csl::Index> renaming;
    std::set<int>                    goodIndices;
    IndexManager::renameIndicesImpl(expr, renaming, goodIndices);
    int maxIndex = 1;
    for (auto &[oldIndex, newIndex] : renaming) {
        while (goodIndices.find(maxIndex) != goodIndices.end()) {
            ++maxIndex;
        }
        if (newIndex == csl::Index{}) {
            newIndex = IndexManager::getMinkoIndex(maxIndex++);
        }
        expr->replace(oldIndex, newIndex);
        expr->replace(+oldIndex, +newIndex);
    }
    return expr;
}

void IndexManager::renameIndicesImpl(
    Expr                             &expr,
    std::map<csl::Index, csl::Index> &renaming,
    std::set<int>                    &goodIndices)
{
    for (std::size_t i = 0; i != expr->size(); ++i) {
        IndexManager::renameIndicesImpl(
            expr->argument(i), renaming, goodIndices);
    }
    if (dynamic_cast<sgl::AbstractGeneralizedIndex const *>(expr.get())) {
        for (csl::Index const &i : expr->indices()) {
            if (i.getType() == cslIndex::Type::Fixed) {
                continue;
            }
            if (auto pos = renaming.find(i); pos == renaming.end()) {
                if (IndexManager::isMinkoIndexName(i.getName())) {
                    goodIndices.insert(std::atoi(i.getName().data() + 1));
                }
                else {
                    // Ensure we use only lower indices in the map
                    renaming[-i] = csl::Index{};
                }
            }
        }
    }
}

std::size_t size(Expr const &expr)
{
    return expr->size();
}

Expr argument(Expr const &expr, std::size_t i)
{
    if (i >= expr->size()) {
        throw LookupError("Index " + std::to_string(i)
                          + " is out of range of expression of size "
                          + std::to_string(expr->size()));
    }
    return expr->argument(i);
}

bool equals(Expr const &a, Expr const &b)
{
    return sgl::sgl_to_csl(a, mty::defaultSGLTensorSet())
           == sgl::sgl_to_csl(b, mty::defaultSGLTensorSet());
}

bool less(Expr const &a, Expr const &b)
{
    return sgl::sgl_to_csl(a, mty::defaultSGLTensorSet())
           < sgl::sgl_to_csl(b, mty::defaultSGLTensorSet());
}

Expr deepCopy(Expr const &expr)
{
    return sgl::DeepCopy(expr);
}

bool equalsCoefficient(Expr const &expr, Coefficient const &coefficient)
{
    return sgl::sgl_to_csl(expr, mty::defaultSGLTensorSet()) == coefficient;
}

Coefficient fromInt(long value)
{
    return csl::Expr(value);
}

Coefficient fromRational(long numerator, long denominator)
{
    if (denominator == 0) {
        throw ValueError("rational denominator must be non-zero");
    }
    return csl::Expr(numerator) / csl::Expr(denominator);
}

Coefficient fromDouble(double value)
{
    if (!std::isfinite(value)) {
        throw ValueError("coefficient must be finite, got "
                         + std::to_string(value));
    }
    return csl::Expr(value);
}

Expr scale(Expr const &expr, Coefficient const &coefficient)
{
    return coefficient * expr;
}

ScopedSymbolicDimension::ScopedSymbolicDimension(bool keepSymbolic)
    : _previous(sgl::option::keepEvanescentOperators)
{
    keepSymbolic4D(keepSymbolic);
}

ScopedSymbolicDimension::~ScopedSymbolicDimension()
{
    keepSymbolic4D(_previous);
}

ScopedEpsilonIndexOrdering::ScopedEpsilonIndexOrdering(bool order)
    : _previous(sgl::option::orderEspilonIndices)
{
    sgl::option::orderEspilonIndices = order;
}

ScopedEpsilonIndexOrdering::~ScopedEpsilonIndexOrdering()
{
    sgl::option::orderEspilonIndices = _previous;
}

} // namespace mty::api::diracology
