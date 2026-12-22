import datetime
import logging
from enum import StrEnum
from typing import Annotated, Self, cast
from uuid import UUID, uuid4

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    PlainSerializer,
    StrictInt,
    StrictStr,
    ValidationError,
    ValidationInfo,
    field_validator,
    model_validator,
)

from hetdesrun.models.code import (
    CodeModule,
    NonEmptyValidStr,
    ShortNonEmptyValidStr,
    ValidStr,
)
from hetdesrun.models.component import ComponentNode, ComponentRevision
from hetdesrun.models.tags import Tag, normalized_tag_list
from hetdesrun.models.util import check_enum_values_fit_data_type
from hetdesrun.models.wiring import WorkflowWiring
from hetdesrun.models.workflow import WorkflowNode
from hetdesrun.persistence.dbmodels import TransformationRevisionDBModel
from hetdesrun.persistence.dbservice.exceptions import DBIntegrityError
from hetdesrun.persistence.models.io import (
    IOInterface,
    OperatorInput,
    OperatorOutput,
    Position,
    TransformationInput,
    TransformationOutput,
    WorkflowContentDynamicInput,
    WorkflowContentOutput,
)
from hetdesrun.persistence.models.link import Link, Vertex
from hetdesrun.persistence.models.operator import Operator
from hetdesrun.persistence.models.workflow import WorkflowContent
from hetdesrun.utils import State, Type

IsoformatDatetime = Annotated[datetime.datetime, PlainSerializer(lambda dt: dt.isoformat())]


class TrafoUpdateState(StrEnum):
    SUCCESS = "SUCCESS"
    RESETTED_FROM_DB_BECAUSE_CHANGES_INTRODUCING_CYCLES_NOT_ALLOWED = (
        "RESETTED_FROM_DB_BECAUSE_CHANGES_INTRODUCING_CYCLES_NOT_ALLOWED"
    )
    UNALLOWED_COMPONENT_IMPORTS = "UNALLOWED_COMPONENT_IMPORTS"


logger = logging.getLogger(__name__)


def transform_to_utc_datetime(dt: datetime.datetime) -> datetime.datetime:
    return dt.astimezone(tz=datetime.timezone.utc)


def adjust_tr_inputs_to_not_matching_wf_inputs_and_remove_surplus_tr_inputs(
    tr_inputs: list[TransformationInput],
    wf_inputs_by_id: dict[UUID, WorkflowContentDynamicInput],
) -> None:
    remove_tr_inputs = []
    for tr_input in tr_inputs:
        try:
            wf_input = wf_inputs_by_id[tr_input.id]
        except KeyError:
            logger.warning(
                "For the io interface input '%s' %s "
                "there is no workflow content input with the same id. "
                "Thus, it will be removed from the io interface.",
                str(tr_input.id),
                str(tr_input.name),
            )
            remove_tr_inputs.append(tr_input)
            continue
        if not wf_input.matches_trafo_input(tr_input):
            logger.warning(
                "For the io interface input '%s' %s "
                "the workflow content input with the same id does not match! "
                "Thus, it will be adjusted in the io interface.",
                str(tr_input.id),
                str(tr_input.name),
            )
            tr_inputs[tr_inputs.index(tr_input)] = wf_input.to_transformation_input()
        del wf_inputs_by_id[tr_input.id]

    for tr_input in remove_tr_inputs:
        tr_inputs.remove(tr_input)


def add_tr_inputs_for_surplus_wf_inputs(
    tr_inputs: list[TransformationInput],
    wf_inputs_by_id: dict[UUID, WorkflowContentDynamicInput],
) -> None:
    for wf_input in wf_inputs_by_id.values():
        logger.warning(
            "Input '%s' is in the worklow content but not in the io interface. "
            "It will be added to the io interface.",
            str(wf_input.id),
        )
        tr_inputs.append(wf_input.to_transformation_input())


