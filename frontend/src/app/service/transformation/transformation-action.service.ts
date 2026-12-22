import { Injectable } from '@angular/core';
import { FormControl } from '@angular/forms';
import { MatDialog } from '@angular/material/dialog';
import {
  ConfirmClickEvent,
  ExecutionDialogData,
  IoInterface,
  WiringDialogComponent
} from 'hd-wiring';
import { Observable, lastValueFrom, of } from 'rxjs';
import { finalize, first, map, switchMap, take, tap } from 'rxjs/operators';
import {
  ComponentIODialogComponent,
  ComponentIoDialogData
} from 'src/app/components/component-io-dialog/component-io-dialog.component';
import {
  ConfirmDialogComponent,
  ConfirmDialogData,
  ConfirmDialogResult
} from 'src/app/components/confirmation-dialog/confirm-dialog.component';
import { CopyTransformationDialogComponent } from 'src/app/components/copy-transformation-dialog/copy-transformation-dialog.component';
import {
  WorkflowIODialogComponent,
  WorkflowIODialogData
} from 'src/app/components/workflow-io-dialog/workflow-io-dialog.component';
import { TransformationType } from 'src/app/enums/transformation-type';
import { RevisionState } from 'src/app/enums/revision-state';
import { PythonIdentifierValidator } from 'src/app/validation/python-identifier-validator';
import { PythonKeywordBlacklistValidator } from 'src/app/validation/python-keyword-validator';
import { v4 as uuid } from 'uuid';
import { TransformationDialogData } from '../../model/transformation-dialog-data';
import { NotificationService } from '../notifications/notification.service';
import { TabItemService } from '../tab-item/tab-item.service';
import { TransformationService } from './transformation.service';
import {
  ComponentTransformation,
  isComponentTransformation,
  isWorkflowTransformation,
  TrafoUpdateState,
  Transformation,
  WorkflowTransformation
} from '../../model/transformation';
import { BASE_TAG, isBaseTransformation } from '../../model/tags';
import { Store } from '@ngrx/store';
import { TransformationState } from 'src/app/store/transformation/transformation.state';
import { selectTransformationsByRevisionGroupId } from 'src/app/store/transformation/transformation.selectors';
import { ExecutionResponse } from '../../components/protocol-viewer/protocol-viewer.component';
import { IOConnector } from 'src/app/model/io-connector';
import { Connector } from 'src/app/model/connector';
import { Link } from 'src/app/model/link';
import { Constant } from 'src/app/model/constant';
import {
  DeleteResult,
  TransformationHttpService
} from '../http-service/transformation-http.service';
import { Utils } from '../../utils/utils';
import { QueryParameterService } from '../query-parameter/query-parameter.service';
import { TextResultDialogService } from '../text-result-service/text-result-dialog.service';
import { IOTypeOption } from 'hetida-flowchart/types/IOTypeOption';

/**
 * Actions like opening copy dialog, or other actions are collected here
 */
@Injectable({
  providedIn: 'root'
})
export class TransformationActionService {
  constructor(
    private readonly dialog: MatDialog,
    private readonly transformationStore: Store<TransformationState>,
    private readonly transformationHttpService: TransformationHttpService,
    private readonly transformationService: TransformationService,
    private readonly tabItemService: TabItemService,
    private readonly notificationService: NotificationService,
    private readonly queryParameterService: QueryParameterService,
    private readonly resultDialogService: TextResultDialogService
  ) {}

