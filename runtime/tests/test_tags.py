"""Tests for tags of transformation revisions and filtering by them"""

from copy import deepcopy
from pathlib import Path
from unittest import mock
from uuid import UUID

import pytest
from pydantic import ValidationError

from hetdesrun.component.code import generate_function_header, update_code
from hetdesrun.exportimport.importing import import_transformations_from_dir
from hetdesrun.exportimport.utils import import_using_api
from hetdesrun.models.tags import BASE_TAG, TagConjunction, tags_match
from hetdesrun.persistence.dbservice.revision import (
    read_single_transformation_revision,
    select_multiple_transformation_revision_stubs,
    select_multiple_transformation_revisions,
    store_single_transformation_revision,
    update_or_create_single_transformation_revision,
)
from hetdesrun.persistence.models.exceptions import ModifyForbidden
from hetdesrun.persistence.models.transformation import TransformationRevision
from hetdesrun.trafoutils.filter.mapping import basic_trafo_filter_map
from hetdesrun.trafoutils.filter.params import FilterParams
from hetdesrun.trafoutils.io.load import (
    ImportSourceConfig,
    load_transformation_revisions_from_directory,
    transformation_revision_from_python_code,
)
from hetdesrun.trafoutils.io.save import save_transformation_into_directory
from hetdesrun.trafoutils.versioning import select_revision_ids_per_group
from hetdesrun.utils import State, get_uuid_from_seed

RELEASED = "2026-12-01T00:00:00+00:00"


def trafo_dict(seed: str, **changes: object) -> dict:
    return {
        "id": str(get_uuid_from_seed("tags " + seed)),
        "revision_group_id": str(get_uuid_from_seed("tags group " + seed)),
        "name": seed,
        "category": "Test",
        "version_tag": "1.0.0",
        "state": "DRAFT",
        "type": "COMPONENT",
        "content": "",
        "io_interface": {"inputs": [], "outputs": []},
        "test_wiring": {},
        **changes,
    }


def trafo(seed: str, **changes: object) -> TransformationRevision:
    return TransformationRevision(**trafo_dict(seed, **changes))


# ----- the tags of a transformation revision -----


def test_tags_are_normalized():
    # the second Prüfung is written with u and a combining diaeresis
    tags = [" report", "Report", "Prüfung", "Pru\u0308fung", "report", "a.b-c_1"]
    assert trafo("a", tags=tags).tags == ["Prüfung", "Report", "a.b-c_1", "report"]
    assert trafo("a").tags == []


@pytest.mark.parametrize("tag", ["", " ", "a b", 'a"b', "a,b", "50%", "a\nb", "x" * 31, None, 1])
def test_invalid_tags_are_rejected(tag):
    with pytest.raises(ValidationError):
        trafo("a", tags=[tag])


# ----- filtering -----

STORED_TAGS = {
    "none": [],
    "report": ["report"],
    "Report": ["Report"],
    "Report-2": ["Report-2"],
    "re_port": ["re_port"],
    "two": ["Report", "wastewater"],
    "three": ["Report", "base", "wastewater"],
    "umlaut": ["Prüfung"],
    "umlaut lower": ["prüfung"],
}
OR, AND = TagConjunction.OR, TagConjunction.AND
FILTER_CASES = [
    (["report"], OR, {"report"}),
    (["Report"], OR, {"Report", "two", "three"}),
    (["Report"], AND, {"Report", "two", "three"}),
    (["Report", "wastewater"], OR, {"Report", "two", "three"}),
    (["Report", "wastewater"], AND, {"two", "three"}),
    (["wastewater", "base", "Report"], AND, {"three"}),
    (["report", "re_port"], OR, {"report", "re_port"}),
    # _ is a wildcard of LIKE
    (["re_port"], OR, {"re_port"}),
    (["Repor_"], OR, set()),
    (["Report-2"], OR, {"Report-2"}),
    (["Prüfung"], OR, {"umlaut"}),
    (["PRÜFUNG"], OR, set()),
    (["unknown"], OR, set()),
    (["unknown", "base"], OR, {"three"}),
    (["unknown", "base"], AND, set()),
]
ALL_FILTER_CASES = [
    *FILTER_CASES,
    (None, OR, set(STORED_TAGS)),
    (None, AND, set(STORED_TAGS)),
    # as any([]) and all([])
    ([], OR, set()),
    ([], AND, set(STORED_TAGS)),
]


