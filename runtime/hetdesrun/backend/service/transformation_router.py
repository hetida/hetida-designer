import datetime
import fnmatch
import json
import logging
from copy import deepcopy
from posixpath import join as posix_urljoin
from typing import Annotated, Any, NamedTuple
from urllib.parse import urlsplit
from uuid import UUID

import httpx
import logfire
import msgspec
from dtexp import DtexpParsingError
from fastapi import (
    APIRouter,
    BackgroundTasks,
    Depends,
    HTTPException,
    Path,
    Query,
    Request,
    Response,
    status,
)
from fastapi.responses import HTMLResponse
from pydantic import HttpUrl, StrictInt, StrictStr, ValidationError

from hetdesrun.backend.execution import (
    TrafoExecutionComponentAdapterComponentsNotFound,
    TrafoExecutionComponentImportCycleError,
    TrafoExecutionComponentImportsLoadingError,
    TrafoExecutionInputValidationError,
    TrafoExecutionNotFoundError,
    TrafoExecutionResultValidationError,
    TrafoExecutionRuntimeConnectionError,
    TrafoExecutionRuntimeHttpStatusError,
    perf_measured_execute_trafo_rev,
)
from hetdesrun.backend.models.info import ExecutionResponseFrontendDto
from hetdesrun.backend.runtime_http_client import inject_runtime_http_client
from hetdesrun.backend.service.dashboarding import (
    OverrideMode,
    calculate_timerange_timestamps,
    generate_dashboard_html,
    generate_login_dashboard_stub,
    override_timestamps_in_wiring,
)
from hetdesrun.backend.service.dashboarding_utils import (
    DashboardQueryParamValidationError,
    update_wiring_from_query_parameters,
)
from hetdesrun.component.code import ParseDefaultValueError, expand_code, update_code
from hetdesrun.component.code_utils import CodeParsingException
from hetdesrun.component.load import ComponentCodeImportError, ComponentImportCycleError
from hetdesrun.dt_utils import resolve_interval
from hetdesrun.exportimport.importing import (
    TrafoUpdateProcessSummary,
    UpdateProcessStatus,
    import_importable,
)
from hetdesrun.models.code import NonEmptyValidStr, ValidStr
from hetdesrun.models.execution import (
    ExecByIdInput,
    ExecByRevisionGroupIdInput,
    ExecHighestByGroupIdInput,
    ExecLatestByGroupIdInput,
)
from hetdesrun.models.revision_selection import RevisionSelection, validate_revision_selection
from hetdesrun.models.run import UnitTestPayload, UnitTestResults
from hetdesrun.models.tags import Tag, TagConjunction
from hetdesrun.models.wiring import GridstackItemPositioning, WorkflowWiring
from hetdesrun.persistence.dbservice.exceptions import (
    DBError,
    DBIntegrityError,
    DBNestingCycleDetected,
    DBNotFoundError,
)
from hetdesrun.persistence.dbservice.revision import (
    ComponentImportComponentError,
    delete_single_transformation_revision,
    flag_deprecated_operators,
    get_multiple_transformation_revisions,
    read_component_imports_recursively,
    read_single_transformation_revision,
    read_single_transformation_revision_stub,
    select_containing_workflows,
    select_multiple_transformation_revision_stubs,
    store_single_transformation_revision,
    update_or_create_single_transformation_revision,
)
from hetdesrun.persistence.models.exceptions import ModelConstraintViolation
from hetdesrun.persistence.models.transformation import (
    ContainingWorkflow,
    TrafoUpdateState,
    TransformationRevision,
    TransformationRevisionStub,
    UpdatedTransformationRevision,
)
from hetdesrun.persistence.models.workflow import WorkflowContent
from hetdesrun.runtime.service import unittest_service
from hetdesrun.service.serialization_helpers import (
    MsgSpecJSONResponse,
    handle_frontend_exec_response_dict_serialisation,
)
from hetdesrun.trafoutils.filter.params import FilterParams
from hetdesrun.trafoutils.io.load import (
    Importable,
    ImportSourceConfig,
    MultipleTrafosUpdateConfig,
    transformation_revision_from_python_code,
)
from hetdesrun.trafoutils.nestings import MissingReferencedTransformation, NestingLevelCycleDetected
from hetdesrun.trafoutils.upgrade_operators import (
    upgrade_operators_in_workflow,
    upgrade_workflow_operator_in_place,
)
from hetdesrun.trafoutils.versioning import (
    load_selected_revision_stubs,
    load_selected_revisions,
    select_revision_id_of_group,
    select_revision_ids_per_group,
)
from hetdesrun.utils import State, Type
from hetdesrun.webservice.auth_dependency import (
    get_auth_headers,
    is_authenticated_check_no_abort,
)
from hetdesrun.webservice.auth_outgoing import ServiceAuthenticationError
from hetdesrun.webservice.config import get_config
from hetdesrun.webservice.router import HandleTrailingSlashAPIRouter
from hetdesrun.webservice.runtime_engine_url import get_runtime_engine_url

logger = logging.getLogger(__name__)


transformation_router = HandleTrailingSlashAPIRouter(
    prefix="/transformations",
    tags=["transformations"],
    responses={
        status.HTTP_400_BAD_REQUEST: {"description": "Bad Request"},
        status.HTTP_401_UNAUTHORIZED: {"description": "Unauthorized"},
        status.HTTP_404_NOT_FOUND: {"description": "Not Found"},
        status.HTTP_409_CONFLICT: {"description": "Conflict"},
        status.HTTP_500_INTERNAL_SERVER_ERROR: {"description": "Internal server error"},
    },
)


dashboard_router = HandleTrailingSlashAPIRouter(
    prefix="/transformations",
    tags=["transformations"],
    responses={
        status.HTTP_400_BAD_REQUEST: {"description": "Bad Request"},
        status.HTTP_401_UNAUTHORIZED: {"description": "Unauthorized"},
        status.HTTP_404_NOT_FOUND: {"description": "Not Found"},
        status.HTTP_409_CONFLICT: {"description": "Conflict"},
        status.HTTP_500_INTERNAL_SERVER_ERROR: {"description": "Internal server error"},
    },
)


@transformation_router.post(
    "",
    response_model=TransformationRevision,
    response_model_exclude_none=True,  # needed because:
    # frontend handles attributes with value null in a different way than missing attributes
    summary="Creates a transformation revision.",
    status_code=status.HTTP_201_CREATED,
    responses={
        status.HTTP_201_CREATED: {"description": "Successfully created the transformation revision"}
    },
)
async def create_transformation_revision(
    transformation_revision: TransformationRevision,
) -> TransformationRevision:
    """Store a transformation revision in the data base."""
    logger.info("create transformation revision %s", transformation_revision.id)

    if transformation_revision.type == Type.COMPONENT:
        logger.debug("transformation revision has type %s", Type.COMPONENT)
        transformation_revision.content = update_code(transformation_revision)
        logger.debug("generated code:\n%s", transformation_revision.content)

    try:
        store_single_transformation_revision(transformation_revision)
        logger.info("created transformation revision")
    except DBIntegrityError as err:
        msg = f"Could not store transformation revision {transformation_revision.id}:\n{str(err)}"
        logger.error(msg)
        raise HTTPException(status.HTTP_500_INTERNAL_SERVER_ERROR, detail=msg) from err
    except DBNestingCycleDetected as err:
        msg = (
            f"Cycle detected when trying to store {transformation_revision.id}:\n{str(err)}."
            " Resetting."
        )
        logger.warning(msg)

    try:
        persisted_transformation_revision = read_single_transformation_revision(
            transformation_revision.id
        )
    except DBNotFoundError as err:
        msg = f"Could not find transformation revision {transformation_revision.id}:\n{str(err)}"
        logger.error(msg)
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail=msg) from err
    if get_config().log_updated_trafo_revision:
        logger.debug(
            "Updated trafo",
            extra={"updated_trafo": persisted_transformation_revision.model_dump(mode="json")},
        )

    flag_deprecated_operators([persisted_transformation_revision])
    return persisted_transformation_revision


def change_code(
    tr: TransformationRevision,
    expand_component_code: bool = False,
    update_component_code: bool = False,
) -> str:
    """Handle desired code changes"""
    tr_copy = tr.model_copy(deep=True)
    assert isinstance(tr_copy.content, str)  # for mypy # noqa: S101

    if update_component_code:
        tr_copy.content = update_code(tr_copy)
    if expand_component_code:
        tr_copy.content = expand_code(tr_copy)

    return tr_copy.content