  public async execute(
    transformationOrStub: Transformation,
    useCurrentTestWiring: boolean = false
  ) {
    const transformation = await this.ensureFull(transformationOrStub);
    if (this.isIncomplete(transformation)) {
      return;
    }

    let title: string;

    if (transformation.type === TransformationType.COMPONENT) {
      title = 'Execute Component';
    } else if (transformation.type === TransformationType.WORKFLOW) {
      title = 'Execute Workflow';
    } else {
      console.warn(
        'A new component type is introduced or the type property of item does not have the correct spelling'
      );
      title = 'Execute Unknown';
    }

    if (useCurrentTestWiring) {
      // Validate that all required inputs have wirings in the current test_wiring

      const requiredInputs = transformation.io_interface.inputs.filter(
        input => input.type === IOTypeOption.REQUIRED
      );

      const wiredInputIds = new Set(
        transformation.test_wiring.input_wirings.map(
          wiring => wiring.workflow_input_name
        )
      );

      const missingWirings = requiredInputs.filter(
        input => !wiredInputIds.has(input.name)
      );

      if (missingWirings.length > 0) {
        console.error('Missing wirings for required inputs:', missingWirings);
        // continue with the normal procedure, i.e. open the wiring dialog
      } else {
        // execute with test wiring instead of the normal procedure.
        this.transformationService
          .testTransformation(transformation.id, transformation.test_wiring)
          .subscribe();
        return;
      }
    }

    const adapterList = await lastValueFrom(
      this.transformationHttpService.getAdapterList()
    );

    const dialogRef = this.dialog.open<
      WiringDialogComponent,
      ExecutionDialogData,
      never
    >(WiringDialogComponent, {
      data: {
        title,
        wiringItem: transformation,
        adapterList
      }
    });

    const transformationExecution$ = (
      executeTestClickEvent: ConfirmClickEvent
    ): Observable<ExecutionResponse> => {
      return this.transformationService.testTransformation(
        executeTestClickEvent.id,
        executeTestClickEvent.test_wiring
      );
    };

    dialogRef.componentInstance.cancelDialogClick.subscribe(() => {
      dialogRef.close();
    });

    dialogRef.componentInstance.confirmClick
      .pipe(
        tap(() => dialogRef.close()),
        switchMap(executeTestClickEvent =>
          this.transformationService
            .getFullTransformation(executeTestClickEvent.id)
            .pipe(
              map(selectedTransformation => ({
                selectedTransformation,
                test_wiring: executeTestClickEvent.test_wiring
              }))
            )
        ),
        switchMap(({ selectedTransformation, test_wiring }) =>
          this.transformationService.updateTransformation({
            ...selectedTransformation,
            test_wiring
          })
        ),
        switchMap(updatedTransformation$ =>
          transformationExecution$({
            id: updatedTransformation$.id,
            test_wiring: updatedTransformation$.test_wiring
          })
        ),
        finalize(() => dialogRef.close())
      )
      .subscribe();
  }

  public async editDetails(transformationOrStub: Transformation) {
    const transformation = await this.ensureFull(transformationOrStub);
    const isReleasedOrDisabled = this.isReleasedOrDisabled(transformation);
    const dialogRef = this.dialog.open<
      CopyTransformationDialogComponent,
      TransformationDialogData,
      Transformation | undefined
    >(CopyTransformationDialogComponent, {
      width: '640px',
      data: {
        title: `Edit ${transformation.type.toLowerCase()} ${
          transformation.name
        } ${transformation.version_tag}`,
        content: '',
        actionOk: 'Save Details',
        actionCancel: 'Cancel',
        deleteButtonText: 'Delete Draft',
        showDeleteButton: transformation.state === RevisionState.DRAFT,
        showContainingWorkflows: true,
        transformation: Utils.deepCopy(transformation),
        disabledState: {
          name: isReleasedOrDisabled,
          category: isReleasedOrDisabled,
          tag: isReleasedOrDisabled,
          tags: isReleasedOrDisabled,
          description: isReleasedOrDisabled
        }
      }
    });

    dialogRef.componentInstance.onDelete.subscribe(
      (transformationToDelete: Transformation) =>
        this.delete(transformationToDelete).subscribe(isDeleted => {
          if (isDeleted) {
            dialogRef.close();
          }
        })
    );

    dialogRef
      .afterClosed()
      .pipe(
        switchMap((transformationToUpdate: Transformation | undefined) => {
          if (transformationToUpdate) {
            return this.transformationService.updateTransformation(
              transformationToUpdate
            );
          }
          return of(null);
        })
      )
      .subscribe();
  }

  public async newRevision(transformationOrStub: Transformation) {
    if (
      !this.isReleasedOrDisabled(transformationOrStub) ||
      isBaseTransformation(transformationOrStub)
    ) {
      return;
    }
    const transformation = await this.ensureFull(transformationOrStub);
    const newId = uuid().toString();
    const groupId = transformation.revision_group_id;
    const copyOfTransformation: Transformation = this.copyTransformation(
      newId,
      groupId,
      'Draft',
      transformation,
      true
    );
    const dialogRef = this.dialog.open<
      CopyTransformationDialogComponent,
      TransformationDialogData,
      Transformation | undefined
    >(CopyTransformationDialogComponent, {
      width: '640px',
      data: {
        title: 'Create new revision?',
        content: `This ${copyOfTransformation.type.toLowerCase()} is already released. Do you want to create a new revision?`,
        actionOk: 'Create new revision',
        actionCancel: 'Cancel',
        transformation: copyOfTransformation,
        disabledState: {
          name: true,
          category: false,
          tag: false,
          tags: false,
          description: false
        }
      }
    });

    dialogRef.afterClosed().subscribe(newTransformationRevision => {
      this.saveAndNavigate(newTransformationRevision);
    });
  }