@pytest.mark.parametrize(("tags", "conjunction", "expected"), FILTER_CASES)
def test_tags_match(tags, conjunction, expected):
    matching = {
        seed for seed, stored in STORED_TAGS.items() if tags_match(stored, tags, conjunction)
    }
    assert matching == expected


def test_db_query_and_import_filter_in_the_same_way(mocked_clean_test_db_session):
    trafos = [
        trafo(seed, tags=tags, state="RELEASED", released_timestamp=RELEASED)
        for seed, tags in STORED_TAGS.items()
    ]
    for tr in trafos:
        store_single_transformation_revision(tr)
    names_by_id = {tr.id: tr.name for tr in trafos}

    for tags, conjunction, expected in ALL_FILTER_CASES:
        case = f"{tags} {conjunction}"
        args = {"tags": tags, "tag_conjunction": conjunction}
        stubs = select_multiple_transformation_revision_stubs(**args)
        assert {stub.name for stub in stubs} == expected, case
        assert all(stub.tags == STORED_TAGS[stub.name] for stub in stubs), case

        selected = select_multiple_transformation_revisions(**args)
        assert {tr.name for tr in selected} == expected, case
        assert all(tr.tags == STORED_TAGS[tr.name] for tr in selected), case

        selected_ids = select_revision_ids_per_group(**args).values()
        assert {names_by_id[id_] for id_ in selected_ids} == expected, case

        filter_map = basic_trafo_filter_map(trafos, FilterParams(**args))
        assert {names_by_id[id_] for id_, allow in filter_map.items() if allow} == expected, case


@pytest.mark.asyncio
async def test_get_endpoints_filter_by_tags(open_async_test_client, mocked_clean_test_db_session):
    for seed, tags in STORED_TAGS.items():
        store_single_transformation_revision(
            trafo(seed, tags=tags, state="RELEASED", released_timestamp=RELEASED)
        )
    for endpoint in ("", "/stubs", "/revision_groups", "/revision_groups/stubs"):
        url = "/api/transformations" + endpoint
        for tags, conjunction, expected in FILTER_CASES:
            response = await open_async_test_client.get(
                url, params={"tag": tags, "tag_conjunction": conjunction.value}
            )
            assert response.status_code == 200, response.text
            received = {tr["name"]: tr["tags"] for tr in response.json()}
            assert received == {seed: STORED_TAGS[seed] for seed in expected}, (url, tags)

        # or is the default, other filters are combined with and
        response = await open_async_test_client.get(url, params={"tag": ["base", "report"]})
        assert {tr["name"] for tr in response.json()} == {"three", "report"}
        response = await open_async_test_client.get(
            url, params={"tag": ["base", "report"], "name": "three"}
        )
        assert {tr["name"] for tr in response.json()} == {"three"}

        for invalid in ({"tag": "a b"}, {"tag": "a", "tag_conjunction": "xor"}):
            response = await open_async_test_client.get(url, params=invalid)
            assert response.status_code == 422, (url, invalid)


def test_filters_come_before_selecting_the_revision_of_a_group(mocked_clean_test_db_session):
    group = str(get_uuid_from_seed("tags common group"))
    tagged = trafo(
        "tagged",
        revision_group_id=group,
        tags=["Report"],
        state="RELEASED",
        released_timestamp=RELEASED,
    )
    newer = trafo(
        "newer",
        revision_group_id=group,
        version_tag="1.1.0",
        state="RELEASED",
        released_timestamp="2026-12-02T00:00:00+00:00",
    )
    for tr in (tagged, newer):
        store_single_transformation_revision(tr)
    assert select_revision_ids_per_group() == {UUID(group): newer.id}
    assert select_revision_ids_per_group(tags=["Report"]) == {UUID(group): tagged.id}