def adjust_tr_outputs_to_not_matching_wf_outputs_and_remove_surplus_tr_outputs(
    tr_outputs: list[TransformationOutput],
    wf_outputs_by_id: dict[UUID, WorkflowContentOutput],
) -> None:
    remove_tr_outputs = []
    for tr_output in tr_outputs:
        try:
            wf_output = wf_outputs_by_id[tr_output.id]
        except KeyError:
            logger.warning(
                "For the io interface output '%s' %s "
                "there is no workflow content output with the same id. "
                "Thus, it will be removed from the io interface.",
                str(tr_output.id),
                str(tr_output.name),
            )
            remove_tr_outputs.append(tr_output)
            continue
        if not wf_output.matches_trafo_output(tr_output):
            logger.warning(
                "For the io interface output '%s' %s "
                "the workflow content output with the same id does not match! "
                "Thus, it will be adjusted in the io interface.",
                str(tr_output.id),
                str(tr_output.name),
            )
            # TODO: Delete instead of adjust once the frontend has been updated
            tr_outputs[tr_outputs.index(tr_output)] = wf_output.to_transformation_output()
        del wf_outputs_by_id[tr_output.id]

    for tr_output in remove_tr_outputs:
        tr_outputs.remove(tr_output)


def add_trafo_outputs_for_surplus_wf_outputs(
    io_interface_outputs: list[TransformationOutput],
    wf_outputs_by_id: dict[UUID, WorkflowContentOutput],
) -> None:
    for wf_output in wf_outputs_by_id.values():
        logger.warning(
            "Output '%s' is in the worklow content but not in the io interface. "
            "It will be added to the io interface.",
            str(wf_output.id),
        )
        io_interface_outputs.append(wf_output.to_transformation_output())


class TransformationRevisionStub(BaseModel):
    """Stub of TransformationRevision

    Not containing actual content (WorkflowContent, component code),
    test wiring / release wiring and documentation.

    But everything that defines the trafo's interface.
    """

    id: UUID  # noqa: A003
    revision_group_id: UUID
    name: NonEmptyValidStr
    description: ValidStr = ValidStr("")
    category: NonEmptyValidStr = Field(
        "Other",  # type: ignore[assignment]
        description=(
            'Category in which this is classified, i.e. the "drawer" in the User Interface.'
        ),
    )
    version_tag: ShortNonEmptyValidStr
    tags: list[Tag] = Field(
        [],
        description=(
            "Tags for filtering transformation revisions, e.g. in the user interface or in 3rd"
            " party applications. Upper and lower case are distinguished. The tag base is"
            " reserved for the base components and workflows of hetida designer. When updating"
            " a transformation revision, leaving out this attribute keeps the stored tags."
        ),
        examples=[["report", "wastewater"]],
    )
    disabled_timestamp: IsoformatDatetime | None = Field(
        None,
        description=(
            "If the revision is DISABLED then this should be disable/deprecation timestamp."
        ),
        examples=["2025-09-05T13:06:59.760469Z"],
    )
    released_timestamp: IsoformatDatetime | None = Field(
        None,
        description="If the revision is RELEASED then this should be release timestamp.",
        examples=["2025-09-05T13:06:59.760469Z"],
        validate_default=True,
    )
    state: State = Field(
        ...,
        description="one of " + ", ".join(['"' + str(x) + '"' for x in list(State)]),
    )
    type: Type = Field(  # noqa: A003
        ...,
        description="one of " + ", ".join(['"' + str(x) + '"' for x in list(Type)]),
    )
    io_interface: IOInterface = Field(
        ...,
        description=(
            "In case of type WORKFLOW determined from content. "
            "To change from state DRAFT to state RELEASED all inputs and outputs must have names."
        ),
    )

    @field_validator("version_tag")
    @classmethod
    def version_tag_not_latest(cls, v: str) -> str:
        if v.lower() == "latest":
            raise ValueError('version_tag is not allowed to be "latest"')
        return v

    @field_validator("tags")
    @classmethod
    def tags_normalized(cls, v: list[str]) -> list[str]:
        return normalized_tag_list(v)

    @field_validator("disabled_timestamp")
    @classmethod
    def disabled_timestamp_to_utc(cls, v: datetime.datetime) -> datetime.datetime:
        """Transform disabled timestamp to UTC timestamp"""
        if v is None:
            return v
        return transform_to_utc_datetime(v)

    @field_validator("released_timestamp")
    @classmethod
    def released_timestamp_to_utc(cls, v: datetime.datetime) -> datetime.datetime:
        """Transform released timestamp to UTC timestamp"""
        if v is None:
            return v
        return transform_to_utc_datetime(v)

    @field_validator("released_timestamp")
    @classmethod
    def disabled_timestamp_requires_released_timestamp(
        cls, v: datetime.datetime, info: ValidationInfo
    ) -> datetime.datetime:
        """Generate released timestamp to disabled timestamp if unset"""
        if (
            "disabled_timestamp" in info.data
            and info.data["disabled_timestamp"] is not None
            and v is None
        ):
            logger.warning(
                "Set released_timestamp to disabled_timestamp for "
                "disabled transformation without released_timestamp."
            )
            return info.data["disabled_timestamp"]
        return v

    @field_validator("state")
    @classmethod
    def timestamps_set_corresponding_to_state(cls, v: State, info: ValidationInfo) -> State:
        if v is State.DRAFT and (
            "released_timestamp" in info.data and info.data["released_timestamp"] is not None
        ):
            raise ValueError("released_timestamp must not be set if state is DRAFT")
        if v is State.RELEASED and (
            "released_timestamp" not in info.data or info.data["released_timestamp"] is None
        ):
            raise ValueError("released_timestamp must be set if state is RELEASED")
        if v is State.RELEASED and (
            "disabled_timestamp" in info.data and info.data["disabled_timestamp"] is not None
        ):
            raise ValueError("disabled_timestamp must not be set if state is RELEASED")
        if v is State.DISABLED and (
            "disabled_timestamp" not in info.data or info.data["disabled_timestamp"] is None
        ):
            raise ValueError("disabled_timestamp must be set if state is DISABLED")
        return v

    @field_validator("io_interface")
    @classmethod
    def io_interface_no_names_empty(
        cls, io_interface: IOInterface, info: ValidationInfo
    ) -> IOInterface:
        try:
            state = info.data["state"]
        except KeyError as error:
            raise ValueError(
                "Cannot validate that no names in io_interface are empty "
                "if attribute 'state' is missing!"
            ) from error

        if state is State.DRAFT:
            return io_interface

        for io in io_interface.inputs + io_interface.outputs:
            if io.name is None or io.name == "":
                raise ValueError(
                    "Released transformation revisions may not have empty input or output names!"
                )

        return io_interface

    @classmethod
    def from_orm_model(cls, orm_model: TransformationRevisionDBModel) -> TransformationRevisionStub:
        try:
            return TransformationRevisionStub(
                id=orm_model.id,
                revision_group_id=orm_model.revision_group_id,
                name=orm_model.name,
                description=orm_model.description,
                category=orm_model.category,
                version_tag=orm_model.version_tag,
                tags=orm_model.tags,
                state=orm_model.state,
                type=orm_model.type,
                io_interface=orm_model.io_interface,
                released_timestamp=orm_model.released_timestamp.replace(
                    tzinfo=datetime.timezone.utc
                )
                if orm_model.released_timestamp is not None
                else None,
                disabled_timestamp=orm_model.disabled_timestamp.replace(
                    tzinfo=datetime.timezone.utc
                )
                if orm_model.disabled_timestamp is not None
                else None,
            )
        except ValidationError as error:
            msg = (
                f"Could not validate db entry for trafo stub for id {orm_model.id}. "
                f"Validation error was:\n{str(error)}"
            )
            raise DBIntegrityError(msg) from error

    model_config = ConfigDict(validate_assignment=True)