  public delete(transformation: Transformation): Observable<boolean> {
    if (this.isReleasedOrDisabled(transformation)) {
      return of(false);
    }

    const dialogRef = this.dialog.open<
      ConfirmDialogComponent,
      ConfirmDialogData,
      ConfirmDialogResult
    >(ConfirmDialogComponent, {
      width: '640px',
      data: {
        title: `Delete ${transformation.type.toLowerCase()} ${
          transformation.name
        } (${transformation.version_tag})`,
        content: `Do you want to delete this ${transformation.type.toLowerCase()} permanently?`,
        actionOk: `Delete ${transformation.type.toLowerCase()}`,
        actionCancel: 'Cancel'
      }
    });

    return dialogRef.afterClosed().pipe(
      switchMap(result => {
        if (result?.confirmed) {
          return this.doDeleteTransformation(transformation).pipe(
            switchMap(() => of(result?.confirmed))
          );
        }
        return of(result?.confirmed);
      })
    );
  }

  public isReleasedOrDisabled(transformation: Transformation) {
    return (
      transformation.state === RevisionState.RELEASED ||
      transformation.state === RevisionState.DISABLED
    );
  }

  public upgradeWorkflowOperators(transformation: Transformation): void {
    if (transformation.type === TransformationType.WORKFLOW) {
      if (transformation.state === RevisionState.DRAFT) {
        this.transformationService
          .upgradeWorkflowOperators(transformation)
          .subscribe();
      }
    } else {
      this.notificationService.warn(
        `This ${transformation.type.toLowerCase()} is not a workflow and therefore has no operators.`
      );
      return;
    }
  }

  public updateExpand(transformation: Transformation): void {
    if (transformation.type === TransformationType.COMPONENT) {
      if (transformation.state === RevisionState.DRAFT) {
        this.transformationService
          .updateExpandComponent(transformation)
          .subscribe();
      }
    } else {
      this.notificationService.warn(
        `This ${transformation.type.toLowerCase()} is not a component and therefore has no code.`
      );
      return;
    }
  }

  public unitTestComponent(transformation: Transformation): void {
    if (transformation.type === TransformationType.COMPONENT) {
      this.resultDialogService.openDialogWithLoading(
        'Unit Test Results',
        this.transformationService
          .unitTestComponent(transformation)
          .pipe(
            map(
              test_results =>
                `${test_results.pytest_stdout_str}\n\nSTDERR:\n${test_results.pytest_stderr_str}`
            )
          ),
        'Running unit tests...'
      );
    } else {
      this.notificationService.warn(
        `This ${transformation.type.toLowerCase()} is not a component. Only components can have unit tests.`
      );
      return;
    }
  }