@transformation_router.get(
    "",
    response_model=list[TransformationRevision | str],
    response_model_exclude_none=True,  # needed because:
    # frontend handles attributes with value null in a different way than missing attributes
    summary="Returns combined list of all transformation revisions (components and workflows)",
    status_code=status.HTTP_200_OK,
    responses={
        status.HTTP_200_OK: {"description": "Successfully got all transformation revisions"}
    },
)
async def get_all_transformation_revisions(
    type: Type  # noqa: A002
    | None = Query(
        None,
        description="Filter for specified type.",
    ),
    state: State | None = Query(
        None,
        description="Filter for specified state.",
    ),
    categories: list[ValidStr] | None = Query(
        None, description="Filter for specified list of categories.", alias="category"
    ),
    category_prefix: ValidStr | None = Query(
        None,
        description="Category prefix that must be matched exactly (case-sensitive).",
    ),
    revision_group_id: UUID | None = Query(
        None, description="Filter for specified revision group id."
    ),
    ids: list[UUID] | None = Query(
        None, description="Filter for specified list of ids.", alias="id"
    ),
    names: list[NonEmptyValidStr] | None = Query(
        None, description=("Filter for specified list of names."), alias="name"
    ),
    tags: list[Tag] | None = Query(
        None,
        description="Filter for specified list of tags. Combined as given by tag_conjunction.",
        alias="tag",
    ),
    tag_conjunction: TagConjunction = Query(
        TagConjunction.OR,
        description="Whether at least one (or) or all (and) of the specified tags are required.",
    ),
    include_dependencies: bool = Query(
        False,
        description=(
            "Set to True to additionally get those transformation revisions "
            "that the selected/filtered ones depend on."
        ),
    ),
    include_deprecated: bool = Query(
        True,
        description=(
            "Set to False to omit transformation revisions with state DISABLED "
            "this will not affect included dependent transformation revisions."
        ),
    ),
    unused: bool = Query(
        False,
        description=(
            "Set to True to obtain only those transformation revisions that are "
            "not contained in workflows that do not have the state DISABLED."
        ),
    ),
    components_as_code: bool = Query(
        False,
        description=(
            "Set to True to obtain transformation revisions of type COMPOPNENT "
            "as a string of their python code instead of as JSON."
        ),
    ),
    expand_component_code: bool = Query(
        False,
        description=(
            "Set to True to add the documentation as module docstring and "
            "the test wiring as dictionary to component code."
            ""
            "Note: "
            "Enabling this option leads to changed component code in the output of this request."
            " In particular the component code hash changes which in turn is used in the Python"
            " import module path. This affects serialized objects (e.g. trained models) based on"
            " this component: They cannot be deserialized in runtime containers / processes where"
            " the old component is not present anymore. When putting such components to hetida"
            " designer instances it is necessary to recreate such serialized objects."
        ),
    ),
    update_component_code: bool = Query(
        False,
        description=(
            "Set to true to update the component code, in particular the main function "
            "definition and the COMPONENT_INFO in the response of this. For example this "
            "can be used to update old, deprecated and since 0.9.5 from code non-importable"
            " @register decorator style components to the new more flexible  components with"
            " a COMPONENT_INFO dict."
            ""
            "Note: "
            "Enabling this option leads to changed component code in the output of this request."
            " In particular the component code hash changes which in turn is used in the Python"
            " import module path. This affects serialized objects (e.g. trained models) based on"
            " this component: They cannot be deserialized in runtime containers / processes where"
            " the old component is not present anymore. When putting such components to hetida"
            " designer instances it is necessary to recreate such serialized objects."
        ),
    ),
    strip_wirings: bool = Query(
        False,
        description=(
            "Whether test wirings should be completely removed and be replaced"
            " with an empty test wiring."
            " Note that expand_component_code needs to be true for this to affect"
            " the test wiring stored in the component code. In particular if component_as_code"
            " is true."
        ),
    ),
    strip_wirings_with_adapter_ids: set[StrictInt | StrictStr] = Query(
        set(),
        description="Remove all input wirings and output wirings from the trafo's"
        " test wiring with this adapter id. Can be provided multiple times."
        " In contrast to strip_wirings this allows to"
        " fine-granulary exclude only those parts of test wirings corresponding to"
        " adapters which are not present."
        " Note that expand_component_code needs to be true for this to affect"
        " the test wiring stored in the component code. In particular if component_as_code"
        " is true.",
        alias="strip_wirings_with_adapter_id",
    ),
    keep_only_wirings_with_adapter_ids: set[StrictInt | StrictStr] = Query(
        set(),
        description="In each test wiring keep only the input wirings and output wirings"
        " with the given adapter id. Can be set multiple times and then only wirings with"
        " any of the given ids are kept. If not set, this has no effect (use strip_wirings"
        " if you actually want to remove all wirings in the test wiring). A typical case"
        " is when you want to only keep the wirings with adapter id direct_provisioning,"
        " i.e. manual inputs of the test wiring, in order to remove dependencies from"
        " external adapters not present on the target hetida designer installation."
        " Note that expand_component_code needs to be true for this to affect"
        " the test wiring stored in the component code. In particular if component_as_code"
        " is true.",
        alias="keep_only_wirings_with_adapter_id",
    ),
    strip_release_wirings: bool = Query(
        False,
        description=(
            "Whether release wirings should be completely removed and be replaced"
            " with null."
            " Note that expand_component_code needs to be true for this to affect"
            " the release wiring stored in the component code. In particular if component_as_code"
            " is true."
        ),
    ),
    strip_release_wirings_with_adapter_ids: set[StrictInt | StrictStr] = Query(
        set(),
        description="Remove all input wirings and output wirings from the trafo's"
        " release wiring with this adapter id. Can be provided multiple times."
        " In contrast to strip_release_wirings this allows to"
        " fine-granulary exclude only those parts of release wirings corresponding to"
        " adapters which are not present."
        " Note that expand_component_code needs to be true for this to affect"
        " the release wiring stored in the component code. In particular if component_as_code"
        " is true.",
        alias="strip_release_wirings_with_adapter_id",
    ),
    keep_only_release_wirings_with_adapter_ids: set[StrictInt | StrictStr] = Query(
        set(),
        description="In each release wiring keep only the input wirings and output wirings"
        " with the given adapter id. Can be set multiple times and then only wirings with"
        " any of the given ids are kept. If not set, this has no effect (use strip_release_wirings"
        " if you actually want to remove all wirings in the release wiring). A typical case"
        " is when you want to only keep the wirings with adapter id direct_provisioning,"
        " i.e. manual inputs of the release wiring, in order to remove dependencies from"
        " external adapters not present on the target hetida designer installation."
        " Note that expand_component_code needs to be true for this to affect"
        " the release wiring stored in the component code. In particular if component_as_code"
        " is true.",
        alias="keep_only_release_wirings_with_adapter_id",
    ),
) -> list[TransformationRevision | str]:
    """Get all transformation revisions from the data base.

    Used by frontend for initial loading of all transformations to populate the sidebar
    and to export selected transformation revisions.

    The parameters filtering the transformation revisions are logically combined as follows
    * OR for the same filter, e.g. providing two ids will yield both trafos. For tags
      this can be changed to AND with tag_conjunction.
    * AND between different filters.
    """

    filter_params = FilterParams(
        type=type,
        state=state,
        categories=categories,
        category_prefix=category_prefix,
        revision_group_id=revision_group_id,
        ids=ids,
        names=names,
        tags=tags,
        tag_conjunction=tag_conjunction,
        include_dependencies=include_dependencies,
        include_deprecated=include_deprecated,
        unused=unused,
    )

    logger.info("get all transformation revisions with %s", repr(filter_params))

    try:
        transformation_revision_list = get_multiple_transformation_revisions(filter_params)
    except DBIntegrityError as err:
        msg = f"At least one entry in the DB is no valid transformation revision:\n{str(err)}"
        logger.error(msg)
        raise HTTPException(status.HTTP_500_INTERNAL_SERVER_ERROR, detail=msg) from err

    for tr in transformation_revision_list:
        tr.strip_wirings(
            strip_wiring=strip_wirings,
            strip_wirings_with_adapter_ids=strip_wirings_with_adapter_ids,
            keep_only_wirings_with_adapter_ids=keep_only_wirings_with_adapter_ids,
            strip_release_wiring=strip_release_wirings,
            strip_release_wirings_with_adapter_ids=strip_release_wirings_with_adapter_ids,
            keep_only_release_wirings_with_adapter_ids=keep_only_release_wirings_with_adapter_ids,
        )

    code_list: list[str] = []
    component_indices: list[int] = []

    component_indices = [
        index for index, tr in enumerate(transformation_revision_list) if tr.type == Type.COMPONENT
    ]
    component_indices.sort(reverse=True)

    if components_as_code:
        for index in component_indices:
            component_tr = transformation_revision_list.pop(index)
            code_list.append(
                change_code(component_tr, expand_component_code, update_component_code)
            )
    else:
        for index in component_indices:
            component_tr = transformation_revision_list[index]
            component_tr.content = change_code(
                component_tr, expand_component_code, update_component_code
            )

    flag_deprecated_operators(transformation_revision_list)
    return transformation_revision_list + code_list


@transformation_router.get(
    "/stubs",
    response_model=list[TransformationRevisionStub],
    summary="Returns combined list of all transformation revision stubs (components and workflows)",
    status_code=status.HTTP_200_OK,
    responses={
        status.HTTP_200_OK: {"description": "Successfully got all transformation revision stubs"}
    },
)
async def get_all_transformation_revision_stubs(
    type: Type  # noqa: A002
    | None = Query(
        None,
        description="Filter for specified type.",
    ),
    state: State | None = Query(
        None,
        description="Filter for specified state.",
    ),
    categories: list[ValidStr] | None = Query(
        None, description="Filter for specified list of categories.", alias="category"
    ),
    category_prefix: ValidStr | None = Query(
        None,
        description="Category prefix that must be matched exactly (case-sensitive).",
    ),
    revision_group_id: UUID | None = Query(
        None, description="Filter for specified revision group id."
    ),
    ids: list[UUID] | None = Query(
        None, description="Filter for specified list of ids.", alias="id"
    ),
    names: list[NonEmptyValidStr] | None = Query(
        None, description=("Filter for specified list of names."), alias="name"
    ),
    tags: list[Tag] | None = Query(
        None,
        description="Filter for specified list of tags. Combined as given by tag_conjunction.",
        alias="tag",
    ),
    tag_conjunction: TagConjunction = Query(
        TagConjunction.OR,
        description="Whether at least one (or) or all (and) of the specified tags are required.",
    ),
    include_deprecated: bool = Query(
        True,
        description=(
            "Set to False to omit transformation revisions with state DISABLED "
            "this will not affect included dependent transformation revisions."
        ),
    ),
) -> list[TransformationRevisionStub]:
    """Get all transformation revision stubs from the data base.

    This can be used to load available trafos as stubs, i.e.
    * including name, id, description, type, category, version_tag, state and so on
    * including io_interface
    * excluding test_wiring, release_wiring, documentation, content (component code
      or workflow internal structure)

    This endpoint can be used for example to find fitting (io_interface) trafos
    and offer them for configuration / usage in 3rd party applications.

    The parameters filtering the transformation revision stubs are logically combined as follows
    * OR for the same filter, e.g. providing two ids will yield both trafos. For tags
      this can be changed to AND with tag_conjunction.
    * AND between different filters.
    """

    filter_params = FilterParams(
        type=type,
        state=state,
        categories=categories,
        category_prefix=category_prefix,
        revision_group_id=revision_group_id,
        ids=ids,
        names=names,
        tags=tags,
        tag_conjunction=tag_conjunction,
        include_dependencies=False,
        include_deprecated=include_deprecated,
        unused=False,
    )

    logger.info("get all transformation revision stubs with %s", repr(filter_params))
    try:
        trafo_stubs = select_multiple_transformation_revision_stubs(
            type=filter_params.type,
            state=filter_params.state,
            categories=filter_params.categories,
            category_prefix=filter_params.category_prefix,
            revision_group_id=filter_params.revision_group_id,
            ids=filter_params.ids,
            names=filter_params.names,
            tags=filter_params.tags,
            tag_conjunction=filter_params.tag_conjunction,
            include_deprecated=filter_params.include_deprecated,
        )

    except DBIntegrityError as err:
        msg = f"At least one entry in the DB is no valid transformation revision:\n{str(err)}"
        logger.error(msg)
        raise HTTPException(status.HTTP_500_INTERNAL_SERVER_ERROR, detail=msg) from err

    return trafo_stubs


class RevisionSelectionOptions(NamedTuple):
    by: RevisionSelection
    include_deprecated: bool
    include_drafts: bool


def revision_selection_options(
    by: RevisionSelection = Query(
        RevisionSelection.LATEST,
        description=(
            "Select the latest revision (by release timestamp) or the highest revision"
            " (by semantic versioning of the version tags, ignoring revisions whose version"
            " tag is not a semantic version)."
        ),
    ),
    include_deprecated: bool = Query(
        False,
        description="Set to True to also consider deprecated revisions (state DISABLED).",
    ),
    include_drafts: bool = Query(
        False,
        description=(
            "Set to True to also consider revisions with state DRAFT. Only possible if by is"
            " highest, since drafts have no release timestamp."
        ),
    ),
) -> RevisionSelectionOptions:
    try:
        validate_revision_selection(by, include_drafts)
    except ValueError as err:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, detail=str(err)) from err
    return RevisionSelectionOptions(by, include_deprecated, include_drafts)