class ContainingWorkflow(BaseModel):
    """Workflow revision containing a transformation revision directly and/or nested

    Directly means as operator of the workflow, nested means as operator of a workflow
    which itself is contained in the workflow, at arbitrary nesting depth.
    """

    id: UUID  # noqa: A003
    name: str
    version_tag: str
    state: State
    direct_operator_ids: list[UUID] = Field(
        ...,
        description=(
            "Ids of the operators of this workflow which are instances of the"
            " transformation revision. Empty if it is only contained nested."
        ),
    )
    via_workflow_ids: list[UUID] = Field(
        ...,
        description=(
            "Ids of the workflow revisions which are instantiated as operators of this"
            " workflow and contain the transformation revision. Empty if it is only"
            " contained directly."
        ),
    )


class TransformationRevision(TransformationRevisionStub):
    """Either a component revision or a workflow revision

    Both can be instantiated as an operator in a workflow revision
    (yes, workflow in workflow in workflow... is possible) and are therefore
    able to transform input data to output result data.

    Note that there is no actual component or workflow entity, only revisions. Revisions are tied
    together via the group id, and otherwise do not need to have anything in common, i.e. their
    name and their interface etc. can differ completely.

    During the development of a transformation revision it has the state DRAFT and may go through
    stages where it does not meet all requirements e.g. for execution. Therefore, some properties
    are not validated for revisions in DRAFT state and in particular the test_wiring is not
    validated for entities of this class, but instead in the context of execution.

    Revisions with the state RELEASED are what makes the execution reproducible - they cannot be
    edited anymore except for the two attributes test_wiring and documentation, and only they can
    be instantiated as operators.

    Additionally RELEASED revisions cannot be deleted, but their state can be changed to
    DISABLED. DISABLED revisions cannot be instantiated as new operators anymore but existing
    operators from them still work (for reproducibility). Note that in the Frontend the DISABLED
    state is called "DEPRECATED". The frontend then allows to replace deprecated operators by other
    (possibly newer) released revisions from the the same revision group (i.e. same group id).
    """

    documentation: str = Field(
        (
            "# New Component/Workflow\n"
            "## Description\n"
            "## Inputs\n"
            "## Outputs\n"
            "## Details\n"
            "## Examples\n"
        ),
        description="Documentation in markdown format.",
    )

    content: str | WorkflowContent = Field(
        ...,
        description=(
            "Code as string in case of type COMPONENT, WorkflowContent in case of type WORKFLOW."
        ),
    )

    test_wiring: WorkflowWiring = Field(
        ...,
        description=(
            "To enable execution the input and output wirings must match "
            "the inputs and outputs of the io_interface, which is validated "
            "in the scope of the execution."
        ),
    )

    release_wiring: WorkflowWiring | None = Field(
        None,
        description=(
            "Wiring that is stored during release. This allows to reset to a fixed wiring."
            " And to use a fixed wiring for dashboarding."
        ),
    )

    @field_validator("content")
    @classmethod
    def content_type_correct(
        cls, v: str | WorkflowContent, info: ValidationInfo
    ) -> str | WorkflowContent:
        try:
            type_ = info.data["type"]
        except KeyError as error:
            raise ValueError(
                "Cannot check if the content type is correct if the attribute 'type' is missing!"
            ) from error

        if type_ is Type.WORKFLOW and not isinstance(v, WorkflowContent):
            raise ValueError(
                "Content must be of type WorkflowContent for transformation revision"
                " with type WORKFLOW"
            )
        if type_ is Type.COMPONENT and not isinstance(v, str):
            raise ValueError(
                "Content must be of type str (representing code) for transformation revision"
                " with type COMPONENT"
            )
        return v

    @field_validator("content")
    @classmethod
    def content_operators_only_drafts_allowed_in_draft_workflows(
        cls, v: str | WorkflowContent, info: ValidationInfo
    ) -> str | WorkflowContent:
        try:
            type_ = info.data["type"]
        except KeyError as error:
            raise ValueError(
                "Cannot check if the content type is correct if the attribute 'type' is missing!"
            ) from error
        try:
            state = info.data["state"]
        except KeyError as error:
            raise ValueError(
                "Cannot check if the workflow state allows for draft operators if"
                " the attribute 'state' is missing!"
            ) from error

        if type_ is Type.WORKFLOW:
            assert isinstance(v, WorkflowContent)  # for mypy # noqa: S101

            for operator in v.operators:
                if operator.state is State.DRAFT and state is not State.DRAFT:
                    raise ValueError(
                        "Only a DRAFT Workflow can contain operators instantiating a DRAFT "
                        f"transformation. Operator {operator.id} with name {operator.name}"
                        " violates this."
                    )
        return v

    @field_validator("content")
    @classmethod
    def filter_unnamed_operator_inputs_and_outputs(
        cls, v: str | WorkflowContent, info: ValidationInfo
    ) -> str | WorkflowContent:
        """Actively filters unnamed operator inputs and unnamed operator outputs

        Unnamed operator inputs/outputs can happen for Operators from DRAFT Workflows
        where the inserted DRAFT workflow has not yet configured io for a input or
        output.
        """
        try:
            type_ = info.data["type"]
        except KeyError as error:
            raise ValueError(
                "Cannot check if the content type is correct if the attribute 'type' is missing!"
            ) from error

        if type_ is Type.WORKFLOW:
            assert isinstance(v, WorkflowContent)  # for mypy # noqa: S101

            for operator in v.operators:
                operator.inputs = [
                    op_inp
                    for op_inp in operator.inputs
                    if op_inp.name is not None and op_inp.name != ""
                ]
                operator.outputs = [
                    op_outp
                    for op_outp in operator.outputs
                    if op_outp.name is not None and op_outp.name != ""
                ]

        return v

    # as validates io_interface from the parent class and needs a field
    # (content) from the subclass, this validator cannot be implemented as a
    # field validator, because content would not be available in the info
    # object!
    @model_validator(mode="after")
    def io_interface_fits_to_content(  # noqa: PLR0912
        self,
    ) -> Self:
        io_interface = self.io_interface
        type_ = self.type
        workflow_content = self.content

        if type_ is not Type.WORKFLOW:
            return self

        assert isinstance(  # noqa: S101
            workflow_content, WorkflowContent
        )  # hint for mypy

        wf_inputs_by_id: dict[UUID, WorkflowContentDynamicInput] = {
            wf_input.id: wf_input for wf_input in workflow_content.inputs
        }
        # TODO: Delete instead of adjust once frontend has been updated
        adjust_tr_inputs_to_not_matching_wf_inputs_and_remove_surplus_tr_inputs(
            io_interface.inputs, wf_inputs_by_id
        )
        add_tr_inputs_for_surplus_wf_inputs(io_interface.inputs, wf_inputs_by_id)

        wf_outputs_by_id: dict[UUID, WorkflowContentOutput] = {
            wf_output.id: wf_output for wf_output in workflow_content.outputs
        }
        # TODO: Delete instead of adjust once frontend has been updated
        adjust_tr_outputs_to_not_matching_wf_outputs_and_remove_surplus_tr_outputs(
            io_interface.outputs,
            wf_outputs_by_id,
        )
        add_trafo_outputs_for_surplus_wf_outputs(
            io_interface.outputs,
            wf_outputs_by_id,
        )
        return self

    # must be defined after io_interface_fits_to_content, which may adjust the io_interface
    @model_validator(mode="after")
    def enum_inputs_have_allowed_values(self) -> Self:
        for inp in self.io_interface.inputs:
            try:
                check_enum_values_fit_data_type(inp.data_type, inp.enum_values)
            except ValueError as error:
                raise ValueError(f"Input {inp.name!r}: {str(error)}") from error
        return self

    def release(self) -> None:
        """Release a transformation revision

        Updates the respective attributes of the instance. Validates the result
        which may raise Pydantic validation error.
        """
        self.released_timestamp = datetime.datetime.now(datetime.timezone.utc)
        self.release_wiring = self.test_wiring
        self.state = State.RELEASED

        # may raise validation error:
        TransformationRevision.model_validate(self.model_dump())

    def deprecate(self) -> None:
        self.disabled_timestamp = datetime.datetime.now(datetime.timezone.utc)
        self.state = State.DISABLED

        # may raise validation error:
        TransformationRevision.model_validate(self.model_dump())

    def strip_wirings(
        self,
        strip_wiring: bool = False,
        strip_release_wiring: bool = False,
        strip_wirings_with_adapter_ids: set[StrictInt | StrictStr] | None = None,
        keep_only_wirings_with_adapter_ids: set[StrictInt | StrictStr] | None = None,
        strip_release_wirings_with_adapter_ids: set[StrictInt | StrictStr] | None = None,
        keep_only_release_wirings_with_adapter_ids: set[StrictInt | StrictStr] | None = None,
    ) -> None:
        """Strip wirings as parametrized"""
        if strip_wirings_with_adapter_ids is None:
            strip_wirings_with_adapter_ids = set()

        if keep_only_wirings_with_adapter_ids is None:
            keep_only_wirings_with_adapter_ids = set()

        if strip_release_wirings_with_adapter_ids is None:
            strip_release_wirings_with_adapter_ids = set()

        if keep_only_release_wirings_with_adapter_ids is None:
            keep_only_release_wirings_with_adapter_ids = set()

        if strip_wiring:
            self.test_wiring = WorkflowWiring()

        if strip_release_wiring:
            self.release_wiring = None

        if len(strip_wirings_with_adapter_ids) != 0:
            self.test_wiring.input_wirings = [
                inp_wiring
                for inp_wiring in self.test_wiring.input_wirings
                if inp_wiring.adapter_id not in strip_wirings_with_adapter_ids
            ]
            self.test_wiring.output_wirings = [
                outp_wiring
                for outp_wiring in self.test_wiring.output_wirings
                if outp_wiring.adapter_id not in strip_wirings_with_adapter_ids
            ]
        if len(keep_only_wirings_with_adapter_ids) != 0:
            self.test_wiring.input_wirings = [
                inp_wiring
                for inp_wiring in self.test_wiring.input_wirings
                if inp_wiring.adapter_id in keep_only_wirings_with_adapter_ids
            ]
            self.test_wiring.output_wirings = [
                outp_wiring
                for outp_wiring in self.test_wiring.output_wirings
                if outp_wiring.adapter_id in keep_only_wirings_with_adapter_ids
            ]

        if len(strip_release_wirings_with_adapter_ids) != 0 and self.release_wiring is not None:
            self.release_wiring.input_wirings = [
                inp_wiring
                for inp_wiring in self.release_wiring.input_wirings
                if inp_wiring.adapter_id not in strip_release_wirings_with_adapter_ids
            ]
            self.release_wiring.output_wirings = [
                outp_wiring
                for outp_wiring in self.release_wiring.output_wirings
                if outp_wiring.adapter_id not in strip_release_wirings_with_adapter_ids
            ]
        if len(keep_only_release_wirings_with_adapter_ids) != 0 and self.release_wiring is not None:
            self.release_wiring.input_wirings = [
                inp_wiring
                for inp_wiring in self.release_wiring.input_wirings
                if inp_wiring.adapter_id in keep_only_release_wirings_with_adapter_ids
            ]
            self.release_wiring.output_wirings = [
                outp_wiring
                for outp_wiring in self.release_wiring.output_wirings
                if outp_wiring.adapter_id in keep_only_release_wirings_with_adapter_ids
            ]

    def to_component_revision(self) -> ComponentRevision:
        if self.type != Type.COMPONENT:
            raise ValueError(
                f"will not convert transformation revision {self.id}"
                f"into a component revision since its type is not COMPONENT"
            )
        return ComponentRevision(
            uuid=self.id,
            name=self.name,
            tag=self.version_tag,
            code_module_uuid=self.id,
            function_name="main",
            inputs=[inp.to_component_input() for inp in self.io_interface.inputs],
            outputs=[output.to_component_output() for output in self.io_interface.outputs],
        )

    def to_component_node(self, operator_id: UUID, operator_name: str) -> ComponentNode:
        if self.type != Type.COMPONENT:
            raise ValueError(
                f"will not convert transformation revision {self.id}"
                f"into a component node since its type is not COMPONENT"
            )
        return ComponentNode(
            id=str(operator_id),
            component_uuid=str(self.id),
            name=operator_name,
        )

    def to_workflow_node(
        self,
        operator_id: UUID,
        sub_nodes: list[ComponentNode | WorkflowNode],
    ) -> WorkflowNode:
        if self.type != Type.WORKFLOW:
            raise ValueError(
                f"will not convert transformation revision {self.id}"
                f"into a workflow node since its type is not WORKFLOW"
            )
        assert isinstance(self.content, WorkflowContent)  # hint for mypy # noqa: S101
        return self.content.to_workflow_node(
            transformation_id=self.id,
            transformation_name=self.name,
            transformation_tag=self.version_tag,
            operator_id=operator_id,
            operator_name=self.name,
            sub_nodes=sub_nodes,
        )

    def to_code_module(self) -> CodeModule:
        if self.type != Type.COMPONENT:
            raise ValueError(
                f"will not convert transformation revision {self.id}"
                f"into a component revision since its type is not COMPONENT"
            )
        return CodeModule(code=self.content, uuid=self.id)

    def to_operator(self, name: str | None = None) -> Operator:
        return Operator(
            revision_group_id=self.revision_group_id,
            name=self.name if name is None else name,
            description=self.description,
            type=self.type,
            state=self.state,
            version_tag=self.version_tag,
            transformation_id=self.id,
            inputs=[
                OperatorInput.from_transformation_input(inp) for inp in self.io_interface.inputs
            ],
            outputs=[
                OperatorOutput.from_transformation_output(output)
                for output in self.io_interface.outputs
            ],
            position=Position(x=0, y=0),
        )

    def to_orm_model(self) -> TransformationRevisionDBModel:
        return TransformationRevisionDBModel(
            id=self.id,
            revision_group_id=self.revision_group_id,
            name=self.name,
            description=self.description,
            category=self.category,
            version_tag=self.version_tag,
            tags=self.tags,
            state=self.state,
            type=self.type,
            documentation=self.documentation,
            workflow_content=cast(WorkflowContent, self.content).model_dump()
            if self.type is Type.WORKFLOW
            else None,
            component_code=cast(str, self.content) if self.type is Type.COMPONENT else None,
            io_interface=self.io_interface.model_dump(),
            test_wiring=self.test_wiring.model_dump(),
            release_wiring=self.release_wiring.model_dump()
            if self.release_wiring is not None
            else None,
            released_timestamp=self.released_timestamp,
            disabled_timestamp=self.disabled_timestamp,
        )

    def wrap_component_in_tr_workflow(self) -> TransformationRevision:
        operator = self.to_operator()

        wf_inputs: list[WorkflowContentDynamicInput] = []
        wf_outputs: list[WorkflowContentOutput] = []
        links = []
        for input_connector in operator.inputs:
            wf_input = WorkflowContentDynamicInput.from_operator_input(
                input_connector, operator.id, operator.name
            )
            wf_inputs.append(wf_input)
            link = Link(
                start=Vertex(operator=None, connector=wf_input),
                end=Vertex(operator=operator.id, connector=input_connector),
            )
            links.append(link)
        for output_connector in operator.outputs:
            wf_output = WorkflowContentOutput.from_operator_output(
                output_connector, operator.id, operator.name
            )
            wf_outputs.append(wf_output)
            link = Link(
                start=Vertex(operator=operator.id, connector=output_connector),
                end=Vertex(operator=None, connector=wf_output),
            )
            links.append(link)

        return TransformationRevision(
            id=uuid4(),
            revision_group_id=uuid4(),
            name=(f"WF-WRAPPED (id={self.id}) {self.name}"),
            category=self.category,
            version_tag=self.version_tag,
            released_timestamp=self.released_timestamp,
            disabled_timestamp=self.disabled_timestamp,
            state=self.state,
            type=Type.WORKFLOW,
            content=WorkflowContent.model_validate(
                {
                    "inputs": wf_inputs,
                    "outputs": wf_outputs,
                    "operators": [operator],
                    "links": links,
                }
            ),
            io_interface=IOInterface(
                inputs=[input_connector.to_transformation_input() for input_connector in wf_inputs],
                outputs=[
                    output_connector.to_transformation_output() for output_connector in wf_outputs
                ],
            ),
            test_wiring=self.test_wiring,
            release_wiring=self.release_wiring,
        )

    @classmethod
    def from_orm_model(cls, orm_model: TransformationRevisionDBModel) -> TransformationRevision:
        try:
            return TransformationRevision(
                id=orm_model.id,
                revision_group_id=orm_model.revision_group_id,
                name=orm_model.name,
                description=orm_model.description,
                category=orm_model.category,
                version_tag=orm_model.version_tag,
                tags=orm_model.tags,
                state=orm_model.state,
                type=orm_model.type,
                documentation=orm_model.documentation,
                content=orm_model.workflow_content
                if orm_model.type is Type.WORKFLOW
                else orm_model.component_code,
                io_interface=orm_model.io_interface,
                test_wiring=orm_model.test_wiring,
                release_wiring=orm_model.release_wiring,
                released_timestamp=orm_model.released_timestamp.replace(
                    tzinfo=datetime.timezone.utc
                )
                if orm_model.released_timestamp is not None
                else None,
                disabled_timestamp=orm_model.disabled_timestamp.replace(
                    tzinfo=datetime.timezone.utc
                )
                if orm_model.disabled_timestamp is not None
                else None,
            )
        except ValidationError as error:
            msg = (
                f"Could not validate db entry for id {orm_model.id}. "
                f"Validation error was:\n{str(error)}"
            )
            raise DBIntegrityError(msg) from error

    model_config = ConfigDict(validate_assignment=True)


def attributes_to_leave_out(transformation_revision: TransformationRevision) -> set[str]:
    """Attributes to exclude from a JSON export or import request

    Tags are left out if they were not given, e.g. in a file exported by a version without
    tags. Otherwise importing the result would remove the stored tags instead of keeping them.
    """
    return {"tags"} - transformation_revision.model_fields_set


class UpdatedTransformationRevision(TransformationRevision):
    update_state: TrafoUpdateState = Field(
        TrafoUpdateState.SUCCESS, description="Indicates some relevant info on the update process"
    )

    @classmethod
    def from_transformation_revision(
        cls, trafo: TransformationRevision, update_state: TrafoUpdateState
    ) -> Self:
        return cls(**trafo.model_dump(), update_state=update_state)