  public async publish(transformationOrStub: Transformation) {
    const transformation = await this.ensureFull(transformationOrStub);
    if (this.isIncomplete(transformation)) {
      this.notificationService.warn(
        `This ${transformation.type.toLowerCase()} is incomplete and cannot be published`
      );
      return;
    }

    if (this.containsDraftOperators(transformation)) {
      this.notificationService.warn([
        `This ${transformation.type.toLowerCase()} contains DRAFT operators and cannot be published. ` +
          'Consider releasing all used transformations and then upgrading all operators via the toolbar button ',
        // Same icon as the "Upgrade workflow operators" button in the toolbar.
        { icon: 'auto_awesome' },
        ' (Upgrade workflow operators) here in the workflow toolbar.'
      ]);
      return;
    }

    if (transformation.state === RevisionState.DRAFT) {
      const dialogRef = this.dialog.open<
        ConfirmDialogComponent,
        ConfirmDialogData,
        ConfirmDialogResult
      >(ConfirmDialogComponent, {
        width: '640px',
        data: {
          title: `Publish component ${transformation.name} (${transformation.version_tag})`,
          content: `Do you want to publish this ${transformation.type.toLowerCase()}?`,
          actionOk: `Publish ${transformation.type.toLowerCase()}`,
          actionCancel: 'Cancel',
          checkboxes: [
            {
              key: 'deprecateAllOtherRevisions',
              label: 'Deprecate all other revisions of this transformation',
              checked: true
            }
          ]
        }
      });

      dialogRef
        .afterClosed()
        .pipe(
          switchMap(result => {
            if (result?.confirmed) {
              const deprecateOtherRevisions =
                result.checkboxValues?.deprecateAllOtherRevisions || false;
              return this.transformationService
                .releaseTransformation(transformation)
                .pipe(
                  switchMap(updatedTrafo => {
                    if (
                      updatedTrafo.update_state === TrafoUpdateState.SUCCESS &&
                      deprecateOtherRevisions
                    ) {
                      // Successfully released, and now we want to deprecate other released revisions
                      // of this transformation revision group
                      return this.transformationStore
                        .select(
                          selectTransformationsByRevisionGroupId(
                            updatedTrafo.type, // same type
                            updatedTrafo.revision_group_id,
                            false
                          )
                        )
                        .pipe(
                          take(1), // want to operate on whole list as provided once
                          tap(filteredTrafos => {
                            for (const filteredTrafo of filteredTrafos) {
                              // disabled all released ones different from the newly released revision:
                              if (
                                filteredTrafo.state ===
                                  RevisionState.RELEASED &&
                                filteredTrafo.id !== transformation.id
                              ) {
                                this.transformationService
                                  .disableTransformation(filteredTrafo)
                                  .subscribe(disabledTrafo => {
                                    console.warn(
                                      `Disabled / deprecated: ${disabledTrafo.name} (${disabledTrafo.version_tag}) (${disabledTrafo.id})`
                                    );
                                  });
                              }
                            }
                          }),
                          map(() => updatedTrafo)
                        );
                    } else {
                      return of(updatedTrafo);
                    }
                  })
                );
            }
            return of(null);
          })
        )
        .subscribe();
    }
  }

  public async copy(transformationOrStub: Transformation) {
    const transformation = await this.ensureFull(transformationOrStub);
    const newId = uuid().toString();
    const groupId = uuid().toString();
    const copyOfTransformation: Transformation = this.copyTransformation(
      newId,
      groupId,
      'Copy',
      transformation
    );

    let type = copyOfTransformation.type.toLowerCase();
    type = `${type.charAt(0).toUpperCase() + type.slice(1)}`;

    const dialogRef = this.dialog.open<
      CopyTransformationDialogComponent,
      Omit<TransformationDialogData, 'content'>,
      Transformation | undefined
    >(CopyTransformationDialogComponent, {
      width: '640px',
      data: {
        title: `Copy ${type} ${transformation.name} ${transformation.version_tag}`,
        actionOk: `Copy ${type}`,
        actionCancel: 'Cancel',
        transformation: copyOfTransformation,
        disabledState: {
          name: false,
          category: false,
          tag: false,
          tags: false,
          description: false
        }
      }
    });

    dialogRef.afterClosed().subscribe(copiedTransformation => {
      this.saveAndNavigate(copiedTransformation);
    });
  }

  public async configureIO(transformationOrStub: Transformation) {
    const transformation = await this.ensureFull(transformationOrStub);
    if (
      isWorkflowTransformation(transformation) &&
      transformation.content.inputs.length === 0 &&
      transformation.content.outputs.length === 0 &&
      transformation.content.constants.length === 0
    ) {
      return;
    }

    if (isComponentTransformation(transformation)) {
      this.configureComponentIO(transformation);
    } else {
      this.configureWorkflowIO(transformation);
    }
  }

  public showDocumentation(transformationId: string, openTabInEditMode = true) {
    this.tabItemService.addDocumentationTab(
      transformationId,
      openTabInEditMode
    );
  }

  public newWorkflow(): void {
    const dialogRef = this.dialog.open<
      CopyTransformationDialogComponent,
      Omit<TransformationDialogData, 'content'>,
      Transformation | undefined
    >(CopyTransformationDialogComponent, {
      width: '640px',
      data: {
        title: 'Create new workflow',
        actionOk: 'Create Workflow',
        actionCancel: 'Cancel',
        transformation:
          this.transformationService.getDefaultWorkflowTransformation(),
        disabledState: {
          name: false,
          category: false,
          tag: false,
          tags: false,
          description: false
        }
      }
    });

    dialogRef.afterClosed().subscribe(transformation => {
      if (transformation === undefined) {
        return;
      }
      this.tabItemService.createTransformationAndOpenInNewTab(transformation);
    });
  }