@transformation_router.get(
    "/revision_groups",
    response_model=list[TransformationRevision],
    response_model_exclude_none=True,  # needed because:
    # frontend handles attributes with value null in a different way than missing attributes
    summary="Returns the latest / highest transformation revision of each revision group",
    status_code=status.HTTP_200_OK,
    responses={
        status.HTTP_200_OK: {"description": "Successfully got the transformation revisions"},
        status.HTTP_422_UNPROCESSABLE_CONTENT: {
            "description": "Drafts can only be included for the highest revision"
        },
    },
)
async def get_selected_transformation_revisions_of_revision_groups(
    selection: Annotated[RevisionSelectionOptions, Depends(revision_selection_options)],
    type: Type  # noqa: A002
    | None = Query(
        None,
        description="Filter for specified type.",
    ),
    categories: list[ValidStr] | None = Query(
        None, description="Filter for specified list of categories.", alias="category"
    ),
    category_prefix: ValidStr | None = Query(
        None,
        description="Category prefix that must be matched exactly (case-sensitive).",
    ),
    revision_group_ids: list[UUID] | None = Query(
        None,
        description="Filter for specified list of revision group ids.",
        alias="revision_group_id",
    ),
    names: list[NonEmptyValidStr] | None = Query(
        None, description=("Filter for specified list of names."), alias="name"
    ),
    tags: list[Tag] | None = Query(
        None,
        description="Filter for specified list of tags. Combined as given by tag_conjunction.",
        alias="tag",
    ),
    tag_conjunction: TagConjunction = Query(
        TagConjunction.OR,
        description="Whether at least one (or) or all (and) of the specified tags are required.",
    ),
) -> list[TransformationRevision]:
    """Get the latest / highest transformation revision of each revision group.

    * latest: The revision with the newest release timestamp. This is the revision
      the execute-latest endpoints execute.
    * highest: The revision with the highest semantic version (see https://semver.org)
      as version tag. Pre-releases are lower than the corresponding release and build
      metadata is ignored. Revisions whose version tag is not a semantic version are
      ignored, so a revision can be prevented from becoming the highest by giving it
      such a version tag. This is the revision the execute-highest endpoints execute.

    By default only released revisions are considered. Deprecated revisions and, only
    for highest, drafts can be included.

    The filters are applied first: For each revision group with at least one revision
    matching all filters, the latest / highest of its revisions matching the filters is
    returned. The filters are logically combined as follows
    * OR for the same filter, e.g. providing two categories will yield revisions of both.
      For tags this can be changed to AND with tag_conjunction.
    * AND between different filters.

    The result is ordered by name and revision group id.
    """
    logger.info(
        "get %s transformation revision of each revision group with %s",
        selection.by,
        repr(selection),
    )
    try:
        transformation_revisions = load_selected_revisions(
            select_revision_ids_per_group(
                by=selection.by,
                include_deprecated=selection.include_deprecated,
                include_drafts=selection.include_drafts,
                type=type,
                categories=categories,
                category_prefix=category_prefix,
                revision_group_ids=revision_group_ids,
                names=names,
                tags=tags,
                tag_conjunction=tag_conjunction,
            )
        )
    except DBIntegrityError as err:
        msg = f"At least one entry in the DB is no valid transformation revision:\n{str(err)}"
        logger.error(msg)
        raise HTTPException(status.HTTP_500_INTERNAL_SERVER_ERROR, detail=msg) from err

    flag_deprecated_operators(transformation_revisions)
    return transformation_revisions


@transformation_router.get(
    "/revision_groups/stubs",
    response_model=list[TransformationRevisionStub],
    summary="Returns stubs of the latest / highest transformation revision of each revision group",
    status_code=status.HTTP_200_OK,
    responses={
        status.HTTP_200_OK: {"description": "Successfully got the transformation revision stubs"},
        status.HTTP_422_UNPROCESSABLE_CONTENT: {
            "description": "Drafts can only be included for the highest revision"
        },
    },
)
async def get_selected_transformation_revision_stubs_of_revision_groups(
    selection: Annotated[RevisionSelectionOptions, Depends(revision_selection_options)],
    type: Type  # noqa: A002
    | None = Query(
        None,
        description="Filter for specified type.",
    ),
    categories: list[ValidStr] | None = Query(
        None, description="Filter for specified list of categories.", alias="category"
    ),
    category_prefix: ValidStr | None = Query(
        None,
        description="Category prefix that must be matched exactly (case-sensitive).",
    ),
    revision_group_ids: list[UUID] | None = Query(
        None,
        description="Filter for specified list of revision group ids.",
        alias="revision_group_id",
    ),
    names: list[NonEmptyValidStr] | None = Query(
        None, description=("Filter for specified list of names."), alias="name"
    ),
    tags: list[Tag] | None = Query(
        None,
        description="Filter for specified list of tags. Combined as given by tag_conjunction.",
        alias="tag",
    ),
    tag_conjunction: TagConjunction = Query(
        TagConjunction.OR,
        description="Whether at least one (or) or all (and) of the specified tags are required.",
    ),
) -> list[TransformationRevisionStub]:
    """Get stubs of the latest / highest transformation revision of each revision group.

    The revisions are selected exactly as by the endpoint /transformations/revision_groups,
    see there. Stubs are described at the endpoint /transformations/stubs.
    """
    logger.info(
        "get stubs of %s transformation revision of each revision group with %s",
        selection.by,
        repr(selection),
    )
    try:
        trafo_stubs = load_selected_revision_stubs(
            select_revision_ids_per_group(
                by=selection.by,
                include_deprecated=selection.include_deprecated,
                include_drafts=selection.include_drafts,
                type=type,
                categories=categories,
                category_prefix=category_prefix,
                revision_group_ids=revision_group_ids,
                names=names,
                tags=tags,
                tag_conjunction=tag_conjunction,
            )
        )
    except DBIntegrityError as err:
        msg = f"At least one entry in the DB is no valid transformation revision:\n{str(err)}"
        logger.error(msg)
        raise HTTPException(status.HTTP_500_INTERNAL_SERVER_ERROR, detail=msg) from err

    return trafo_stubs


@transformation_router.get(
    "/revision_groups/{revision_group_id}",
    response_model=TransformationRevision,
    response_model_exclude_none=True,  # needed because:
    # frontend handles attributes with value null in a different way than missing attributes
    summary="Returns the latest / highest transformation revision of a revision group",
    status_code=status.HTTP_200_OK,
    responses={
        status.HTTP_200_OK: {"description": "Successfully got the transformation revision"},
        status.HTTP_404_NOT_FOUND: {
            "description": "The revision group has no revision which can be selected"
        },
        status.HTTP_422_UNPROCESSABLE_CONTENT: {
            "description": "Drafts can only be included for the highest revision"
        },
    },
)
async def get_selected_transformation_revision_of_revision_group(
    selection: Annotated[RevisionSelectionOptions, Depends(revision_selection_options)],
    revision_group_id: UUID = Path(
        ...,
        examples=[UUID("123e4567-e89b-12d3-a456-426614174000")],
    ),
) -> TransformationRevision:
    """Get the latest / highest transformation revision of a revision group.

    The revision is selected exactly as by the endpoint /transformations/revision_groups,
    see there. In particular it is the revision the execute-latest respectively
    execute-highest endpoints execute.
    """
    logger.info(
        "get %s transformation revision of revision group %s with %s",
        selection.by,
        revision_group_id,
        repr(selection),
    )
    try:
        transformation_revision = read_single_transformation_revision(
            select_revision_id_of_group(
                revision_group_id,
                by=selection.by,
                include_deprecated=selection.include_deprecated,
                include_drafts=selection.include_drafts,
            )
        )
    except DBNotFoundError as err:
        msg = (
            f"Could not find {selection.by} transformation revision"
            f" of revision group {revision_group_id}:\n{str(err)}"
        )
        logger.error(msg)
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail=msg) from err

    flag_deprecated_operators([transformation_revision])
    return transformation_revision


@transformation_router.get(
    "/revision_groups/{revision_group_id}/stub",
    response_model=TransformationRevisionStub,
    summary="Returns the stub of the latest / highest transformation revision of a revision group",
    status_code=status.HTTP_200_OK,
    responses={
        status.HTTP_200_OK: {"description": "Successfully got the transformation revision stub"},
        status.HTTP_404_NOT_FOUND: {
            "description": "The revision group has no revision which can be selected"
        },
        status.HTTP_422_UNPROCESSABLE_CONTENT: {
            "description": "Drafts can only be included for the highest revision"
        },
    },
)
async def get_selected_transformation_revision_stub_of_revision_group(
    selection: Annotated[RevisionSelectionOptions, Depends(revision_selection_options)],
    revision_group_id: UUID = Path(
        ...,
        examples=[UUID("123e4567-e89b-12d3-a456-426614174000")],
    ),
) -> TransformationRevisionStub:
    """Get the stub of the latest / highest transformation revision of a revision group.

    The revision is selected exactly as by the endpoint /transformations/revision_groups,
    see there. In particular it is the revision the execute-latest respectively
    execute-highest endpoints execute. Stubs are described at the endpoint
    /transformations/stubs.
    """
    logger.info(
        "get stub of %s transformation revision of revision group %s with %s",
        selection.by,
        revision_group_id,
        repr(selection),
    )
    try:
        trafo_stub = read_single_transformation_revision_stub(
            select_revision_id_of_group(
                revision_group_id,
                by=selection.by,
                include_deprecated=selection.include_deprecated,
                include_drafts=selection.include_drafts,
            )
        )
    except DBNotFoundError as err:
        msg = (
            f"Could not find {selection.by} transformation revision"
            f" of revision group {revision_group_id}:\n{str(err)}"
        )
        logger.error(msg)
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail=msg) from err

    return trafo_stub


@transformation_router.get(
    "/{id}",
    response_model=TransformationRevision,
    response_model_exclude_none=True,  # needed because:
    # frontend handles attributes with value null in a different way than missing attributes
    summary="Returns the transformation revision with the given id.",
    status_code=status.HTTP_200_OK,
    responses={status.HTTP_200_OK: {"description": "Successfully got the transformation revision"}},
)
async def get_transformation_revision_by_id(
    id: UUID = Path(  # noqa: A002
        ...,
        examples=[UUID("123e4567-e89b-12d3-a456-426614174000")],
    ),
) -> TransformationRevision:
    logger.info("get transformation revision %s", id)

    try:
        transformation_revision = read_single_transformation_revision(id)
        logger.info("found transformation revision with id %s", id)
    except DBNotFoundError as err:
        msg = f"Could not find transformation revision {id}:\n{str(err)}"
        logger.error(msg)
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail=msg) from err

    logger.debug(transformation_revision.model_dump_json())

    flag_deprecated_operators([transformation_revision])
    return transformation_revision


@transformation_router.get(
    "/{id}/containing_workflows",
    response_model=list[ContainingWorkflow],
    summary="Returns the workflows containing the transformation revision directly or nested.",
    status_code=status.HTTP_200_OK,
    responses={
        status.HTTP_200_OK: {"description": "Successfully got the containing workflows"},
        status.HTTP_404_NOT_FOUND: {"description": "Transformation revision not found"},
    },
)
async def get_containing_workflows(
    id: UUID = Path(  # noqa: A002
        ...,
        examples=[UUID("123e4567-e89b-12d3-a456-426614174000")],
    ),
) -> list[ContainingWorkflow]:
    """Get the workflows which contain the transformation revision

    This includes workflows which contain it only nested, i.e. as operator of a workflow
    which is itself contained in them, at arbitrary nesting depth. Imports of components
    in the code of other components are not taken into account.
    """
    logger.info("get workflows containing transformation revision %s", id)

    try:
        return select_containing_workflows(id)
    except DBNotFoundError as err:
        msg = f"Could not find transformation revision {id}:\n{str(err)}"
        logger.error(msg)
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail=msg) from err


