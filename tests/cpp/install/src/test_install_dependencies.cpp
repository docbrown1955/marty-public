#include <gtest/gtest.h>

#include "testutility.h"
#include <marty.h>

#include <algorithm>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <filesystem>
#include <fstream>
#include <sstream>
#include <string>

using namespace csl;
using namespace mty;
namespace fs = std::filesystem;

namespace {

// Runs a shell command inside dir and returns its exit status.
int runIn(fs::path const &dir, std::string const &cmd)
{
    std::string full = "cd " + dir.string() + " && " + cmd;
    return std::system(full.c_str());
}

// Generates the library, replaces the stub driver with `driver`, then builds
// and runs it. `quad` selects the quadruple-precision C calculations.
// Returns the value printed on the MARTY_RESULT line.
double generateCompileRun(Library &lib, std::string const &driver, bool quad)
{
    lib.print();
    fs::path dir = fs::absolute(fs::path("install_libs") / lib.getName());
    std::ofstream(dir / "script" / ("example_" + lib.getName() + ".cpp")) << driver;

    std::string make = quad ? "make QUAD=1" : "make";
    EXPECT_EQ(runIn(dir, make + " > make.log 2>&1"), 0) << "see " << dir / "make.log";
    EXPECT_EQ(runIn(dir, "build/bin/example_" + lib.getName() + ".x > result.txt"), 0);

    std::ifstream in(dir / "result.txt");
    std::string   line;
    while (std::getline(in, line)) {
        std::string const tag = "MARTY_RESULT ";
        if (line.rfind(tag, 0) == 0)
            return std::stod(line.substr(tag.size()));
    }
    ADD_FAILURE() << "No MARTY_RESULT line in " << dir / "result.txt";
    return 0.;
}

// Shared model for all install tests: a real cubic scalar phi (coupling g,
// mass m_1) and a real scalar chi (mass m_2 = 2 m_1) coupled to phi through h.
void buildModel(Model &model)
{
    Particle phi = scalarboson_s("phi", model);
    Particle chi = scalarboson_s("chi", model);
    phi->setSelfConjugate(true);
    chi->setSelfConjugate(true);
    model.addParticle(phi);
    model.addParticle(chi);
    Expr m1 = constant_s("m_1");
    model.addBosonicMass(phi, m1);
    model.addBosonicMass(chi, 2 * m1);
    model.addLagrangianTerm(-constant_s("g") * phi() * phi() * phi() / 6);
    model.addLagrangianTerm(-constant_s("h") * phi() * chi() * chi() / 2);
    model.refresh();
}

// Squared amplitude of phi -> chi chi, at tree level or one loop.
Expr squaredAmplitude(Model &model, Order order)
{
    mty::option::decomposeInOperators = false;
    Particle phi = model.getParticle("phi");
    Particle chi = model.getParticle("chi");
    auto     amp = model.computeAmplitude(order, {Incoming(phi), Outgoing(chi), Outgoing(chi)});
    return model.computeSquaredAmplitude(amp);
}

} // namespace

// Quadruple precision: x^2/(1+x) with x = 1e-20 is about 1e-40. Evaluated in
// double precision, 1/(1+x) - 1 + x collapses to 1e-20 instead.
TEST(install_quad, quadruple_precision_cancellation)
{
#if !MARTY_QUADRUPLE_ENABLED
    GTEST_SKIP() << "Quadruple precision requires GNU C and C++ compilers";
#endif
    mty::Library lib("installquad", "install_libs");
    lib.setQuadruplePrecision(true);
    lib.cleanExistingSources();
    Expr x = constant_s("x");
    lib.addFunction("cancel", 1 / (1 + x) - 1 + x);
    defineLibPath(lib);

    std::string driver = R"(
#include "installquad.h"
#include <cstdio>
using namespace installquad;
int main() {
    param_t params;
    params.x = 1e-20;
    std::printf("MARTY_RESULT %.17g\n", cancel(params).real());
}
)";
    double value = generateCompileRun(lib, driver, true);
    // Quadruple epsilon is about 1e-34; double precision would return about 1e-20.
    EXPECT_NEAR(value, 1e-40, 1e-33);
}