  public newComponent(): void {
    const dialogRef = this.dialog.open<
      CopyTransformationDialogComponent,
      Omit<TransformationDialogData, 'content'>,
      Transformation | undefined
    >(CopyTransformationDialogComponent, {
      width: '640px',
      data: {
        title: 'Create new component',
        actionOk: 'Create Component',
        actionCancel: 'Cancel',
        transformation:
          this.transformationService.getDefaultComponentTransformation(),
        disabledState: {
          name: false,
          category: false,
          tag: false,
          tags: false,
          description: false
        }
      }
    });

    dialogRef.afterClosed().subscribe(transformation => {
      if (transformation) {
        this.tabItemService.createTransformationAndOpenInNewTab(transformation);
      }
    });
  }

  public deprecate(transformation: Transformation) {
    if (transformation.state !== RevisionState.RELEASED) {
      return;
    }
    const dialogRef = this.dialog.open<
      ConfirmDialogComponent,
      ConfirmDialogData,
      ConfirmDialogResult
    >(ConfirmDialogComponent, {
      width: '640px',
      data: {
        title: `Deprecate ${transformation.type.toLowerCase()} ${
          transformation.name
        } (${transformation.version_tag})`,
        content: `Do you want to deprecate this ${transformation.type.toLowerCase()}?`,
        actionOk: `Deprecate ${transformation.type.toLowerCase()}`,
        actionCancel: 'Cancel'
      }
    });

    dialogRef
      .afterClosed()
      .pipe(
        switchMap(result => {
          if (result?.confirmed) {
            this.queryParameterService.deleteQueryParameter(transformation.id);
            return this.transformationService.disableTransformation(
              transformation
            );
          }
          return of(null);
        })
      )
      .subscribe();
  }

  public isIncomplete(transformation: Transformation | undefined): boolean {
    let isIncomplete = true;
    if (isWorkflowTransformation(transformation)) {
      isIncomplete = this.isWorkflowIncomplete(transformation);
    } else if (isComponentTransformation(transformation)) {
      isIncomplete =
        transformation.io_interface.inputs.length === 0 &&
        transformation.io_interface.outputs.length === 0;
    }
    return isIncomplete;
  }

  public containsDraftOperators(
    transformation: Transformation | undefined
  ): boolean {
    if (isWorkflowTransformation(transformation)) {
      const workflowContent = transformation.content;
      return workflowContent.operators.some(operator => {
        return operator.state === RevisionState.DRAFT;
      });
    }
    return false;
  }

  public isWorkflowWithoutIo(
    workflowTransformation: WorkflowTransformation | undefined
  ): boolean {
    const isWorkflowWithoutIo =
      workflowTransformation.content.inputs.length === 0 &&
      workflowTransformation.content.outputs.length === 0 &&
      workflowTransformation.content.constants.length === 0;
    return isWorkflowWithoutIo;
  }

  public doDeleteTransformation(
    transformation: Transformation
  ): Observable<DeleteResult> {
    this.tabItemService.deselectActiveTabItem();

    this.queryParameterService.deleteQueryParameter(transformation.id);
    return this.transformationService
      .deleteTransformation(transformation.id)
      .pipe(
        tap(result => {
          if (result.success) {
            // prettier-ignore
            // tslint:disable-next-line:no-console
            // eslint-disable-next-line no-console
            console.info('Successfully deleted transformation.');
          }
        })
      );
  }

  /**
   * Transformations passed to the public actions may be stubs from the store
   * (see isFullTransformation), but the actions need all of their fields.
   */
  protected async ensureFull(
    transformation: Transformation
  ): Promise<Transformation> {
    return lastValueFrom(
      this.transformationService.ensureFullTransformation(transformation)
    );
  }

  protected incrementPatch(version: string): string | null {
    // Regex for basic semver format: major.minor.patch
    const semverRegex = /^(\d+)\.(\d+)\.(\d+)$/;
    const match = version.match(semverRegex);

    if (!match) {
      return null; // Not a valid semver string
    }

    const major = match[1];
    const minor = match[2];
    const patch = parseInt(match[3], 10) + 1;

    return `${major}.${minor}.${patch}`;
  }