@transformation_router.put(
    "",
    status_code=status.HTTP_207_MULTI_STATUS,
    summary="Update (import) a list of transformation revisions",
    responses={
        status.HTTP_207_MULTI_STATUS: {
            "description": (
                "Processed request to update multiple transformation revisions. "
                "See response for details."
            )
        }
    },
)
async def update_transformation_revisions(
    updated_transformation_revisions_and_code_strings: list[TransformationRevision | str],
    response: Response,
    type: Type  # noqa: A002
    | None = Query(
        None,
        description="Filter for specified type.",
    ),
    state: State | None = Query(
        None,
        description="Filter for specified state.",
    ),
    categories: list[ValidStr] | None = Query(
        None, description="Filter for specified list of categories.", alias="category"
    ),
    category_prefix: str | None = Query(
        None,
        description="Category prefix that must be matched exactly (case-sensitive).",
    ),
    revision_group_id: UUID | None = Query(
        None, description="Filter for specified revision group id."
    ),
    ids: list[UUID] | None = Query(
        None, description="Filter for specified list of ids.", alias="id"
    ),
    names: list[NonEmptyValidStr] | None = Query(
        None, description=("Filter for specified list of names."), alias="name"
    ),
    tags: list[Tag] | None = Query(
        None,
        description="Filter for specified list of tags. Combined as given by tag_conjunction.",
        alias="tag",
    ),
    tag_conjunction: TagConjunction = Query(
        TagConjunction.OR,
        description="Whether at least one (or) or all (and) of the specified tags are required.",
    ),
    release_drafts: bool = Query(
        False, description="If true, all trafos in draft state will be released"
    ),
    include_deprecated: bool = Query(
        True,
        description=(
            "Set to False to omit transformation revisions with state DISABLED "
            "this will not affect included dependent transformation revisions"
        ),
    ),
    include_dependencies: bool = Query(
        True,
        description=(
            "Set to True to additionally import those transformation revisions "
            "of the provided trafos that the selected/filtered ones depend on."
        ),
    ),
    allow_overwrite_released: bool = Query(False, description="Only set to True for deployment."),
    update_component_code: bool = Query(True, description="Only set to False for deployment."),
    expand_component_code: bool = Query(False, description="Extend with wirings etc."),
    strip_wirings: bool = Query(
        False,
        description=(
            "Whether test wirings should be removed before importing."
            "This can be necessary if an adapter used in a test wiring is not "
            "available on this system."
        ),
    ),
    strip_wirings_with_adapter_ids: set[StrictInt | StrictStr] = Query(
        set(),
        description="Remove all input wirings and output wirings from the trafo's"
        " test wiring with this adapter id. Can be provided multiple times."
        " In contrast to strip_wirings this allows to"
        " fine-granulary exclude only those parts of test wirings corresponding to"
        " adapters which are not present.",
        alias="strip_wirings_with_adapter_id",
    ),
    keep_only_wirings_with_adapter_ids: set[StrictInt | StrictStr] = Query(
        set(),
        description="In each test wiring keep only the input wirings and output wirings"
        " with the given adapter id. Can be set multiple times and then only wirings with"
        " any of the given ids are kept. If not set, this has no effect (use strip_wirings"
        " if you actually want to remove all wirings in the test wiring). A typical case"
        " is when you want to only keep the wirings with adapter id direct_provisioning,"
        " i.e. manual inputs of the test wiring, in order to remove dependencies from"
        " external adapters not present on the target hetida designer installation.",
        alias="keep_only_wirings_with_adapter_id",
    ),
    strip_release_wirings: bool = Query(
        False,
        description=(
            "Whether release wirings should be removed before importing."
            "This can be necessary if an adapter used in a release wiring is not "
            "available on this system."
        ),
    ),
    strip_release_wirings_with_adapter_ids: set[StrictInt | StrictStr] = Query(
        set(),
        description="Remove all input wirings and output wirings from the trafo's"
        " release wiring with this adapter id. Can be provided multiple times."
        " In contrast to strip_release_wirings this allows to"
        " fine-granulary exclude only those parts of release wirings corresponding to"
        " adapters which are not present.",
        alias="strip_release_wirings_with_adapter_id",
    ),
    keep_only_release_wirings_with_adapter_ids: set[StrictInt | StrictStr] = Query(
        set(),
        description="In each release wiring keep only the input wirings and output wirings"
        " with the given adapter id. Can be set multiple times and then only wirings with"
        " any of the given ids are kept. If not set, this has no effect (use strip_release_wirings"
        " if you actually want to remove all wirings in the release wiring). A typical case"
        " is when you want to only keep the wirings with adapter id direct_provisioning,"
        " i.e. manual inputs of the release wiring, in order to remove dependencies from"
        " external adapters not present on the target hetida designer installation.",
        alias="keep_only_release_wirings_with_adapter_id",
    ),
    abort_on_error: bool = Query(
        False,
        description=(
            "If updating/creating fails for some trafo revisions and this setting is true,"
            " no attempt will be made to update/create the remaining trafo revs."
            " Note that the order in which updating/creating happens may differ from"
            " the ordering of the provided list since they are ordered by dependency"
            " relation before trying to process them. So it may be difficult to determine."
            " which trafos have been skipped / are missing and which have been successfully"
            " processed. Note that already processed actions will not be reversed."
        ),
    ),
    deprecate_older_revisions: bool = Query(
        False,
        description=(
            "Whether older revisions in the same trafo revision group should be deprecated."
            " If this is True, this is done for every revision group for which any trafo"
            " rev passes the filters and even for those that are included as dependencies"
            " via the include_dependencies property of the filter params!"
            " Note that this might not be done if abort_on_error is True and there is"
            " an error anywhere."
        ),
    ),
) -> dict[UUID | str, TrafoUpdateProcessSummary]:
    """Update/store multiple transformation revisions

    This updates or creates the given transformation revisions. Automatically
    determines correct order (by dependency / nesting) so that depending trafo
    revisions can be provided in arbitrary order to this endpoint.

    Returns detailed info about success/failure for each transformation revision.

    This endpoint can be used to import related sets of transformation revisions.
    Such a set does not have to be closed under dependency relation, e.g. elements
    of it can refer base components.

    This endpoint allows for filltering transformation revisions like the corresponding
    get endpoint. This means of all provided trafos in the payload only those matching the
    filter parameters will be updated/stored. Transformation revisions that where excluded
    will be marked as ignored in the response.

    The parameters filtering the transformation revisions are logically combined as follows
    * OR for the same filter, e.g. providing two ids will store both trafos. For tags
      this can be changed to AND with tag_conjunction.
    * AND between different filters.
    """
    filter_params = FilterParams(
        type=type,
        state=state,
        categories=categories,
        category_prefix=category_prefix,
        revision_group_id=revision_group_id,
        ids=ids,
        names=names,
        tags=tags,
        tag_conjunction=tag_conjunction,
        include_deprecated=include_deprecated,
        include_dependencies=include_dependencies,
    )

    multi_import_config = MultipleTrafosUpdateConfig(
        allow_overwrite_released=allow_overwrite_released,
        update_component_code=update_component_code,
        expand_component_code=expand_component_code,
        strip_wirings=strip_wirings,
        strip_wirings_with_adapter_ids=strip_wirings_with_adapter_ids,
        keep_only_wirings_with_adapter_ids=keep_only_wirings_with_adapter_ids,
        strip_release_wirings=strip_release_wirings,
        strip_release_wirings_with_adapter_ids=strip_release_wirings_with_adapter_ids,
        keep_only_release_wirings_with_adapter_ids=keep_only_release_wirings_with_adapter_ids,
        abort_on_error=abort_on_error,
        deprecate_older_revisions=deprecate_older_revisions,
    )

    updated_transformation_revisions: list[TransformationRevision] = []
    updated_component_code_strings: list[str] = []
    for item in updated_transformation_revisions_and_code_strings:
        if isinstance(item, TransformationRevision):
            updated_transformation_revisions.append(item)
        else:
            updated_component_code_strings.append(item)

    broken_component_codes: list[tuple[str, str]] = []
    for ccs in updated_component_code_strings:
        try:
            tr = transformation_revision_from_python_code(ccs)
        except ComponentCodeImportError as error:
            broken_component_codes.append((str(error), ccs))
        else:
            updated_transformation_revisions.append(tr)

    if release_drafts:
        for trafo in updated_transformation_revisions:
            if trafo.state is State.DRAFT:
                trafo.release()

    importable = Importable(
        transformation_revisions=updated_transformation_revisions,
        import_config=ImportSourceConfig(
            filter_params=filter_params, update_config=multi_import_config
        ),
    )

    try:
        success_per_trafo = import_importable(importable)
    except NestingLevelCycleDetected as e:
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="Dependency cycle detected in filtered trafos:\nstr(e)",
        ) from e
    except MissingReferencedTransformation as e:
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="Missing dependency in provided transformations\nstr(e)",
        ) from e

    for msg, ccs in broken_component_codes:
        success_per_trafo[ccs] = TrafoUpdateProcessSummary(
            status=UpdateProcessStatus.FAILED,
            msg=msg,
            name="UNKNOWN",
            version_tag="UNKNOWN",
        )

    response.status_code = status.HTTP_207_MULTI_STATUS

    return success_per_trafo


@transformation_router.put(
    "/{id}/upgrade_operators/{operator_id}",
    response_model=UpdatedTransformationRevision,
    response_model_exclude_none=True,  # needed because:
    # frontend handles attributes with value null in a different way than missing attributes
    summary=(
        "Upgrade an operator in a DRAFT workflow transformation revision to a provided revision."
    ),
    status_code=status.HTTP_201_CREATED,
    responses={
        status.HTTP_201_CREATED: {
            "description": "Successfully updated the transformation revision"
        },
        status.HTTP_422_UNPROCESSABLE_CONTENT: {
            "description": "Id from path does not match id from object in request body"
        },
        status.HTTP_409_CONFLICT: {
            "description": "DB entry is not modifiable due to status or non-matching types"
        },
    },
)
async def upgrade_workflow_operator_with_new_rev(  # noqa: PLR0915, PLR0912
    id: UUID,  # noqa: A002
    operator_id: UUID,
    updated_transformation_revision: TransformationRevision,
    new_operator_transformation_revision_id: UUID = Query(
        ..., description="The new transformation revision for the provided operator."
    ),
    allow_overwrite_released: bool = Query(False, description="Only set to True for deployment"),
    update_component_code: bool = Query(True, description="Only set to False for deployment"),
    expand_component_code: bool = Query(False, description="Expand with wirings etc."),
    strip_wiring: bool = Query(False, description="Set to True to discard test wiring"),
) -> UpdatedTransformationRevision:
    logger.info(
        "Upgrade workflow operator %s in workflow %s with trafo revision %s",
        operator_id,
        id,
        new_operator_transformation_revision_id,
    )
    if updated_transformation_revision.type is not Type.WORKFLOW:
        msg = (
            f"Transformation {updated_transformation_revision.name} "
            f"({updated_transformation_revision.version_tag}) with id "
            f"{updated_transformation_revision.id} is"
            " not a workflow. Cannot upgrade operator."
        )
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, detail=msg)

    if updated_transformation_revision.state is not State.DRAFT:
        msg = (
            f"Workflow {updated_transformation_revision.name} "
            f"({updated_transformation_revision.version_tag}) with id "
            f"{updated_transformation_revision.id} does"
            " not have state DRAFT. Cannot upgrade operator."
        )
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, detail=msg)

    if id != updated_transformation_revision.id:
        msg = (
            f"The id {id} does not match the id of the provided "
            f"transformation revision {updated_transformation_revision.id}"
        )
        logger.error(msg)
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, detail=msg)

    workflow_content = updated_transformation_revision.content
    assert isinstance(workflow_content, WorkflowContent)  # noqa: S101 # for mypy

    ops = [op for op in workflow_content.operators if op.id == operator_id]
    if len(ops) != 1:
        msg = (
            f"Got {len(ops)} operators in workflow {id} with the provided id {operator_id}."
            " Need exactly 1. Aborting operator upgrade"
        )
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, detail=msg)
    operator = ops[0]

    try:
        possibly_newer_trafo = read_single_transformation_revision(
            id=new_operator_transformation_revision_id
        )
        logger.info(
            "Found requested new transformation revision with id %s for operator %s in workflow %s",
            new_operator_transformation_revision_id,
            operator_id,
            id,
        )
    except DBNotFoundError as err:
        msg = (
            "Could not find requested new transformation revision with id"
            f" {new_operator_transformation_revision_id} for operator {operator_id} "
            f"in workflow {id}:\n{str(err)}"
        )
        logger.error(msg)
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail=msg) from err

    if possibly_newer_trafo.revision_group_id != operator.revision_group_id:
        msg = (
            f"In provided workflow {id} the revision_group_id of operator {operator_id}."
            " Does not agree with that of the fetched new trafo "
            f"rev {new_operator_transformation_revision_id}. Cannot upgrade."
        )
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, detail=msg)

    upgrade_workflow_operator_in_place(
        updated_transformation_revision, operator_id, operator, possibly_newer_trafo
    )

    try:
        persisted_transformation_revision = (
            UpdatedTransformationRevision.from_transformation_revision(
                update_or_create_single_transformation_revision(
                    updated_transformation_revision,
                    allow_overwrite_released=allow_overwrite_released,
                    update_component_code=update_component_code,
                    expand_component_code=expand_component_code,
                    strip_wiring=strip_wiring,
                ),
                update_state=TrafoUpdateState.SUCCESS,
            )
        )
        logger.info("updated transformation revision %s", id)
    except DBIntegrityError as err:
        msg = f"Integrity error in DB when trying to access entry for id {id}:\n{str(err)}"
        logger.error(msg)
        raise HTTPException(status.HTTP_500_INTERNAL_SERVER_ERROR, detail=msg) from err

    except DBNestingCycleDetected as err:
        msg = f"Cycle detected when trying to upgrade operator in {id}:\n{str(err)}. Resetting."
        logger.warning(msg)
        try:
            persisted_transformation_revision = UpdatedTransformationRevision.from_transformation_revision(  # noqa: E501
                read_single_transformation_revision(id),
                update_state=TrafoUpdateState.RESETTED_FROM_DB_BECAUSE_CHANGES_INTRODUCING_CYCLES_NOT_ALLOWED,
            )
        except DBNotFoundError as err:
            msg = f"Could not find transformation revision {id}:\n{str(err)}"
            logger.error(msg)
            raise HTTPException(status.HTTP_404_NOT_FOUND, detail=msg) from err
    except DBNotFoundError as err:
        msg = f"Not found error in DB when trying to access entry for id {id}:\n{str(err)}"
        logger.error(msg)
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail=msg) from err
    except ModelConstraintViolation as err:
        msg = f"Update forbidden for transformation with id {id}:\n{str(err)}s"
        logger.error(msg)
        raise HTTPException(status.HTTP_409_CONFLICT, detail=msg) from err

    logger.debug(persisted_transformation_revision.model_dump_json(indent=2))

    flag_deprecated_operators([persisted_transformation_revision])
    return persisted_transformation_revision


