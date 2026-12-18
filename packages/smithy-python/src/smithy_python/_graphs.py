# Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Shape ID ordering and cycle detection shared by the generators."""

from __future__ import annotations

from collections.abc import Mapping, Sequence

from . import model as _model


def id_order(shape_id: _model.ShapeId) -> tuple[str, str]:
    """Smithy's case-insensitive shape ID order, ties broken by case."""
    text = str(shape_id)
    return text.lower(), text


def cyclic_nodes[T](graph: Mapping[T, Sequence[T]]) -> set[T]:
    """Return the nodes that can reach themselves, by iterative Tarjan SCC."""
    index: dict[T, int] = {}
    low: dict[T, int] = {}
    on_stack: set[T] = set()
    stack: list[T] = []
    cyclic: set[T] = set()
    counter = 0
    for root in graph:
        if root in index:
            continue
        work = [(root, iter(graph[root]))]
        index[root] = low[root] = counter
        counter += 1
        stack.append(root)
        on_stack.add(root)
        while work:
            node, targets = work[-1]
            advanced = False
            for target in targets:
                if target not in graph:
                    continue
                if target == node:
                    cyclic.add(node)
                if target not in index:
                    index[target] = low[target] = counter
                    counter += 1
                    stack.append(target)
                    on_stack.add(target)
                    work.append((target, iter(graph[target])))
                    advanced = True
                    break
                if target in on_stack:
                    low[node] = min(low[node], index[target])
            if advanced:
                continue
            work.pop()
            if work:
                parent = work[-1][0]
                low[parent] = min(low[parent], low[node])
            if low[node] == index[node]:
                component: list[T] = []
                while True:
                    member = stack.pop()
                    on_stack.discard(member)
                    component.append(member)
                    if member == node:
                        break
                if len(component) > 1:
                    cyclic.update(component)
    return cyclic


def reaching_cycles[T](graph: Mapping[T, Sequence[T]]) -> set[T]:
    """Return the nodes that can reach a node on a cycle, including those nodes."""
    sources: dict[T, list[T]] = {}
    for node, targets in graph.items():
        for target in targets:
            sources.setdefault(target, []).append(node)
    reaching = cyclic_nodes(graph)
    pending = list(reaching)
    while pending:
        for source in sources.get(pending.pop(), ()):
            if source not in reaching:
                reaching.add(source)
                pending.append(source)
    return reaching