  // Visible for testing
  protected copyTransformation(
    newId: string,
    groupId: string,
    suffix: string,
    transformation: Transformation,
    try_increase_version: boolean = false
  ): Transformation {
    let copy: Transformation = null;

    let new_version = transformation.version_tag;
    if (try_increase_version) {
      const patchedVersion = this.incrementPatch(transformation.version_tag);
      new_version =
        patchedVersion !== null ? patchedVersion : transformation.version_tag;
    }

    if (new_version === transformation.version_tag) {
      new_version = `${new_version} ${suffix}`;
    }

    // copies of base components and workflows are none
    const tags = transformation.tags?.filter(tag => tag !== BASE_TAG);

    if (isWorkflowTransformation(transformation)) {
      copy = {
        ...transformation,
        tags,
        id: newId,
        revision_group_id: groupId,
        version_tag: new_version,
        state: RevisionState.DRAFT,
        released_timestamp: null,
        disabled_timestamp: null,
        release_wiring: null,
        // io_interface is generated in the backend for workflows, so we just send empty arrays
        io_interface: {
          inputs: [],
          outputs: []
        }
      };
    } else if (isComponentTransformation(transformation)) {
      copy = {
        ...transformation,
        tags,
        id: newId,
        revision_group_id: groupId,
        version_tag: new_version,
        state: RevisionState.DRAFT,
        released_timestamp: null,
        disabled_timestamp: null,
        release_wiring: null,
        // io_interface will copied for components, with new ids
        io_interface: {
          inputs: transformation.io_interface.inputs.map(input => ({
            ...input,
            id: uuid().toString()
          })),
          outputs: transformation.io_interface.outputs.map(output => ({
            ...output,
            id: uuid().toString()
          }))
        }
      };
    }

    return copy;
  }

  private saveAndNavigate(transformation: Transformation | undefined): void {
    if (transformation === undefined) {
      return;
    }

    // by copy the released_timestamp must be emptied
    transformation.released_timestamp = null;
    this.tabItemService.createTransformationAndOpenInNewTab(transformation);
  }

  /**
   * checks if the workflow is in an incomplete state
   * - has no operators
   * - any input name is empty or not a valid python identifier
   * - any output name is empty or not a valid python identifier
   * - any input name is a python keyword
   * - any output name is a python keyword
   * - there isn't a link to every output
   * - there isn't a link from every input
   */
  private isWorkflowIncomplete(workflow: WorkflowTransformation): boolean {
    const workflowContent = workflow.content;
    const hasValidNameAndLink = (name: string, id: string) => {
      const formControl = new FormControl(name, [
        PythonIdentifierValidator(false),
        PythonKeywordBlacklistValidator()
      ]);
      if (formControl.invalid) {
        return false;
      }
      return workflowContent.links.some(
        link => link.start.connector.id === id || link.end.connector.id === id
      );
    };
    return (
      workflowContent.operators.length === 0 ||
      workflowContent.inputs.some(input => {
        const isNotAConstant =
          workflowContent.constants.find(
            constant =>
              constant.connector_id === input.connector_id &&
              constant.operator_id === input.operator_id
          ) === undefined;
        let noValidNameAndLink = true;

        try {
          const foundOperatorInput = workflowContent.operators
            .find(operator => operator.id === input.operator_id)
            .inputs.find(
              operatorInput => operatorInput.id === input.connector_id
            );
          if (foundOperatorInput.exposed) {
            noValidNameAndLink = hasValidNameAndLink(input.name, input.id);
          }
          // eslint-disable-next-line @typescript-eslint/no-unused-vars
        } catch (error) {
          // Due to the hetida-flowchart component destroying / removing operators
          // and links recursively this can race with the isIncomplete check and
          // lead to inputs.find not being defined. In this case it is okay to consider
          // the workflow as incomplete for the short time where the workflow is
          // in this "broken" state.
          return true;
        }
        return isNotAConstant && noValidNameAndLink === false;
      }) ||
      workflowContent.outputs.some(output => {
        const isNotAConstant =
          workflowContent.constants.find(
            constant =>
              constant.connector_id === output.connector_id &&
              constant.operator_id === output.operator_id
          ) === undefined;
        return (
          isNotAConstant &&
          hasValidNameAndLink(output.name, output.id) === false
        );
      })
    );
  }