@transformation_router.put(
    "/{id}/upgrade_operators",
    response_model=UpdatedTransformationRevision,
    response_model_exclude_none=True,  # needed because:
    # frontend handles attributes with value null in a different way than missing attributes
    summary="Upgrade operators in a DRAFT workflow transformation revision.",
    status_code=status.HTTP_201_CREATED,
    responses={
        status.HTTP_201_CREATED: {
            "description": "Successfully updated the transformation revision"
        },
        status.HTTP_422_UNPROCESSABLE_CONTENT: {
            "description": "Id from path does not match id from object in request body"
        },
        status.HTTP_409_CONFLICT: {
            "description": "DB entry is not modifiable due to status or non-matching types"
        },
    },
)
async def upgrade_workflow_operators(  # noqa: PLR0915, PLR0912
    id: UUID,  # noqa: A002
    updated_transformation_revision: TransformationRevision,
    allow_overwrite_released: bool = Query(False, description="Only set to True for deployment"),
    update_component_code: bool = Query(True, description="Only set to False for deployment"),
    expand_component_code: bool = Query(False, description="Expand with wirings etc."),
    strip_wiring: bool = Query(False, description="Set to True to discard test wiring"),
) -> UpdatedTransformationRevision:
    """Upgrade the operators of a DRAFT workflow transformation revision.

    * Operators of DRAFT transformation revisions are updated to the current state of
      their transformation revision.
    * Operators of RELEASED or DISABLED transformation revisions are upgraded to the latest
      released revision of their revision group. This is the revision provided by the
      endpoint /transformations/revision_groups/{revision_group_id} with by=latest and executed
      by the execute-latest endpoints. If their revision group has no released revision, they
      are kept.
    """
    logger.info("Upgrade workflow %s operators", id)

    if updated_transformation_revision.type is not Type.WORKFLOW:
        msg = (
            f"Transformation {updated_transformation_revision.name} "
            f"({updated_transformation_revision.version_tag}) with id "
            f"{updated_transformation_revision.id} is"
            " not a workflow. Cannot upgrade operators."
        )
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, detail=msg)

    if updated_transformation_revision.state is not State.DRAFT:
        msg = (
            f"Workflow {updated_transformation_revision.name} "
            f"({updated_transformation_revision.version_tag}) with id "
            f"{updated_transformation_revision.id} does"
            " not have state DRAFT. Cannot upgrade operators."
        )
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, detail=msg)

    if id != updated_transformation_revision.id:
        msg = (
            f"The id {id} does not match the id of the provided "
            f"transformation revision {updated_transformation_revision.id}"
        )
        logger.error(msg)
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, detail=msg)

    # TODO: expose options "only_check_deprecated" and "by"
    try:
        upgraded_operators_trafo_rev = upgrade_operators_in_workflow(
            updated_transformation_revision,
            only_check_deprecated=False,
            by=RevisionSelection.LATEST,
        )
    except DBIntegrityError as err:
        msg = f"Integrity error in DB when upgrading operators for id {id}:\n{str(err)}"
        logger.error(msg)
        raise HTTPException(status.HTTP_500_INTERNAL_SERVER_ERROR, detail=msg) from err
    except DBNestingCycleDetected as err:
        msg = f"Cycle detected when trying to upgrade operators in {id}:\n{str(err)}. Resetting."
        logger.warning(msg)
        try:
            upgraded_operators_trafo_rev = read_single_transformation_revision(id)
        except DBNotFoundError as err:
            msg = f"Could not find transformation revision {id}:\n{str(err)}"
            logger.error(msg)
            raise HTTPException(status.HTTP_404_NOT_FOUND, detail=msg) from err
    except DBNotFoundError as err:
        msg = f"Not found error in DB when upgrading operators for id {id}:\n{str(err)}"
        logger.error(msg)
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail=msg) from err

    try:
        persisted_transformation_revision = (
            UpdatedTransformationRevision.from_transformation_revision(
                update_or_create_single_transformation_revision(
                    upgraded_operators_trafo_rev,
                    allow_overwrite_released=allow_overwrite_released,
                    update_component_code=update_component_code,
                    expand_component_code=expand_component_code,
                    strip_wiring=strip_wiring,
                ),
                update_state=TrafoUpdateState.SUCCESS,
            )
        )
        logger.info("updated transformation revision %s", id)
    except DBIntegrityError as err:
        msg = f"Integrity error in DB when trying to access entry for id {id}:\n{str(err)}"
        logger.error(msg)
        raise HTTPException(status.HTTP_500_INTERNAL_SERVER_ERROR, detail=msg) from err
    except DBNestingCycleDetected as err:
        msg = f"Cycle detected when trying to upgrade operators in {id}:\n{str(err)}. Resetting."
        logger.warning(msg)
        try:
            persisted_transformation_revision = UpdatedTransformationRevision.from_transformation_revision(  # noqa: E501
                read_single_transformation_revision(id),
                update_state=TrafoUpdateState.RESETTED_FROM_DB_BECAUSE_CHANGES_INTRODUCING_CYCLES_NOT_ALLOWED,
            )
        except DBNotFoundError as err:
            msg = f"Could not find transformation revision {id}:\n{str(err)}"
            logger.error(msg)
            raise HTTPException(status.HTTP_404_NOT_FOUND, detail=msg) from err
    except DBNotFoundError as err:
        msg = f"Not found error in DB when trying to access entry for id {id}:\n{str(err)}"
        logger.error(msg)
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail=msg) from err
    except ModelConstraintViolation as err:
        msg = f"Update forbidden for transformation with id {id}:\n{str(err)}s"
        logger.error(msg)
        raise HTTPException(status.HTTP_409_CONFLICT, detail=msg) from err
    if get_config().log_updated_trafo_revision:
        logger.debug(
            "Updated trafo",
            extra={"updated_trafo": persisted_transformation_revision.model_dump(mode="json")},
        )

    flag_deprecated_operators([persisted_transformation_revision])
    return persisted_transformation_revision


@transformation_router.put(
    "/{id}",
    response_model=UpdatedTransformationRevision,
    response_model_exclude_none=True,  # needed because:
    # frontend handles attributes with value null in a different way than missing attributes
    summary="Updates a transformation revision.",
    status_code=status.HTTP_201_CREATED,
    responses={
        status.HTTP_201_CREATED: {
            "description": "Successfully updated the transformation revision"
        },
        status.HTTP_422_UNPROCESSABLE_CONTENT: {
            "description": "Id from path does not match id from object in request body"
        },
        status.HTTP_409_CONFLICT: {
            "description": "DB entry is not modifiable due to status or non-matching types"
        },
    },
)
async def update_transformation_revision(
    id: UUID,  # noqa: A002
    updated_transformation_revision: TransformationRevision,
    allow_overwrite_released: bool = Query(False, description="Only set to True for deployment"),
    update_component_code: bool = Query(True, description="Only set to False for deployment"),
    expand_component_code: bool = Query(False, description="Expand with wirings etc."),
    strip_wiring: bool = Query(False, description="Set to True to discard test wiring"),
) -> UpdatedTransformationRevision:
    """Update or store a transformation revision in the database.

    If no DB entry with the provided id is found, it will be created.

    Updating a transformation revision is only possible if it is in state DRAFT
    or to change the state from RELEASED to DISABLED.

    Unset attributes of the json sent in the request body will be set to default values,
    possibly changing the attribute saved in the DB.
    """

    logger.info("update transformation revision %s", id)

    if id != updated_transformation_revision.id:
        msg = (
            f"The id {id} does not match the id of the provided "
            f"transformation revision {updated_transformation_revision.id}"
        )
        logger.error(msg)
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, detail=msg)

    try:
        persisted_transformation_revision = (
            UpdatedTransformationRevision.from_transformation_revision(
                update_or_create_single_transformation_revision(
                    updated_transformation_revision,
                    allow_overwrite_released=allow_overwrite_released,
                    update_component_code=update_component_code,
                    expand_component_code=expand_component_code,
                    strip_wiring=strip_wiring,
                ),
                update_state=TrafoUpdateState.SUCCESS,
            )
        )
        logger.info("updated transformation revision %s", id)
    except DBIntegrityError as err:
        msg = f"Integrity error in DB when trying to access entry for id {id}:\n{str(err)}"
        logger.error(msg)
        raise HTTPException(status.HTTP_500_INTERNAL_SERVER_ERROR, detail=msg) from err
    except ComponentImportComponentError as err:
        msg = (
            "Error while checking component imports for component"
            f" {updated_transformation_revision.name}"
            f" ({updated_transformation_revision.version_tag})"
            f" with id {updated_transformation_revision.id}:\n{str(err)}"
        )
        logger.warning(msg)
        try:
            persisted_transformation_revision = (
                UpdatedTransformationRevision.from_transformation_revision(  # noqa: E501
                    read_single_transformation_revision(id),
                    update_state=TrafoUpdateState.UNALLOWED_COMPONENT_IMPORTS,
                )
            )
        except DBNotFoundError as err:
            msg = f"Could not find transformation revision {id}:\n{str(err)}"
            logger.error(msg)
            raise HTTPException(status.HTTP_404_NOT_FOUND, detail=msg) from err

    except DBNestingCycleDetected as err:
        msg = f"Cycle detected when trying to upgrade operator in {id}:\n{str(err)}. Resetting."
        logger.warning(msg)
        try:
            persisted_transformation_revision = UpdatedTransformationRevision.from_transformation_revision(  # noqa: E501
                read_single_transformation_revision(id),
                update_state=TrafoUpdateState.RESETTED_FROM_DB_BECAUSE_CHANGES_INTRODUCING_CYCLES_NOT_ALLOWED,
            )
        except DBNotFoundError as err:
            msg = f"Could not find transformation revision {id}:\n{str(err)}"
            logger.error(msg)
            raise HTTPException(status.HTTP_404_NOT_FOUND, detail=msg) from err
    except DBNotFoundError as err:
        msg = f"Not found error in DB when trying to access entry for id {id}:\n{str(err)}"
        logger.error(msg)
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail=msg) from err
    except ModelConstraintViolation as err:
        msg = f"Update forbidden for transformation with id {id}:\n{str(err)}s"
        logger.error(msg)
        raise HTTPException(status.HTTP_409_CONFLICT, detail=msg) from err
    except ParseDefaultValueError as err:
        msg = f"Update impossible for transformation with id {id}:\n{str(err)}s"
        logger.error(msg)
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, detail=msg) from err

    if get_config().log_updated_trafo_revision:
        logger.debug(
            "Updated trafo",
            extra={"updated_trafo": persisted_transformation_revision.model_dump(mode="json")},
        )

    flag_deprecated_operators([persisted_transformation_revision])
    return persisted_transformation_revision