// Spectrum: m_chi = 2 m_1 is computed by updateSpectrum().
TEST(install_gsl, spectrum_mass_from_m1)
{
    Model model({});
    buildModel(model);
    mty::Library lib("installgsl", "install_libs");
    lib.cleanExistingSources();
    lib.generateSpectrum(model);
    defineLibPath(lib);

    std::string driver = R"(
#include "installgsl.h"
#include <cstdio>
using namespace installgsl;
int main() {
    param_t params;
    params.m_1 = 3.;
    updateSpectrum(params);
    std::printf("MARTY_RESULT %.17g\n", params.m_chi.get());
}
)";
    double value = generateCompileRun(lib, driver, false);
    EXPECT_NEAR(value, 6., 1e-12);
}

// Tree-level squared amplitude of phi -> chi chi: it is |h|^2.
TEST(install_loop, tree_level_squared_amplitude)
{
    Model model({});
    buildModel(model);
    Expr sq = squaredAmplitude(model, Order::TreeLevel);

    mty::Library lib("installtree", "install_libs");
    lib.cleanExistingSources();
    lib.addFunction("tree_sq", sq);
    defineLibPath(lib);

    std::string driver = R"(
#include "installtree.h"
#include <cstdio>
using namespace installtree;
int main() {
    param_t params;
    params.h = 3.;
    std::printf("MARTY_RESULT %.17g\n", tree_sq(params).real());
}
)";
    double value = generateCompileRun(lib, driver, false);
    // The factor 1/2 is the combinatorial factor of the two identical chi legs.
    EXPECT_NEAR(value, 4.5, 1e-12);
}

// One-loop squared amplitude of phi -> chi chi at m_chi = 2 m_1.
TEST(install_loop, one_loop_squared_amplitude)
{
    Model model({});
    buildModel(model);
    Expr sq = squaredAmplitude(model, Order::OneLoop);

    mty::Library lib("installloop", "install_libs");
    lib.cleanExistingSources();
    lib.addFunction("loop_sq", sq);
    defineLibPath(lib);

    std::string driver = R"(
#include "installloop.h"
#include <cstdio>
using namespace installloop;
int main() {
    param_t params;
    params.g = 1.;
    params.h = 3.;
    params.m_1 = 1.;
    params.m_chi = 2.;
    params.s_12 = -3.;
    params.reg_prop = 1.;
    std::printf("MARTY_RESULT %.17g\n", loop_sq(params).real());
}
)";
    double value = generateCompileRun(lib, driver, false);
    EXPECT_TRUE(std::isfinite(value));
    // Reference value at m_chi = 2 (m_1 = 1, m_2 = 2 m_1).
    EXPECT_NEAR(value, 0.0432900086685, 1e-10);
}

// One-loop squared amplitude in quadruple precision, with m_chi from the spectrum.
TEST(install_combined, loop_quad_with_spectrum)
{
#if !MARTY_QUADRUPLE_ENABLED
    GTEST_SKIP() << "Quadruple precision requires GNU C and C++ compilers";
#endif
    Model model({});
    buildModel(model);
    Expr sq = squaredAmplitude(model, Order::OneLoop);

    mty::Library lib("installcombined", "install_libs");
    lib.setQuadruplePrecision(true);
    lib.cleanExistingSources();
    lib.generateSpectrum(model);
    lib.addFunction("loop_sq", sq);
    defineLibPath(lib);

    std::string driver = R"(
#include "installcombined.h"
#include <cstdio>
using namespace installcombined;
int main() {
    param_t params;
    params.g = 1.;
    params.h = 3.;
    params.m_1 = 1.;
    params.s_12 = -3.;
    params.reg_prop = 1.;
    // Start from an m_chi that differs from the spectrum value, so the result
    // only matches the reference if updateSpectrum() sets m_chi = 2 m_1.
    params.m_chi = 6.;
    updateSpectrum(params);
    std::printf("MARTY_RESULT %.17g\n", loop_sq(params).real());
}
)";
    double value = generateCompileRun(lib, driver, true);
    EXPECT_TRUE(std::isfinite(value));
    // Same reference as install_loop.one_loop_squared_amplitude (m_chi = 2).
    EXPECT_NEAR(value, 0.0432900086685, 1e-10);
}