  private configureComponentIO(
    componentTransformation: ComponentTransformation
  ) {
    const componentIoDialogData: ComponentIoDialogData = {
      // TODO: Check whether the item is being mutated and if so remove the mutations.
      componentTransformation: Utils.deepCopy(componentTransformation),
      editMode: componentTransformation.state === RevisionState.DRAFT,
      actionOk: 'Save',
      actionCancel: 'Cancel'
    };

    const dialogRef = this.dialog.open<
      ComponentIODialogComponent,
      ComponentIoDialogData,
      ComponentTransformation | undefined
    >(ComponentIODialogComponent, {
      minHeight: '200px',
      data: componentIoDialogData
    });

    dialogRef
      .afterClosed()
      .pipe(
        switchMap(updatedComponentTransformation => {
          if (updatedComponentTransformation) {
            return this.transformationService.updateTransformation(
              updatedComponentTransformation
            );
          }
          return of(null);
        })
      )
      .subscribe();
  }

  private configureWorkflowIO(workflowTransformation: WorkflowTransformation) {
    this.transformationService
      .getFullTransformation(workflowTransformation.id)
      .subscribe(selectedTransformation => {
        if (selectedTransformation === undefined) {
          return;
        }

        const dialogRef = this.dialog.open<
          WorkflowIODialogComponent,
          WorkflowIODialogData,
          | false
          | {
              inputs: IOConnector[];
              outputs: IOConnector[];
              constants: Constant[];
            }
        >(WorkflowIODialogComponent, {
          width: '95%',
          minHeight: '200px',
          data: {
            // TODO: refactor all mutations in workflow dialog component and remove stringify
            workflowTransformation: Utils.deepCopy(
              selectedTransformation
            ) as WorkflowTransformation,
            editMode: selectedTransformation.state === RevisionState.DRAFT,
            actionOk: 'Save',
            actionCancel: 'Cancel'
          }
        });

        dialogRef
          .afterClosed()
          .pipe(first())
          .subscribe(result => {
            if (result) {
              const inputIoConnectors: IOConnector[] =
                this._updateIoItemPositions(
                  result.inputs,
                  true,
                  workflowTransformation
                );
              const outputIoConnectors: IOConnector[] =
                this._updateIoItemPositions(
                  result.outputs,
                  false,
                  workflowTransformation
                );

              const ioConnectorIds = [...result.inputs, ...result.outputs].map(
                ioConnector =>
                  `${ioConnector.operator_id}_${ioConnector.connector_id}`
              );

              const innerLinks: Link[] =
                workflowTransformation.content.links.filter(link => {
                  let isOuterLink: boolean;
                  if (
                    Utils.isNullOrUndefined(link.start.operator) ||
                    Utils.isNullOrUndefined(link.end.operator)
                  ) {
                    isOuterLink = true;
                  } else {
                    const fromIoConnectorId = `${link.start.operator}_${link.start.connector.id}`;
                    const toIoConnectorId = `${link.end.operator}_${link.end.connector.id}`;
                    isOuterLink =
                      ioConnectorIds.includes(fromIoConnectorId) ||
                      ioConnectorIds.includes(toIoConnectorId);
                  }
                  return !isOuterLink;
                });

              const links: Link[] = [
                ...innerLinks,
                ...this._createLinks(
                  inputIoConnectors,
                  outputIoConnectors,
                  result.constants
                )
              ];

              const updatedWorkflowTransformation: WorkflowTransformation = {
                ...workflowTransformation,
                io_interface: this._ioInterfaceInOrderOf(
                  workflowTransformation.io_interface,
                  inputIoConnectors,
                  outputIoConnectors
                ),
                content: {
                  ...workflowTransformation.content,
                  links,
                  inputs: inputIoConnectors,
                  outputs: outputIoConnectors,
                  constants: result.constants
                }
              };

              this.transformationService
                .updateTransformation(updatedWorkflowTransformation)
                .subscribe();
            }
          });
      });
  }