@transformation_router.delete(
    "/{id}",
    summary="Deletes a transformation revision.",
    status_code=status.HTTP_204_NO_CONTENT,
    responses={
        status.HTTP_204_NO_CONTENT: {
            "description": "Successfully deleted the transformation revision"
        },
        status.HTTP_409_CONFLICT: {
            "description": "Transformation revision is already released or deprecated"
        },
    },
)
async def delete_transformation_revision(
    id: UUID,  # noqa: A002
    ignore_state: bool = Query(
        False,
        description=(
            "Set to true to enable deletion of released and deprecated transformation revisions"
        ),
    ),
) -> None:
    """Delete a transformation revision from the data base.

    Deleting a transformation revision is only possible if it is in state DRAFT.
    """

    logger.info("delete transformation revision %s", id)

    try:
        delete_single_transformation_revision(id, ignore_state=ignore_state)
        logger.info("deleted transformation revision %s", id)

    except DBNotFoundError as err:
        msg = f"Could not find transformation revision {id}:\n{str(err)}"
        logger.error(msg)
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail=msg) from err

    except (ModelConstraintViolation, DBIntegrityError) as err:
        msg = f"Could not delete transformation revision {id}:\n{str(err)}"
        logger.error(msg)
        raise HTTPException(status.HTTP_409_CONFLICT, detail=msg) from err


async def handle_trafo_revision_execution_request(
    exec_by_id: ExecByIdInput,
) -> ExecutionResponseFrontendDto:
    try:
        exec_response = await perf_measured_execute_trafo_rev(exec_by_id)

    except TrafoExecutionInputValidationError as err:
        msg = (
            "Could not validate execution input"
            f"\n{exec_by_id.model_dump_json(indent=2)}:\n{str(err)}"
        )
        logger.error(msg)
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, detail=msg) from err

    except TrafoExecutionNotFoundError as err:
        msg = f"Could not find transformation revision {exec_by_id.id}:\n{str(err)}"
        logger.error(msg)
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail=msg) from err

    except (ComponentImportCycleError, TrafoExecutionComponentImportCycleError) as err:
        msg = f"Detected component import cycle:\n{str(err)}"
        logger.error(msg)
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, detail=msg) from err

    except TrafoExecutionComponentImportsLoadingError as err:
        msg = f"Could not load some component import components:\n{str(err)}"
        logger.error(msg)
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, detail=msg) from err

    except TrafoExecutionComponentAdapterComponentsNotFound as err:
        msg = (
            "Could not find component revision for component adapter wirings or"
            " could not validate them as suitable component sources/sinks when"
            f" executing {exec_by_id.id}:\n{str(err)} with wiring\n{exec_by_id.wiring}."
            f" Exception was:\n{str(err)}"
        )
        logger.error(msg)
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail=msg) from err

    except TrafoExecutionRuntimeHttpStatusError as err:
        # actually 4xx or 5xx
        msg = (
            f"Https status error during execution of transformation {exec_by_id.id} in external"
            f" runtime service:\n{str(err)}"
        )
        logger.error(msg)
        raise HTTPException(status.HTTP_500_INTERNAL_SERVER_ERROR, detail=msg) from err

    except TrafoExecutionRuntimeConnectionError as err:
        msg = f"Could not connect to runtime to execute transformation {exec_by_id.id}:\n{str(err)}"
        logger.error(msg)
        raise HTTPException(status.HTTP_500_INTERNAL_SERVER_ERROR, detail=msg) from err

    except TrafoExecutionResultValidationError as err:
        msg = f"Could not validate execution result for transformation {exec_by_id.id}:\n{str(err)}"
        logger.error(msg)
        raise HTTPException(status.HTTP_400_BAD_REQUEST, detail=msg) from err

    return exec_response


@transformation_router.post(
    "/execute",
    response_model=ExecutionResponseFrontendDto,
    summary="Executes a transformation revision",
    status_code=status.HTTP_200_OK,
    responses={
        status.HTTP_200_OK: {"description": "Successfully executed the transformation revision"}
    },
    dependencies=[Depends(inject_runtime_http_client)],
)
async def execute_transformation_revision_endpoint(
    exec_by_id: ExecByIdInput,
) -> MsgSpecJSONResponse:
    """Execute a transformation revision.

    The transformation will be loaded from the DB and executed with the wiring sent in the request
    body.

    The test wiring will not be updated.
    """
    with logfire.span(
        "backend execution request handling without fastapi parsing",
        trafo_id=str(exec_by_id.id),
        job_id=str(exec_by_id.job_id),
        hierarchy_object=exec_by_id.runtime_execution_context.hierarchy_object,
    ) as backend_exec_span:
        exec_result = await handle_trafo_revision_execution_request(exec_by_id)

        backend_exec_span.set_attribute("trafo_name", exec_result.tr_name)
        backend_exec_span.set_attribute("trafo_tag", exec_result.tr_tag)

        with logfire.span("backend execution result serialization without fastapi"):
            dict_like_json_serializable_obj = handle_frontend_exec_response_dict_serialisation(
                exec_result
            )
            msgspec_result = MsgSpecJSONResponse(content=dict_like_json_serializable_obj)

    return msgspec_result


def build_unittest_payload(trafo: TransformationRevision) -> UnitTestPayload:
    """Build the unittest payload for a component transformation revision

    Resolves component imports (components importing components via import_comp)
    so that they can be provided to the pytest process, analogously to how they
    are provided in the execution context during ordinary execution.
    """
    assert isinstance(trafo.content, str)  # noqa: S101 # for mypy

    try:
        imported_components_dict = read_component_imports_recursively([trafo])
    except DBNotFoundError as e:
        msg = (
            f"Could not find a component imported (via import_comp) by component"
            f" {trafo.name} ({trafo.version_tag}) with id {str(trafo.id)} in db"
            f" for unittesting. Error was:\n{str(e)}"
        )
        logger.error(msg)
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail=msg) from e
    except CodeParsingException as e:
        # e.g. syntax errors in the component code. Proceed without import context:
        # the pytest run itself will surface the actual problem to the user in a
        # more helpful way than an http error could.
        msg = (
            f"Could not parse component code for resolving component imports for"
            f" unittesting component {trafo.name} ({trafo.version_tag}) with id"
            f" {str(trafo.id)}. Proceeding without resolved component imports."
            f" Error was:\n{str(e)}"
        )
        logger.warning(msg)
        imported_components_dict = {}

    all_components = [trafo, *imported_components_dict.values()]

    return UnitTestPayload(
        component_code=trafo.content,
        code_modules=list(
            {(cm := comp.to_code_module()).uuid: cm for comp in all_components}.values()
        ),
        components=list(
            {(cr := comp.to_component_revision()).uuid: cr for comp in all_components}.values()
        ),
    )


@transformation_router.post(
    "/{id}/test",
    response_model=UnitTestResults,
    response_model_exclude_none=True,  # needed because:
    # frontend handles attributes with value null in a different way than missing attributes
    summary="Run unit tests for a transformation revision.",
    status_code=status.HTTP_200_OK,
    responses={
        status.HTTP_200_OK: {"description": "Successfully tested the transformation revision."},
        status.HTTP_422_UNPROCESSABLE_CONTENT: {"description": "Not a component."},
        status.HTTP_404_NOT_FOUND: {"description": "Could not find trafo rev in db."},
    },
    dependencies=[Depends(inject_runtime_http_client)],
)
async def test_transformation_revision(
    id: UUID,  # noqa: A002
) -> UnitTestResults:
    try:
        trafo = read_single_transformation_revision(id)
    except DBNotFoundError as e:
        msg = f"Could not find transformation revision with id {id} in db for unittesting."
        logger.error(msg)
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail=msg) from e
    except DBError as e:
        msg = f"Could not load transformation revision with id {id} from db for unittesting."
        logger.error(msg)
        raise HTTPException(status.HTTP_500_INTERNAL_SERVER_ERROR, detail=msg) from e

    if not trafo.type is Type.COMPONENT:
        msg = (
            f"Transformation revision {trafo.name} ({trafo.version_tag}) "
            f"with id {str(id)} is not a component"
        )
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, detail=msg)

    unit_test_payload = build_unittest_payload(trafo)

    if get_config().is_runtime_service:
        try:
            unittest_result = await unittest_service(unit_test_payload)
        except Exception as e:
            msg = f"Failure running unittest_service:\n{str(e)}"
            logger.error(msg)
            raise HTTPException(status.HTTP_500_INTERNAL_SERVER_ERROR, detail=msg) from e
    else:
        try:
            headers = await get_auth_headers(external=False)
        except ServiceAuthenticationError as e:
            msg = (
                "Failed to get auth headers for internal runtime execution request."
                f" Error was:\n{str(e)}"
            )
            logger.info(msg)
            raise TrafoExecutionRuntimeConnectionError(msg) from e

        async with httpx.AsyncClient(
            verify=get_config().hd_runtime_verify_certs,
            timeout=get_config().external_request_timeout,
        ) as client:
            url = posix_urljoin(get_runtime_engine_url(), "unittest")
            try:
                response = await client.post(
                    url,
                    headers=headers,
                    json=json.loads(
                        unit_test_payload.model_dump_json()
                    ),  # TODO: avoid double serialization.
                    # see https://github.com/samuelcolvin/pydantic/issues/1409 and
                    # https://github.com/samuelcolvin/pydantic/issues/1409#issuecomment-877175194
                    timeout=None,
                )
            except httpx.HTTPError as e:
                # handles both request errors (connection problems)
                # and 4xx and 5xx errors. See https://www.python-httpx.org/exceptions/
                msg = f"Failure connecting to hd runtime unittest endpoint ({url}):\n{str(e)}"
                logger.error(msg)
                raise HTTPException(status.HTTP_500_INTERNAL_SERVER_ERROR, detail=msg) from e
            try:
                json_obj = response.json()
                unittest_result = UnitTestResults(**json_obj)
            except ValidationError as e:
                msg = (
                    f"Could not validate hd runtime unitest result object. Exception:\n{str(e)}"
                    f"\nJson Object is:\n{str(json_obj)}"
                )
                logger.error(msg)
                raise HTTPException(status.HTTP_400_BAD_REQUEST, detail=msg) from e
    return unittest_result


callback_router = APIRouter()


@callback_router.post("{$callback_url}", response_model=ExecutionResponseFrontendDto)
def receive_execution_response(
    body: ExecutionResponseFrontendDto,  # noqa: ARG001
) -> None:
    pass


def callback_url_is_allowed(callback_url: str) -> bool:
    """Check a caller-supplied callback URL against the configured allowlist.

    Returns True only if callback patterns are configured (via
    HD_ALLOWED_CALLBACK_URL_PATTERNS) and the URL matches at least one of them.

    Only http/https URLs without embedded userinfo are ever accepted: rejecting
    userinfo ensures a glob pattern that pins scheme and host (e.g.
    "https://caller.example.com/cb*") cannot be bypassed via an authority such as
    "https://caller.example.com@evil.example.com/". Matching uses shell-style globbing
    against the (pydantic-normalized) URL string.
    """
    patterns = get_config().allowed_callback_url_patterns
    if not patterns:
        return False
    split = urlsplit(callback_url)
    if split.scheme not in ("http", "https"):
        return False
    if split.username is not None or split.password is not None:
        return False
    return any(fnmatch.fnmatchcase(callback_url, pattern) for pattern in patterns)