@pytest.mark.asyncio
async def test_put_of_several_filters_by_tags(open_async_test_client, mocked_clean_test_db_session):
    payload = [trafo_dict(seed, tags=tags) for seed, tags in STORED_TAGS.items()]
    response = await open_async_test_client.put(
        "/api/transformations",
        params={"tag": ["Report", "wastewater"], "tag_conjunction": "and"},
        json=payload,
    )
    assert response.status_code == 207
    status_by_name = {summary["name"]: summary["status"] for summary in response.json().values()}
    assert {name for name, status in status_by_name.items() if status == "SUCCESS"} == {
        "two",
        "three",
    }
    assert {stub.name for stub in select_multiple_transformation_revision_stubs()} == {
        "two",
        "three",
    }


# ----- updating -----


@pytest.mark.asyncio
async def test_missing_tags_keep_the_stored_ones(
    open_async_test_client, mocked_clean_test_db_session
):
    data = trafo_dict("a", tags=["Report"])
    url = "/api/transformations/" + data["id"]
    response = await open_async_test_client.put(url, json=data)
    assert response.status_code == 201, response.text
    assert response.json()["tags"] == ["Report"]
    assert '"tags": ["Report"],' in response.json()["content"]

    without_tags = {key: value for key, value in data.items() if key != "tags"}
    response = await open_async_test_client.put(url, json=without_tags | {"name": "b"})
    assert response.status_code == 201, response.text
    assert response.json()["name"] == "b"
    assert response.json()["tags"] == ["Report"]
    assert '"tags": ["Report"],' in response.json()["content"]

    response = await open_async_test_client.put(url, json=data | {"tags": []})
    assert response.status_code == 201, response.text
    assert response.json()["tags"] == []
    assert '"tags"' not in response.json()["content"]


def test_tags_of_released_transformations_are_fixed(mocked_clean_test_db_session):
    data = trafo_dict("a", tags=["Report"], state="RELEASED", released_timestamp=RELEASED)
    store_single_transformation_revision(TransformationRevision(**data))
    id_ = UUID(data["id"])

    # documentation and test wiring can still be changed, also without giving the tags
    del data["tags"]
    update_or_create_single_transformation_revision(
        TransformationRevision(**data, documentation="new"), update_component_code=False
    )
    stored = read_single_transformation_revision(id_)
    assert (stored.documentation, stored.tags) == ("new", ["Report"])

    changed = TransformationRevision(**data, documentation="new", tags=["Report", "other"])
    with pytest.raises(ModifyForbidden):
        update_or_create_single_transformation_revision(deepcopy(changed))
    assert read_single_transformation_revision(id_).tags == ["Report"]

    update_or_create_single_transformation_revision(changed, allow_overwrite_released=True)
    assert read_single_transformation_revision(id_).tags == ["Report", "other"]


@pytest.mark.parametrize("state", [State.RELEASED, State.DISABLED])
def test_tags_are_kept_when_releasing_and_deprecating(mocked_clean_test_db_session, state):
    tr = trafo("a", tags=["Report"])
    store_single_transformation_revision(tr)
    for next_state in (State.RELEASED, State.DISABLED):
        tr = read_single_transformation_revision(tr.id)
        if next_state is State.RELEASED:
            tr.release()
        else:
            tr.deprecate()
        stored = update_or_create_single_transformation_revision(tr)
        assert (stored.state, stored.tags) == (next_state, ["Report"])
        if next_state is state:
            break


# ----- component code and files -----


def test_code_of_components_without_tags_does_not_mention_them():
    assert "tags" not in generate_function_header(trafo("a"))


