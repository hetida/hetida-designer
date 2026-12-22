# Lifecycle, revisions and copies

## States

- **DRAFT**: freely changeable, can be deleted. New transformations are always DRAFTs.
- **RELEASED**: fixed. Its code, inputs and outputs cannot be changed anymore (only its
  documentation and test wiring); it can be used in released workflows and by other systems.
  Releasing stores the test wiring as release wiring.
- **DEPRECATED** (state `DISABLED` in the JSON): a released transformation which should not be used
  anymore. It stays executable, also as operator of existing workflows, but is not offered for new
  work. Never suggest deprecated transformations.

Release, deprecate and delete only when the user asks for it. Released and deprecated
transformations are only overwritten (allow_overwrite_released) when the user explicitly asks to
change that released transformation; otherwise create a new revision.

## Revisions

All revisions of a transformation share a `revision_group_id`; each has its own `id` and a
`version_tag` unique within the group (semantic versions recommended, e.g. 1.0.0, 1.1.0).

- create_new_revision(id): a new DRAFT revision of a released or deprecated transformation, the way
  to change it. Default version: the next patch version. Not possible for the transformations
  shipped with hetida designer, which have the tag `base`: copy them instead.
- copy_transformation(id): a new, independent transformation (new revision group), e.g. to start a
  variant of a base component.
- release_transformation(id): releases a DRAFT, by default deprecating the other released revisions
  of its group (as the designer UI does).

## Before releasing

- Components: unit tests pass, a test execution gives plausible results, documentation, name,
  category, description and version tag are up to date, the test wiring is meaningful (it becomes
  the release wiring). Components imported with import_comp must be released.
- Workflows: no DRAFT operators, every operator input/output has a named workflow input/output with
  a link (or a constant). Release the draft components first, then upgrade_workflow_operators.

## Operators of workflows

Operators point to one revision of their transformation. upgrade_workflow_operators updates
operators of DRAFT transformations to their current state and operators of released or deprecated
transformations to the latest released revision of their group; links of inputs and outputs with
unchanged names and types are kept. Only DRAFT workflows can be changed.

get_containing_workflows(id) lists the workflows using a transformation, e.g. before deprecating
it.