async def send_result_to_callback_url(
    callback_url: HttpUrl, result: ExecutionResponseFrontendDto
) -> None:

    with logfire.span("backend execution result serialization without fastapi"):
        dict_like_obj = handle_frontend_exec_response_dict_serialisation(result)

    try:
        headers = await get_auth_headers(external=True)
    except ServiceAuthenticationError as e:
        msg = (
            "Failed to get auth headers for sending result to callback url."
            f" Aborting callback. Error was:\n{str(e)}"
        )
        logger.error(msg)
        # Without auth headers the callback cannot be delivered authenticated;
        # abort instead of continuing with an undefined `headers` variable.
        return

    async with httpx.AsyncClient(
        verify=get_config().hd_backend_verify_certs,
        timeout=get_config().external_request_timeout,
    ) as client:
        try:
            await client.post(
                str(callback_url),
                headers={**headers, "Content-Type": "application/json"},
                # Encode with msgspec (not httpx's json=, i.e. stdlib json) so a spliced
                # msgspec.Raw output payload is emitted verbatim:
                content=msgspec.json.encode(dict_like_obj),
            )
        except httpx.HTTPError as http_err:
            # handles both request errors (connection problems)
            # and 4xx and 5xx errors. See https://www.python-httpx.org/exceptions/
            msg = f"Failure connecting to callback url ({callback_url}):\n{str(http_err)}"
            logger.error(msg)
            # no re-raise reasonable, see comment in execute_and_post function


async def execute_and_post(exec_by_id: ExecByIdInput, callback_url: HttpUrl) -> None:
    # necessary general try-except block due to issue of starlette exception handler
    # overwriting uncaught exceptions https://github.com/tiangolo/fastapi/issues/2505
    try:
        try:
            with logfire.span(
                "backend execution request handling without fastapi parsing",
                trafo_id=str(exec_by_id.id),
                job_id=str(exec_by_id.job_id),
                hierarchy_object=exec_by_id.runtime_execution_context.hierarchy_object,
            ) as backend_exec_span:
                result = await handle_trafo_revision_execution_request(exec_by_id)

                backend_exec_span.set_attribute("trafo_name", result.tr_name)
                backend_exec_span.set_attribute("trafo_tag", result.tr_tag)

                logger.info("Finished execution with job_id=%s", str(exec_by_id.job_id))
        except HTTPException as http_exc:
            logger.error(
                "Execution with job_id=%s as background task failed:\n%s",
                str(exec_by_id.job_id),
                str(http_exc.detail),
            )
            # no re-raise reasonable due to issue mentioned above
        else:
            with logfire.span("Send exec result to callback_url"):
                await send_result_to_callback_url(callback_url, result)
                logger.info("Sent result of execution with job_id=%s", str(exec_by_id.job_id))
    except Exception as e:
        logger.error(
            "An unexpected error occurred during execution with job_id=%s as background task:\n%s",
            str(exec_by_id.job_id),
            str(e),
        )
        raise e


@transformation_router.post(
    "/execute-async",
    callbacks=callback_router.routes,
    summary="Executes a transformation revision asynchronously",
    status_code=status.HTTP_202_ACCEPTED,
    responses={
        status.HTTP_202_ACCEPTED: {"description": "Accepted execution request"},
    },
    dependencies=[Depends(inject_runtime_http_client)],
)
async def execute_asynchronous_transformation_revision_endpoint(
    exec_by_id: ExecByIdInput,
    background_tasks: BackgroundTasks,
    callback_url: HttpUrl = Query(
        ...,
        description="If provided execute asynchronous and post response to callback_url",
    ),
) -> Any:
    """Execute a transformation revision of asynchronously.

    A valid input is accepted with a corresponding response and the execution then runs in the
    background. The result of the execution is sent to the specified callback_url.
    You should have implemented an appropriate endpoint before using this one.

    The transformation will be loaded from the DB and executed with the wiring sent in the request
    body.

    The test wiring will not be updated.
    """
    if not callback_url_is_allowed(str(callback_url)):
        raise HTTPException(
            status.HTTP_400_BAD_REQUEST,
            detail=(
                "The provided callback_url is not allowed. It must match one of the"
                " patterns configured via HD_ALLOWED_CALLBACK_URL_PATTERNS."
            ),
        )

    background_tasks.add_task(execute_and_post, exec_by_id, callback_url)

    return {"message": f"Execution request with job_id={exec_by_id.job_id} accepted"}


async def handle_revision_group_execution_request(
    exec_by_group_id_input: ExecByRevisionGroupIdInput,
    by: RevisionSelection,
    include_drafts: bool = False,
) -> ExecutionResponseFrontendDto:
    try:
        id_ = select_revision_id_of_group(
            exec_by_group_id_input.revision_group_id,
            by=by,
            include_deprecated=exec_by_group_id_input.include_deprecated,
            include_drafts=include_drafts,
        )
    except DBNotFoundError as err:
        msg = (
            "Could not find any transformation revision with "
            f"revision group id {exec_by_group_id_input.revision_group_id}:\n{str(err)}"
        )
        logger.error(msg)
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail=msg) from err

    exec_by_id_input = exec_by_group_id_input.to_exec_by_id(id_)

    return await handle_trafo_revision_execution_request(exec_by_id_input)


async def execute_revision_of_group(
    exec_by_group_id_input: ExecByRevisionGroupIdInput,
    by: RevisionSelection,
    include_drafts: bool = False,
) -> MsgSpecJSONResponse:
    with logfire.span(
        "backend execution request handling without fastapi parsing",
        revision_group_id=str(exec_by_group_id_input.revision_group_id),
        revision_selection=str(by),
        job_id=str(exec_by_group_id_input.job_id),
        hierarchy_object=exec_by_group_id_input.runtime_execution_context.hierarchy_object,
    ) as backend_exec_span:
        exec_result = await handle_revision_group_execution_request(
            exec_by_group_id_input, by, include_drafts
        )
        backend_exec_span.set_attribute("trafo_id", exec_result.tr_id)
        backend_exec_span.set_attribute("trafo_name", exec_result.tr_name)
        backend_exec_span.set_attribute("trafo_tag", exec_result.tr_tag)

        with logfire.span("backend execution result serialization without fastapi"):
            dict_like_obj = handle_frontend_exec_response_dict_serialisation(exec_result)
            msgspec_result = MsgSpecJSONResponse(content=dict_like_obj)

    return msgspec_result


async def execute_revision_of_group_and_post(
    exec_by_group_id_input: ExecByRevisionGroupIdInput,
    by: RevisionSelection,
    include_drafts: bool,
    callback_url: HttpUrl,
) -> None:
    # necessary general try-except block due to issue of starlette exception handler
    # overwriting uncaught exceptions https://github.com/tiangolo/fastapi/issues/2505
    try:
        try:
            with logfire.span(
                "backend execution request handling without fastapi parsing",
                revision_group_id=str(exec_by_group_id_input.revision_group_id),
                revision_selection=str(by),
                job_id=str(exec_by_group_id_input.job_id),
                hierarchy_object=exec_by_group_id_input.runtime_execution_context.hierarchy_object,
            ) as backend_exec_span:
                result = await handle_revision_group_execution_request(
                    exec_by_group_id_input, by, include_drafts
                )
                backend_exec_span.set_attribute("trafo_id", result.tr_id)
                backend_exec_span.set_attribute("trafo_name", result.tr_name)
                backend_exec_span.set_attribute("trafo_tag", result.tr_tag)

                logger.info(
                    "Finished execution with job_id=%s",
                    str(exec_by_group_id_input.job_id),
                )
        except HTTPException as http_exc:
            logger.error(
                "Execution with job_id=%s as background task failed:\n%s",
                str(exec_by_group_id_input.job_id),
                str(http_exc.detail),
            )
            # no re-raise reasonable due to issue mentioned above
        else:
            with logfire.span("Send exec result to callback_url"):
                await send_result_to_callback_url(callback_url, result)
                logger.info(
                    "Sent result of execution with job_id %s",
                    str(exec_by_group_id_input.job_id),
                )
    except Exception as e:
        logger.error(
            "An unexpected error occurred during execution with job_id=%s as background task:\n%s",
            str(exec_by_group_id_input.job_id),
            str(e),
        )
        raise e


def accept_asynchronous_revision_group_execution(
    exec_by_group_id_input: ExecByRevisionGroupIdInput,
    by: RevisionSelection,
    include_drafts: bool,
    background_tasks: BackgroundTasks,
    callback_url: HttpUrl,
) -> dict[str, str]:
    if not callback_url_is_allowed(str(callback_url)):
        raise HTTPException(
            status.HTTP_400_BAD_REQUEST,
            detail=(
                "The provided callback_url is not allowed. It must match one of the"
                " patterns configured via HD_ALLOWED_CALLBACK_URL_PATTERNS."
            ),
        )

    background_tasks.add_task(
        execute_revision_of_group_and_post,
        exec_by_group_id_input,
        by,
        include_drafts,
        callback_url,
    )

    return {
        "message": f"Execution request for {by} revision with "
        f"job_id={exec_by_group_id_input.job_id} accepted"
    }


@transformation_router.post(
    "/execute-latest",
    response_model=ExecutionResponseFrontendDto,
    summary="Executes the latest transformation revision of a revision group",
    status_code=status.HTTP_200_OK,
    responses={
        status.HTTP_200_OK: {
            "description": "Successfully executed the latest transformation revision"
        }
    },
    dependencies=[Depends(inject_runtime_http_client)],
)
async def execute_latest_transformation_revision_endpoint(
    exec_latest_by_group_id_input: ExecLatestByGroupIdInput,
) -> MsgSpecJSONResponse:
    """Execute the latest transformation revision of a revision group.

    WARNING: Even when the input is not changed, the execution response might change if a new latest
    transformation revision exists.

    WARNING: The inputs and outputs may be different for different revisions. In such a case,
    calling this endpoint with the same payload as before will not work, but will result in errors.

    The latest transformation will be determined by the released_timestamp of the released revisions
    of the revision group which are stored in the database. Deprecated revisions are only
    considered if include_deprecated is set to true. This is the revision obtained from the
    endpoint /transformations/revision_groups/{revision_group_id} with by=latest.

    This transformation will be loaded from the DB and executed with the wiring sent in the request
    body.

    The test wiring will not be updated.
    """
    return await execute_revision_of_group(exec_latest_by_group_id_input, RevisionSelection.LATEST)


@transformation_router.post(
    "/execute-latest-async",
    callbacks=callback_router.routes,
    summary="Executes the latest transformation revision of a revision group asynchronously",
    status_code=status.HTTP_202_ACCEPTED,
    responses={
        status.HTTP_202_ACCEPTED: {
            "description": "Accepted execution request for latest revision of revision group"
        },
    },
    dependencies=[Depends(inject_runtime_http_client)],
)
async def execute_asynchronous_latest_transformation_revision_endpoint(
    exec_latest_by_group_id_input: ExecLatestByGroupIdInput,
    background_tasks: BackgroundTasks,
    callback_url: HttpUrl = Query(
        ...,
        description="If provided execute asynchronous and post response to callback_url",
    ),
) -> Any:
    """Execute the latest transformation revision of a revision group asynchronously.

    WARNING: Even when the input is not changed, the execution response might change if a new latest
    transformation revision exists.

    WARNING: The inputs and outputs may be different for different revisions. In such a case,
    calling this endpoint with the same payload as before will not work, but will result in errors.

    A valid input is accepted with a corresponding response and the execution then runs in the
    background. The result of the execution is sent to the specified callback_url.
    You should have implemented an appropriate endpoint before using this one.

    The latest transformation will be determined by the released_timestamp of the released revisions
    of the revision group which are stored in the database. Deprecated revisions are only
    considered if include_deprecated is set to true. This is the revision obtained from the
    endpoint /transformations/revision_groups/{revision_group_id} with by=latest.

    This transformation will be loaded from the DB and executed with the wiring sent in the request
    body.

    The test wiring will not be updated.
    """
    return accept_asynchronous_revision_group_execution(
        exec_latest_by_group_id_input,
        RevisionSelection.LATEST,
        False,
        background_tasks,
        callback_url,
    )