def test_tags_in_component_code():
    code = update_code(trafo("a", tags=["wastewater", "Prüfung"]))
    assert '    "version_tag": "1.0.0",\n    "tags": ["Prüfung", "wastewater"],\n    "id": ' in code
    from_code = transformation_revision_from_python_code(code)
    assert from_code.tags == ["Prüfung", "wastewater"]
    assert update_code(from_code) == code

    without_tags = transformation_revision_from_python_code(update_code(trafo("a")))
    assert without_tags.tags == []
    assert "tags" not in without_tags.model_fields_set


@pytest.mark.parametrize("components_as_code", [False, True])
@pytest.mark.parametrize("tags", [["Report"], None])
def test_importing_exported_files(tmp_path, mocked_clean_test_db_session, tags, components_as_code):
    """If no tags were given, the exported file does not contain an empty list"""
    data = trafo_dict("a", tags=["stored"])
    tr = TransformationRevision(**data)
    tr.content = update_code(tr)
    store_single_transformation_revision(tr)

    if tags is None:
        del data["tags"]
    else:
        data["tags"] = tags
    exported = TransformationRevision(**data)
    exported.content = update_code(exported)
    save_transformation_into_directory(exported, str(tmp_path), components_as_code)

    import_transformations_from_dir(str(tmp_path), directly_into_db=True)
    expected = ["stored"] if tags is None else tags
    assert read_single_transformation_revision(tr.id).tags == expected


def test_import_using_api_leaves_out_tags_which_were_not_given():
    with (
        mock.patch("hetdesrun.exportimport.utils.sync_wrapped_get_auth_headers", return_value={}),
        mock.patch("hetdesrun.exportimport.utils.requests.put") as mocked_put,
    ):
        import_using_api(
            [trafo("a"), trafo("b", tags=[]), trafo("c", tags=["Report"])],
            allow_overwrite_released=False,
            update_component_code=False,
            strip_wiring=False,
        )
    payload = mocked_put.call_args.kwargs["json"]
    assert [tr.get("tags") for tr in payload] == [None, [], ["Report"]]


# ----- base transformations -----


def test_all_base_transformations_have_the_base_tag():
    trafos, paths = load_transformation_revisions_from_directory("./transformations")
    assert len(trafos) > 200
    without_tag = [paths[id_] for id_, tr in trafos.items() if BASE_TAG not in tr.tags]
    assert without_tag == [], (
        'Base transformations need "tags": ["base"], in the COMPONENT_INFO of components, too.'
    )


@pytest.mark.parametrize("extension", [".py", ".json"])
def test_deploying_base_transformations_adds_the_base_tag(
    mocked_clean_test_db_session, tmp_path, extension
):
    """As when starting a new version with a db of a version without tags"""
    path = next(
        path
        for path in sorted(Path("transformations/components/connectors").iterdir())
        if path.suffix == extension
    )
    (tmp_path / path.name).write_text(path.read_text(encoding="utf8"), encoding="utf8")
    trafos, _ = load_transformation_revisions_from_directory(str(tmp_path))
    (base_trafo,) = trafos.values()
    assert base_trafo.state is not State.DRAFT
    assert isinstance(base_trafo.content, str)
    old = base_trafo.model_copy(
        update={"tags": [], "content": base_trafo.content.replace('    "tags": ["base"],\n', "")}
    )
    assert old.content != base_trafo.content
    store_single_transformation_revision(old)

    import_transformations_from_dir(str(tmp_path), directly_into_db=True)
    assert read_single_transformation_revision(old.id).tags == []

    import_transformations_from_dir(
        str(tmp_path), directly_into_db=True, allow_overwrite_released=True
    )
    stored = read_single_transformation_revision(old.id)
    assert stored.tags == ["base"]
    assert stored.content == base_trafo.content


def test_autoimport_config_can_filter_by_tags():
    params = ImportSourceConfig.model_validate(
        {"filter_params": {"tag": ["Report"], "tag_conjunction": "and"}, "update_config": {}}
    ).filter_params
    assert (params.tags, params.tag_conjunction) == (["Report"], TagConjunction.AND)