  /**
   * The io interface of a workflow with the inputs and outputs in the order of the given workflow
   * inputs and outputs, which is the order set in the workflow io dialog
   *
   * The backend keeps the order of the io interface and appends the workflow inputs missing in it,
   * e.g. a constant which was turned into an input in the dialog. So these are added here at their
   * position. The backend adjusts all inputs and outputs of the io interface to the workflow ones.
   */
  private _ioInterfaceInOrderOf(
    ioInterface: IoInterface,
    workflowInputs: IOConnector[],
    workflowOutputs: IOConnector[]
  ): IoInterface {
    const inputsById = new Map(ioInterface.inputs.map(io => [io.id, io]));
    const outputsById = new Map(ioInterface.outputs.map(io => [io.id, io]));
    return {
      inputs: workflowInputs.map(
        workflowInput =>
          inputsById.get(workflowInput.id) ?? {
            id: workflowInput.id,
            name: workflowInput.name,
            data_type: workflowInput.data_type,
            enum_values: workflowInput.enum_values,
            type: workflowInput.type,
            value: workflowInput.value
          }
      ),
      // the dialog neither adds nor removes workflow outputs
      outputs: workflowOutputs
        .map(workflowOutput => outputsById.get(workflowOutput.id))
        .filter(Utils.isDefined)
    };
  }

  protected _updateIoItemPositions(
    ioConnectors: IOConnector[],
    isInput: boolean,
    workflowTransformation: WorkflowTransformation
  ): IOConnector[] {
    return ioConnectors.map(ioConnector =>
      this._updateIoItemPosition(ioConnector, isInput, workflowTransformation)
    );
  }

  /**
   * The workflow input or output positioned next to its operator input or output
   *
   * The flowchart only shows the optional operator inputs which are exposed, so the others
   * do not count for the position, and a workflow input of one of them keeps its position.
   */
  private _updateIoItemPosition(
    ioConnector: IOConnector,
    isInput: boolean,
    workflowTransformation: WorkflowTransformation
  ): IOConnector {
    const operator = workflowTransformation.content.operators.find(
      op => op.id === ioConnector.operator_id
    );
    if (operator === undefined) {
      throw new Error('Operator not found!');
    }
    const connectors = isInput ? operator.inputs : operator.outputs;
    const connector = connectors.find(
      cio => cio.id === ioConnector.connector_id
    );
    if (connector === undefined) {
      throw new Error('Connector not found!');
    }
    const isShown = (cio: Connector) =>
      cio.type !== IOTypeOption.OPTIONAL || cio.exposed === true;
    if (!isShown(connector)) {
      return ioConnector;
    }
    const connectorIndex = connectors.filter(isShown).indexOf(connector);

    return {
      ...ioConnector,
      position: {
        x: operator.position.x + (isInput ? -250 : 450),
        y: operator.position.y + 60 + connectorIndex * 30
      }
    };
  }

  private _createLinks(
    inputIoConnectors: IOConnector[],
    outputIoConnectors: IOConnector[],
    constants: Constant[]
  ): Link[] {
    const isConnectedIoConnector = (ioConnector: IOConnector) =>
      !Utils.string.isEmptyOrUndefined(ioConnector.name);

    const inputLinks = inputIoConnectors
      .filter(isConnectedIoConnector)
      .map(ioItem => this._createInputLink(ioItem));

    const outputLinks = outputIoConnectors
      .filter(isConnectedIoConnector)
      .map(ioItem => this._createOutputLink(ioItem));

    const constantLinks = constants.map(constant =>
      this._createInputLink(constant)
    );

    return [...inputLinks, ...outputLinks, ...constantLinks];
  }

  private _createInputLink(io: IOConnector | Constant): Link {
    return {
      id: uuid().toString(),
      start: {
        connector: {
          id: io.id,
          name: io.name,
          data_type: io.data_type,
          position: io.position
        }
      },
      end: {
        operator: io.operator_id,
        connector: {
          id: io.connector_id,
          name: io.connector_name,
          data_type: io.data_type,
          position: {
            x: 0,
            y: 0
          }
        }
      },
      path: []
    };
  }

  private _createOutputLink(io: IOConnector): Link {
    return {
      id: uuid().toString(),
      start: {
        operator: io.operator_id,
        connector: {
          id: io.connector_id,
          name: io.connector_name,
          data_type: io.data_type,
          position: {
            x: 0,
            y: 0
          }
        }
      },
      end: {
        connector: {
          id: io.id,
          name: io.name,
          data_type: io.data_type,
          position: io.position
        }
      },
      path: []
    };
  }
}