@transformation_router.post(
    "/execute-highest",
    response_model=ExecutionResponseFrontendDto,
    summary="Executes the highest transformation revision of a revision group",
    status_code=status.HTTP_200_OK,
    responses={
        status.HTTP_200_OK: {
            "description": "Successfully executed the highest transformation revision"
        }
    },
    dependencies=[Depends(inject_runtime_http_client)],
)
async def execute_highest_transformation_revision_endpoint(
    exec_highest_by_group_id_input: ExecHighestByGroupIdInput,
) -> MsgSpecJSONResponse:
    """Execute the highest transformation revision of a revision group.

    WARNING: Even when the input is not changed, the execution response might change if a new
    highest transformation revision exists.

    WARNING: The inputs and outputs may be different for different revisions. In such a case,
    calling this endpoint with the same payload as before will not work, but will result in errors.

    The highest transformation will be determined by semantic versioning (see https://semver.org)
    of the version tags of the released revisions of the revision group which are stored in the
    database. Revisions whose version tag is not a semantic version are ignored. Deprecated
    revisions and drafts are only considered if include_deprecated respectively include_drafts
    is set to true. This is the revision obtained from the endpoint
    /transformations/revision_groups/{revision_group_id} with by=highest.

    This transformation will be loaded from the DB and executed with the wiring sent in the request
    body.

    The test wiring will not be updated.
    """
    return await execute_revision_of_group(
        exec_highest_by_group_id_input,
        RevisionSelection.HIGHEST,
        exec_highest_by_group_id_input.include_drafts,
    )


@transformation_router.post(
    "/execute-highest-async",
    callbacks=callback_router.routes,
    summary="Executes the highest transformation revision of a revision group asynchronously",
    status_code=status.HTTP_202_ACCEPTED,
    responses={
        status.HTTP_202_ACCEPTED: {
            "description": "Accepted execution request for highest revision of revision group"
        },
    },
    dependencies=[Depends(inject_runtime_http_client)],
)
async def execute_asynchronous_highest_transformation_revision_endpoint(
    exec_highest_by_group_id_input: ExecHighestByGroupIdInput,
    background_tasks: BackgroundTasks,
    callback_url: HttpUrl = Query(
        ...,
        description="If provided execute asynchronous and post response to callback_url",
    ),
) -> Any:
    """Execute the highest transformation revision of a revision group asynchronously.

    WARNING: Even when the input is not changed, the execution response might change if a new
    highest transformation revision exists.

    WARNING: The inputs and outputs may be different for different revisions. In such a case,
    calling this endpoint with the same payload as before will not work, but will result in errors.

    A valid input is accepted with a corresponding response and the execution then runs in the
    background. The result of the execution is sent to the specified callback_url.
    You should have implemented an appropriate endpoint before using this one.

    The highest transformation will be determined by semantic versioning (see https://semver.org)
    of the version tags of the released revisions of the revision group which are stored in the
    database. Revisions whose version tag is not a semantic version are ignored. Deprecated
    revisions and drafts are only considered if include_deprecated respectively include_drafts
    is set to true. This is the revision obtained from the endpoint
    /transformations/revision_groups/{revision_group_id} with by=highest.

    This transformation will be loaded from the DB and executed with the wiring sent in the request
    body.

    The test wiring will not be updated.
    """
    return accept_asynchronous_revision_group_execution(
        exec_highest_by_group_id_input,
        RevisionSelection.HIGHEST,
        exec_highest_by_group_id_input.include_drafts,
        background_tasks,
        callback_url,
    )


@transformation_router.put(
    "/{id}/dashboard/positioning",
    summary="Update dashboard positions for a trafo revision",
    status_code=status.HTTP_200_OK,
    response_class=HTMLResponse,
    responses={
        status.HTTP_200_OK: {"description": "Successfully generated dashboard"},
    },
)
async def update_transformation_dashboard_positioning(
    gridstack_item_positions: list[GridstackItemPositioning],
    id: UUID = Path(  # noqa: A002
        ...,
        examples=[UUID("123e4567-e89b-12d3-a456-426614174000")],
    ),
) -> None:
    logger.debug("put transformation revision %s positions", id)

    try:
        transformation_revision = read_single_transformation_revision(id)
        logger.info("found transformation revision with id %s", id)
    except DBNotFoundError as err:
        msg = f"Could not find transformation revision with {id}:\n{str(err)}"
        logger.error(msg)
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail=msg) from err

    transformation_revision.test_wiring.dashboard_positionings = gridstack_item_positions

    try:
        update_or_create_single_transformation_revision(
            transformation_revision,
            allow_overwrite_released=False,
            update_component_code=False,
            expand_component_code=False,
            strip_wiring=False,
        )
    except DBIntegrityError as err:
        msg = f"Integrity error in DB when trying to access entry for id {id}:\n{str(err)}"
        logger.error(msg)
        raise HTTPException(status.HTTP_500_INTERNAL_SERVER_ERROR, detail=msg) from err
    except DBNotFoundError as err:
        msg = f"Not found error in DB when trying to access entry for id {id}:\n{str(err)}"
        logger.error(msg)
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail=msg) from err
    except ModelConstraintViolation as err:
        msg = f"Update forbidden for transformation with id {id}:\n{str(err)}"
        logger.error(msg)
        raise HTTPException(status.HTTP_409_CONFLICT, detail=msg) from err

    logger.debug(transformation_revision.model_dump_json())


@dashboard_router.get(
    "/{id}/dashboard",
    summary="A dashboard generated from the transformation and its test wiring.",
    status_code=status.HTTP_200_OK,
    response_class=HTMLResponse,
    responses={
        status.HTTP_200_OK: {"description": "Successfully generated dashboard"},
    },
    dependencies=[Depends(inject_runtime_http_client)],
)
async def transformation_dashboard(
    request: Request,
    authenticated: Annotated[bool, Depends(is_authenticated_check_no_abort)],
    id: UUID = Path(  # noqa: A002
        ...,
        examples=[UUID("123e4567-e89b-12d3-a456-426614174000")],
    ),
    fromTimestamp: str | None = Query(
        None,
        description=(
            "Override from timestamp. Expected to be dtexp expression or absolute UTC timestamp"
        ),
    ),
    toTimestamp: str | None = Query(
        None,
        description=(
            "Override to timestamp. Expected to be dtexp expression or absolute UTC timestamp"
        ),
    ),
    relNow: str | None = Query(
        None,
        description=(
            'Override timerange relative to "now". '
            'E.g. "5min" describes the timerange [now - 5 minutes, now].'
        ),
    ),
    autoreload: int | None = Query(None, description=("Autoreload interval in seconds")),
    exposed_inputs: str = Query(
        "",
        description=(
            "Comma-separated list of trafo inputs,"
            " that should be exposed to be entered/changed manually in the dashboard UI"
        ),
    ),
    use_release_wiring: bool = Query(
        False,
        description=(
            "Whether release_wiring should be used as basis instead of the current test_wiring."
            " Using a released trafo and its fixed release wiring guarantees reproducibility of"
            " the dashboard view."
        ),
    ),
    locked: bool = Query(
        False, description="Whether dashboard elements should be draggable and resizable"
    ),
) -> str:
    """Dashboard fed by transformation revision plot outputs

    WARNING: This is an experimental feature / prototype. It may not work as
    expected.

    Generates a html page containing the result plots in movable and resizable
    rectangles, i.e. an elementary dashboard.

    The dashboard uses this same endpoint to update itself when configuration is
    changed or autoreload is active.

    Notes:
    * The dashboard uses the stored test wiring of the transformation revision. In
      particular after changing a trafo it must be executed at least once in order to
      have a working test wiring as basis for the dashboard. Otherwise dashboarding will
      fail to generate a working dashboard.
    * Timeranges of the wiring can be overriden from the dashboard UI. For every other
      aspect of the test wiring, the test wiring itself needs to be adapted by other means
      (usually by executing the trafo from inside the designer UI)
    * Positioning / Layout of the dashboard is automatically stored (autosave) as part of
      the test wiring
    * Timerange overrides / selections can be stored by copying the resulting URL.
    """

    if not authenticated:
        logger.debug("Not authenticated. Providing Login page instead.")
        return generate_login_dashboard_stub()

    # Validate query params

    num_explicit_timestamps_set = int(fromTimestamp is not None and len(fromTimestamp) > 0) + int(
        toTimestamp is not None and len(toTimestamp) > 0
    )

    if num_explicit_timestamps_set == 1:
        msg = "Either none or both of fromTimestamp and toTimestamp must be set."
        logger.error(msg)
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, detail=msg)

    start: datetime.datetime | None = None
    end: datetime.datetime | None = None

    if num_explicit_timestamps_set == 2:
        try:
            start, end = resolve_interval(fromTimestamp, toTimestamp)
        except (DtexpParsingError, ValueError) as e:
            msg = (
                f"Could not resolve fromTimestamp {fromTimestamp} and toTimestamp {toTimestamp}"
                " into valid interval datetimes."
            )
            logger.error(msg)
            raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, detail=msg) from e

    if relNow is not None and num_explicit_timestamps_set > 0:
        msg = "Cannot both specify timerange and relative to now timerange overrides!"
        logger.error(msg)
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, detail=msg)

    inputs_to_expose = {inp_name for inp_name in exposed_inputs.split(",") if inp_name != ""}

    # Calculate override mode
    override_mode: OverrideMode = (
        OverrideMode.Absolute
        if (num_explicit_timestamps_set == 2)
        else (OverrideMode.RelativeNow if relNow is not None else OverrideMode.NoOverride)
    )

    # obtain transformation revisions (including wiring)
    logger.info("Get transformation revision %s", id)

    try:
        transformation_revision = read_single_transformation_revision(id)
        logger.info("Found transformation revision with id %s", id)
    except DBNotFoundError as err:
        msg = f"Could not find transformation revision {id}:\n{str(err)}"
        logger.error(msg)
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail=msg) from err
    logger.debug(transformation_revision.model_dump_json())

    # obtain test wiring
    wiring = (
        deepcopy(transformation_revision.release_wiring)
        if use_release_wiring
        else deepcopy(transformation_revision.test_wiring)
    )

    if wiring is None:
        wiring = WorkflowWiring()

    try:
        wiring = update_wiring_from_query_parameters(wiring, request.query_params.items())
    except DashboardQueryParamValidationError as e:
        msg = str(e)
        logger.error(msg)
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, detail=msg) from e

    # compute possible override time range setting
    calculated_from_timestamp, calculated_to_timestamp = calculate_timerange_timestamps(
        start, end, relNow
    )

    # override timerange if requested:
    if calculated_from_timestamp is not None and calculated_to_timestamp is not None:
        override_timestamps_in_wiring(wiring, calculated_from_timestamp, calculated_to_timestamp)

    # construct execution payload
    exec_by_id: ExecByIdInput = ExecByIdInput(
        id=id,
        wiring=wiring,  # possibly edited wiring
        run_pure_plot_operators=True,
    )

    # execute
    exec_resp: ExecutionResponseFrontendDto = await handle_trafo_revision_execution_request(
        exec_by_id
    )

    # construct dashboard html response
    return generate_dashboard_html(
        transformation_revision=transformation_revision,
        actually_used_wiring=wiring,
        exec_resp=exec_resp,
        autoreload=autoreload,
        override_mode=override_mode,
        calculated_from_timestamp=calculated_from_timestamp,
        calculated_to_timestamp=calculated_to_timestamp,
        relNow=relNow,
        inputs_to_expose=inputs_to_expose,
        use_release_wiring=use_release_wiring,
        locked=locked,
    )
