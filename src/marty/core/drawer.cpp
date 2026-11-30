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

#include "drawer.h"
#include "graph.h"

#include <fcntl.h>
#include <spawn.h>
#include <unistd.h>

#include <cstdlib>
#include <string>
#include <vector>

namespace mty {

drawer::LatexLinker Drawer::buildDiagram(
    std::shared_ptr<wick::Graph> const &graph,
    bool                                external,
    bool                                showMomenta,
    std::vector<QuantumField> const    *externals)
{
    csl::ScopedProperty idIndices(&csl::option::printIndexIds, false);
    auto                diagram = convertGraph(graph, true, external);
    std::vector<wick::Vertex> const &vertices = graph->getVertices();
    const size_t                     N        = vertices.size();
    drawer::LatexLinker              link(diagram);
    // The external legs of the graph carry the points X_k, where X_k is the
    // k-th insertion. When the externals of a Feynman rule are given, X_k is
    // replaced by the momentum of the k-th insertion of that rule.
    auto legMomentum = [&](QuantumField const &field) {
        std::string point = field.getPoint()->getLatexName();
        if (externals)
            for (size_t k = 0; k != externals->size(); ++k)
                if (point == "X_{" + std::to_string(k + 1) + "}")
                    return std::string(
                        (*externals)[k].getPoint()->getLatexName());
        return point;
    };
    for (size_t i = 0; i != N; ++i) {
        if (vertices[i][0]->field->isExternal()) {
            std::string name = legMomentum(*vertices[i][0]->field);
            for (char &c : name)
                if (c == 'X')
                    c = 'p';
            link.setVertexName(
                i,
                std::string(vertices[i][0]->field->getLatexDisplayName())
                    + (showMomenta ? ("(" + name + ")") : std::string()));
        }
        for (size_t j = 0; j != vertices[i].size(); ++j)
            for (size_t k = j + 1; k < vertices[i].size(); ++k)
                if (vertices[i][j]->field->getPoint().get()
                    != vertices[i][k]->field->getPoint().get())
                    link.addOperator(i);

        for (const auto &nodeA : vertices[i]) {
            for (size_t j = i; j != N; ++j)
                for (const auto &nodeB : vertices[j])
                    if (nodeA->partner.lock() == nodeB) {
                        auto        type = getType(*nodeA->field);
                        std::string edgeName
                            = (vertices[i][0]->field->isExternal()
                               or vertices[j][0]->field->isExternal())
                                  ? ""
                                  : nodeA->field->printLaTeX(0);
                        if (!nodeA->field->isComplexConjugate())
                            link.setParticlesType(i, j, type, edgeName, false);
                        else
                            link.setParticlesType(i, j, type, edgeName, true);
                    }
        }
    }
    return link;
}

drawer::LatexLinker
Drawer::buildDiagram(std::shared_ptr<wick::Graph> const &graph,
                     drawer::Graph const                &model,
                     std::map<size_t, size_t>           &mapping)
{
    auto                vertices = graph->getVertices();
    csl::ScopedProperty idIndices(&csl::option::printIndexIds, false);
    const size_t        N        = vertices.size();
    auto                newGraph = model;
    for (size_t i = 0; i != N; ++i) {
        if (vertices[i][0]->field->isExternal()) {
            newGraph.setSide(mapping[i],
                             (vertices[i][0]->field->isIncoming() ? -1 : 1));
        }
        else
            newGraph.setSide(mapping[i], 0);
    }
    newGraph.project(true, true);
    drawer::LatexLinker link(newGraph);
    for (size_t i = 0; i != N; ++i) {
        if (vertices[i][0]->field->isExternal()) {
            std::string name = std::string(
                vertices[i][0]->field->getPoint()->getLatexName());
            for (char &c : name)
                if (c == 'X')
                    c = 'p';
            link.setVertexName(
                mapping[i],
                std::string(vertices[i][0]->field->getLatexDisplayName()) + "("
                    + name + ")");
        }
        for (size_t j = 0; j != vertices[i].size(); ++j)
            for (size_t k = j + 1; k < vertices[i].size(); ++k)
                if (vertices[i][j]->field->getPoint().get()
                    != vertices[i][k]->field->getPoint().get())
                    link.addOperator(i);
        for (const auto &nodeA : vertices[i]) {
            for (size_t j = i; j != N; ++j)
                for (const auto &nodeB : vertices[j])
                    if (nodeA->partner.lock() == nodeB) {
                        auto        type = getType(*nodeA->field);
                        std::string edgeName
                            = (vertices[i][0]->field->isExternal()
                               or vertices[j][0]->field->isExternal())
                                  ? ""
                                  : nodeA->field->printLaTeX(0);
                        if (!nodeA->field->isComplexConjugate())
                            link.setParticlesType(
                                mapping[i], mapping[j], type, edgeName, false);
                        else
                            link.setParticlesType(
                                mapping[i], mapping[j], type, edgeName, true);
                    }
        }
    }
    return link;
}

std::vector<drawer::LatexLinker>
Drawer::buildDiagrams(std::vector<std::shared_ptr<wick::Graph>> const &graphs,
                      bool showMomenta)
{
    for (const auto &g : graphs)
        HEPAssert(g, mty::error::ValueError, "Null graph encountered ! ")
            std::vector<drawer::LatexLinker>
                links(graphs.size());
    std::vector<drawer::Graph> graphsD;
    std::map<size_t, size_t>   mapping;
    for (size_t i = 0; i != graphs.size(); ++i) {
        auto g     = convertGraph(graphs[i], false);
        bool found = false;
        for (const auto &gD : graphsD) {
            mapping.clear();
            if (g.isSame(gD, mapping)) {
                found    = true;
                links[i] = buildDiagram(graphs[i], gD, mapping);
                break;
            }
        }
        if (not found) {
            auto link = buildDiagram(graphs[i], false, showMomenta);
            // links[i] = link;
            graphsD.push_back(link.getGraph());
            --i;
        }
    }

    return links;
}

static constexpr bool enableApp = true;

void Drawer::launchViewer(std::vector<drawer::LatexLinker> const &links)
{
    if constexpr (enableApp) {
        std::string dir = "/tmp/marty-grafed-XXXXXX";
        if (mkdtemp(dir.data()) == nullptr) {
            return;
        }
        std::string const file = dir + "/graphs.json";
        drawer::LatexLinker::saveMultiple(file, links);

        posix_spawn_file_actions_t actions;
        posix_spawn_file_actions_init(&actions);
        posix_spawn_file_actions_addopen(
            &actions, STDOUT_FILENO, "/dev/null", O_WRONLY, 0);
        posix_spawn_file_actions_addopen(
            &actions, STDERR_FILENO, "/dev/null", O_WRONLY, 0);

        std::vector<char *> argv{const_cast<char *>("grafed-gui"),
                                 const_cast<char *>(file.c_str()),
                                 nullptr};

        pid_t pid = 0;
        posix_spawnp(
            &pid, "grafed-gui", &actions, nullptr, argv.data(), environ);
        posix_spawn_file_actions_destroy(&actions);
    }
}

void Drawer::launchViewer(
    std::vector<std::shared_ptr<wick::Graph>> const &graphs, bool showMomenta)
{
    launchViewer(buildDiagrams(graphs, showMomenta));
}

void Drawer::saveToJSON(std::string const                      &fileName,
                        std::vector<drawer::LatexLinker> const &links)
{
    drawer::LatexLinker::saveMultiple(fileName, links);
}

void Drawer::saveToJSON(
    std::string const                               &fileName,
    std::vector<std::shared_ptr<wick::Graph>> const &graphs,
    bool                                             showMomenta)
{
    saveToJSON(fileName, buildDiagrams(graphs, showMomenta));
}

std::string Drawer::buildLatex(std::shared_ptr<wick::Graph> const &graph,
                               std::vector<QuantumField> const    *externals)
{
    auto               link = buildDiagram(graph, true, true, externals);
    std::ostringstream latex;
    latex << link;
    return latex.str();
}

void Drawer::exportPDF(std::string const &,
                       std::vector<std::shared_ptr<wick::Graph>> const &graphs,
                       std::string const &)
{
    if (graphs.empty())
        return;
    // size_t nDigits = std::ceil(std::log10(1+graphs.size()));
    // auto getName = [&](size_t n)
    // {
    //     std::string str = toString(n);
    //     for (size_t i = 0; str.size() < nDigits; ++i)
    //         str = 'd0' + str;
    //     return str;
    // };

    for (size_t i = 0; i != graphs.size(); ++i) {
        auto link = buildDiagram(graphs[i]);
        // link.exportPDF(name + "_" + getName(i), path);
    }
}

void Drawer::exportPNG(std::string const                               &name,
                       std::vector<std::shared_ptr<wick::Graph>> const &graphs,
                       std::string const                               &path)
{
    if (graphs.empty())
        return;
    size_t nDigits = std::ceil(std::log10(1 + graphs.size()));
    auto   getName = [&](size_t n) {
        std::string str = toString(n);
        while (str.size() < nDigits)
            str = '0' + str;
        return str;
    };

    for (size_t i = 0; i != graphs.size(); ++i) {
        auto link = buildDiagram(graphs[i]);
        link.exportPNG(name + "_" + getName(i), path);
    }
}

drawer::ParticleType Drawer::getType(mty::QuantumField const &field)
{
    if (field.getQuantumParent()->getDrawType() != drawer::ParticleType::None)
        return field.getQuantumParent()->getDrawType();
    int spinDim = field.getSpinDimension();
    if (spinDim == 1)
        return field.isSelfConjugate() ? drawer::ParticleType::Scalar
                                       : drawer::ParticleType::ChargedScalar;
    if (spinDim == 2)
        return field.isSelfConjugate() ? drawer::ParticleType::Majorana
                                       : drawer::ParticleType::Fermion;
    if (spinDim == 3)
        return drawer::ParticleType::Vector;

    CallHEPError(mty::error::ValueError,
                 "Spin dimension " + toString(spinDim) + " not recognized.");

    return drawer::ParticleType::Scalar;
}

drawer::Graph Drawer::convertGraph(std::shared_ptr<wick::Graph> const &graph,
                                   bool minimize,
                                   bool external)
{
    std::vector<wick::Vertex>                vertices = graph->getVertices();
    const size_t                             N        = vertices.size();
    drawer::Graph                            diagram(N);
    std::vector<std::shared_ptr<wick::Node>> alreadySeen;
    for (size_t i = 0; i != N; ++i) {
        if (external and vertices[i][0]->field->isExternal())
            diagram.setSide(i, vertices[i][0]->field->isIncoming() ? -1 : 1);
        for (const auto &nodeA : vertices[i]) {
            alreadySeen.push_back(nodeA);
            for (size_t j = 0; j != N; ++j)
                for (const auto &nodeB : vertices[j]) {
                    auto pos = std::find(
                        alreadySeen.begin(), alreadySeen.end(), nodeB);
                    if (pos != alreadySeen.end()
                        and nodeA->partner.lock() == nodeB) {
                        diagram.addEdge(i, j);
                    }
                }
        }
    }
    if (minimize)
        diagram.minimize();

    return diagram;
}

} // namespace mty
