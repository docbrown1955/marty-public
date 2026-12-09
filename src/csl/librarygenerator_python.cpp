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
// along with MARTY.  If not, see <http://www.gnu.org/licenses/>.

/**
 * @file librarygenerator_python.cpp
 * @brief Python binding writer of the library generator.
 *
 * The binding is a ctypes module that calls the explicit C functions of the
 * C core (c_<name>_explicit). It only converts Python values and checks that
 * the parameters used by a function are set. It holds no numerical logic.
 */

#include "libraryfunction.h"
#include "librarygenerator.h"
#include "librarygroup.h"
#include <algorithm>
#include <cctype>

namespace csl {

namespace {

struct PythonBinding {
    LibFunction const *function;
    bool               complexReturn;
};

bool isComplexParameter(LibParameter const &p)
{
    return p.ctype == LibraryGenerator::ccomplexUsing;
}

// Puts each sentence of a description on its own line, indented as the
// surrounding docstring block.
std::string splitSentences(std::string const &text, std::string const &indent)
{
    std::string out;
    for (size_t i = 0; i < text.size(); ++i) {
        out += text[i];
        if (text[i] == '.' && i + 1 < text.size() && text[i + 1] == ' ') {
            out += "\n" + indent;
            ++i;
        }
    }
    return out;
}

std::string paramsSummary(std::string const &indent)
{
    return splitSentences("Library parameters. Unset fields are None; a "
                          "function checks only the fields it uses.",
                          indent);
}

std::string paramDescription(std::string const &name)
{
    if (name == "Finite")
        return "Flag, 0 or 1. 1 makes loop functions return their finite "
               "part, 0 their infinite part.";
    if (name == "reg_prop")
        return "Regulator of the propagators, use when a ratio X/X is not "
               "symbolically simplified and X goes to 0 (X being a "
               "propagator).";
    bool isScalarProduct
        = name.size() > 2 && name.compare(0, 2, "s_") == 0
          && std::all_of(name.begin() + 2, name.end(), [](unsigned char c) {
                 return std::isdigit(c);
             });
    if (isScalarProduct)
        return "Scalar product p_i.p_j of two external momenta, s_ij = "
               "p_i.p_j, with the leg numbers written after s_.";
    return "Model input parameter.";
}

// Attributes section of the Params structure, shared by its docstring and
// by the module docstring.
std::string attributesDoc(std::vector<std::string> const &names,
                          std::vector<std::string> const &complexNames)
{
    std::string doc = "    Attributes\n    ----------";
    for (auto const &n : names) {
        bool isComplex = std::find(complexNames.begin(), complexNames.end(), n)
                         != complexNames.end();
        doc += "\n    " + n + " : " + (isComplex ? "complex" : "float")
               + "\n        "
               + splitSentences(paramDescription(n), "        ");
    }
    return doc;
}

std::string functionSignature(LibFunction const &f, bool complexReturn)
{
    auto const &params = f.getParameters();
    std::string sig    = f.getName() + "(params: Optional[Params] = None";
    for (size_t i = 0; i != params.size(); ++i)
        sig += (i ? ", " : ", *, ") + params[i].name + ": Optional["
               + (isComplexParameter(params[i]) ? "complex" : "float")
               + "] = None";
    sig += std::string(") -> ") + (complexReturn ? "complex" : "float");
    return sig;
}

// Docstring block of a function, indented as the body of a def.
std::string functionDoc(LibFunction const &f, bool complexReturn)
{
    std::string doc = "    Evaluate " + f.getName() + ", returning a "
                      + (complexReturn ? "complex" : "float")
                      + " value.\n\n    Parameters\n    ----------\n"
                        "    params : Params, optional\n        Parameter "
                        "set.\n        "
                        "Keyword arguments take precedence over its fields.";
    for (auto const &p : f.getParameters())
        doc += "\n    " + p.name + " : "
               + (isComplexParameter(p) ? "complex" : "float") + "\n        "
               + splitSentences(paramDescription(p.name), "        ");
    return doc;
}

} // namespace

void LibraryGenerator::printPython() const
{
    std::vector<PythonBinding> bindings;
    std::vector<std::string>   paramNames;
    std::vector<std::string>   complexNames;
    auto contains = [](std::vector<std::string> const &names,
                       std::string const              &name) {
        return std::find(names.begin(), names.end(), name) != names.end();
    };
    for (const auto &g : groups) {
        if (g->empty())
            continue;
        for (const auto &f : g->getFunctions()) {
            bindings.push_back({&f, g->hasComplexReturn()});
            for (const auto &p : f.getParameters()) {
                if (!contains(paramNames, p.name))
                    paramNames.push_back(p.name);
                if (isComplexParameter(p) && !contains(complexNames, p.name))
                    complexNames.push_back(p.name);
            }
        }
    }
    for (const auto &p : cParamFields) {
        if (!contains(paramNames, p.name))
            paramNames.push_back(p.name);
        if (isComplexParameter(p) && !contains(complexNames, p.name))
            complexNames.push_back(p.name);
    }

    std::string moduleDoc = "Python binding of the MARTY library " + name
                            + ". Generated by MARTY, do not edit.\n\n"
                              "Each function takes its inputs as keyword "
                              "arguments, or from the "
                              "fields of a Params object.\n"
                              "Keyword arguments take precedence.\n"
                              "A function raises ValueError if a parameter it "
                              "uses is not set.\n\n"
                              "Params\n------\n"
                            + paramsSummary("") + "\n\n"
                            + attributesDoc(paramNames, complexNames)
                            + "\n\n"
                              "Functions\n---------\n";
    for (const auto &b : bindings)
        moduleDoc += functionSignature(*b.function, b.complexReturn) + "\n"
                     + functionDoc(*b.function, b.complexReturn) + "\n\n";

    file py(srcPathPy() + "/" + regLibName() + ".py");
    py << "\"\"\"" << moduleDoc << "\"\"\"\n\n"
       << R"PY(import ctypes
import os
from dataclasses import dataclass
from typing import Optional

_LIBRARY = ctypes.CDLL(os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                    os.pardir, os.pardir, "build", "lib", "lib)PY"
       << regLibName() << R"PY(.so"))


class _Complex(ctypes.Structure):
    _fields_ = [("real", ctypes.c_double), ("imag", ctypes.c_double)]


@dataclass
class Params:
    """)PY"
       << paramsSummary("    ") << R"PY(

)PY" << attributesDoc(paramNames, complexNames)
       << R"PY(
    """
)PY";
    for (const auto &p : paramNames)
        py << "    " << p << ": Optional["
           << (contains(complexNames, p) ? "complex" : "float")
           << "] = None\n";
    py << R"PY(


