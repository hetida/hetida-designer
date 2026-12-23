from itertools import permutations
from uuid import UUID

import pytest

from hetdesrun.trafoutils.filter import filter_and_order_trafos
from hetdesrun.trafoutils.filter.params import FilterParams
from hetdesrun.trafoutils.io.load import load_trafo_from_python_file


def test_filtering(all_base_trafos_from_file):
    result_examples = filter_and_order_trafos(
        all_base_trafos_from_file,
        FilterParams(categories=["Examples"], include_dependencies=True),
    )
    result_examples_plus_arithmetic = filter_and_order_trafos(
        all_base_trafos_from_file,
        FilterParams(categories=["Examples", "Arithmetic"], include_dependencies=True),
    )

    result_examples_iso_forest = filter_and_order_trafos(
        all_base_trafos_from_file,
        FilterParams(
            categories=["Examples"],
            names=["Iso Forest Example"],
            include_dependencies=True,
        ),
    )
    assert len(result_examples) < len(all_base_trafos_from_file)
    assert len(result_examples_plus_arithmetic) > len(result_examples)

    assert len(result_examples_iso_forest) < len(result_examples)

    # TODO: Add more filtering tests!


def load_components(*file_names):
    return [
        load_trafo_from_python_file("./tests/data/components/" + file_name)
        for file_name in file_names
    ]


@pytest.fixture
def importing_chain():
    """Components each importing the next one via import_comp"""
    return load_components(
        "component_2_level_import.py",
        "component_importing_func_from_other.py",
        "component_with_functions_for_importing.py",
    )


def test_include_dependencies_follows_component_imports_recursively(importing_chain):
    first, second, third = importing_chain

    # independent of the order of the given components
    for trafos in permutations(importing_chain):
        for selected, expected in (
            (first, [third, second, first]),
            (second, [third, second]),
            (third, [third]),
        ):
            result = filter_and_order_trafos(
                list(trafos), FilterParams(ids=[selected.id], include_dependencies=True)
            )
            assert [tr.id for tr in result] == [tr.id for tr in expected]

    result = filter_and_order_trafos(
        importing_chain, FilterParams(ids=[first.id], include_dependencies=False)
    )
    assert [tr.id for tr in result] == [first.id]


def test_include_dependencies_follows_component_imports_of_operators(
    importing_chain, all_base_trafos_from_file
):
    """A workflow needs what the components used as its operators import"""
    workflow = next(
        tr
        for tr in all_base_trafos_from_file
        if tr.type == "WORKFLOW" and len(tr.content.operators) > 0
    ).model_copy(deep=True)
    operator = workflow.content.operators[0]
    operator.transformation_id = importing_chain[0].id
    workflow.content = workflow.content.model_copy(
        update={"operators": [operator], "links": [], "inputs": [], "outputs": []}
    )

    result = filter_and_order_trafos(
        [workflow, *importing_chain], FilterParams(ids=[workflow.id], include_dependencies=True)
    )
    assert [tr.id for tr in result] == [*(tr.id for tr in reversed(importing_chain)), workflow.id]


def test_include_dependencies_with_cyclic_component_imports():
    comp_a, comp_b, self_import = load_components(
        "component_a_imports_b.py", "component_b_imports_a.py", "component_self_import.py"
    )
    trafos = [comp_a, comp_b, self_import]

    def ids_with_dependencies(trafo) -> set[UUID]:
        params = FilterParams(ids=[trafo.id], include_dependencies=True)
        return {tr.id for tr in filter_and_order_trafos(trafos, params)}

    assert ids_with_dependencies(comp_a) == {comp_a.id, comp_b.id}
    assert ids_with_dependencies(self_import) == {self_import.id}


def test_include_dependencies_with_missing_imported_component(importing_chain):
    first, second, _ = importing_chain
    params = FilterParams(ids=[first.id], include_dependencies=True)

    result = filter_and_order_trafos([first, second], params)
    assert [tr.id for tr in result] == [second.id, first.id]

    with pytest.raises(KeyError, match="imported by component"):
        filter_and_order_trafos([first, second], params, raise_on_missing_dependency=True)