def _collect(function, names, params, keywords, complex_names):
    values = []
    for name in names:
        value = keywords[name]
        if value is None and params is not None:
            value = getattr(params, name)
        if value is None:
            raise ValueError(f"{function}: parameter '{name}' is not set")
        if name in complex_names:
            value = complex(value)
            values.append(_Complex(value.real, value.imag))
        else:
            values.append(float(value))
    return values
)PY";

    for (const auto &b : bindings) {
        LibFunction const               &f      = *b.function;
        std::string const                pyName = f.getName();
        std::string const                cName  = "_" + pyName;
        std::vector<LibParameter> const &params = f.getParameters();

        py << "\n\n" << cName << " = _LIBRARY.c_" << pyName << "_explicit\n";
        py << cName << ".argtypes = [";
        for (size_t i = 0; i != params.size(); ++i)
            py << (i ? ", " : "")
               << (isComplexParameter(params[i]) ? "_Complex"
                                                 : "ctypes.c_double");
        py << "]\n";
        py << cName << ".restype = "
           << (b.complexReturn ? "_Complex" : "ctypes.c_double") << "\n\n\n";

        py << "def " << functionSignature(f, b.complexReturn)
           << ":\n    \"\"\"" << functionDoc(f, b.complexReturn).substr(4)
           << "\n    \"\"\"\n";
        py << "    values = _collect(\"" << pyName << "\", [";
        for (size_t i = 0; i != params.size(); ++i)
            py << (i ? ", " : "") << '"' << params[i].name << '"';
        py << "], params, {";
        for (size_t i = 0; i != params.size(); ++i)
            py << (i ? ", " : "") << '"' << params[i].name
               << "\": " << params[i].name;
        py << "}, [";
        for (size_t i = 0; i != params.size(); ++i)
            if (isComplexParameter(params[i]))
                py << '"' << params[i].name << "\", ";
        py << "])\n";
        if (b.complexReturn) {
            py << "    result = " << cName << "(*values)\n";
            py << "    return complex(result.real, result.imag)\n";
        }
        else {
            py << "    return float(" << cName << "(*values))\n";
        }
    }

    py << "\n\nFUNCTIONS = (";
    for (const auto &b : bindings)
        py << '"' << b.function->getName() << "\", ";
    py << ")\n";

    if (uniqueParamStruct && !cParamFields.empty()
        && (!diagData.empty() || !massExpressions.empty())) {
        std::vector<std::string> outputNames;
        for (const auto &data : diagData) {
            outputNames.insert(
                outputNames.end(), data.masses.begin(), data.masses.end());
            outputNames.insert(
                outputNames.end(), data.mixings.begin(), data.mixings.end());
        }
        outputNames.insert(
            outputNames.end(), massExpressions.begin(), massExpressions.end());
        std::vector<std::string> inputNames;
        for (const auto &data : diagData)
            for (const auto &dep : data.dependencies)
                if (!contains(inputNames, dep))
                    inputNames.push_back(dep);
        for (const auto &g : groups)
            for (const auto &f : g->getFunctions())
                if (contains(massExpressions, f.getName()))
                    for (const auto &p : f.getParameters())
                        if (!contains(inputNames, p.name))
                            inputNames.push_back(p.name);

        py << "\n\nclass _CParam(ctypes.Structure):\n    _fields_ = [\n";
        for (const auto &p : cParamFields)
            py << "        (\"" << p.name << "\", "
               << (isComplexParameter(p) ? "_Complex" : "ctypes.c_double")
               << "),\n";
        py << "    ]\n\n\n_CPARAM_FIELDS = [\n";
        for (const auto &p : cParamFields)
            py << "    (\"" << p.name << "\", "
               << (isComplexParameter(p) ? "True" : "False") << "),\n";
        py << "]\n\n_SPECTRUM_OUTPUTS = {";
        for (const auto &name : outputNames)
            py << '"' << name << "\", ";
        py << "}\n\n_SPECTRUM_INPUTS = {";
        for (const auto &name : inputNames)
            py << '"' << name << "\", ";
        py << "}\n\n";
        py << "_UPDATE_SPECTRUM = _LIBRARY.c_updateSpectrum\n"
           << "_UPDATE_SPECTRUM.argtypes = [ctypes.POINTER(_CParam)]\n"
           << "_UPDATE_SPECTRUM.restype = None\n\n\n";
        py << R"PY(def updateSpectrum(params: Params) -> Params:
    """Compute the spectrum (masses, mixings and mass expressions) in place.

    The parameters the spectrum depends on must be set; other unset fields
    are not used and start at zero. Returns params.
    """
    cparam = _CParam()
    for name, is_complex in _CPARAM_FIELDS:
        value = getattr(params, name)
        if value is None:
            if name in _SPECTRUM_INPUTS and name not in _SPECTRUM_OUTPUTS:
                raise ValueError(f"updateSpectrum: parameter '{name}' is not set")
            value = 0j if is_complex else 0.0
        if is_complex:
            value = complex(value)
            setattr(cparam, name, _Complex(value.real, value.imag))
        else:
            setattr(cparam, name, float(value))
    _UPDATE_SPECTRUM(ctypes.byref(cparam))
    for name, is_complex in _CPARAM_FIELDS:
        if name in _SPECTRUM_OUTPUTS:
            raw = getattr(cparam, name)
            setattr(params, name,
                    complex(raw.real, raw.imag) if is_complex else float(raw))
    return params
)PY";
    }

    if (dependencies.containsInclude("clooptools.h")) {
        py << "\n\n_set_mu = _LIBRARY.c_setMu\n"
           << "_set_mu.argtypes = [ctypes.c_double]\n"
           << "_set_mu.restype = None\n\n\n"
           << "def set_mu(mu: float) -> None:\n"
           << "    \"\"\"Set the dimensional-regularisation scale, as the C++ "
              "setMu.\"\"\"\n"
           << "    _set_mu(float(mu))\n";
    }
}

} // namespace csl
