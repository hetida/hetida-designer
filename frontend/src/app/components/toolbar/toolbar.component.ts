import {
  Component,
  DestroyRef,
  inject,
  Input,
  OnInit,
  HostListener
} from '@angular/core';
import { takeUntilDestroyed } from '@angular/core/rxjs-interop';
import { Store } from '@ngrx/store';
import { NgHetidaFlowchartService } from 'ng-hetida-flowchart';
import { ReplaySubject } from 'rxjs';
import { switchMap, take } from 'rxjs/operators';
import { TransformationType } from 'src/app/enums/transformation-type';
import { RevisionState } from 'src/app/enums/revision-state';
import { TransformationActionService } from 'src/app/service/transformation/transformation-action.service';
import { TransformationState } from 'src/app/store/transformation/transformation.state';
import {
  isWorkflowTransformation,
  Transformation
} from '../../model/transformation';
import { isBaseTransformation } from '../../model/tags';
import { selectTransformationById } from '../../store/transformation/transformation.selectors';
import { selectActiveTabItem } from 'src/app/store/tab-item/tab-item.selectors';
import { WorkflowEditorService } from 'src/app/service/workflow-editor/workflow-editor.service';
@Component({
  selector: 'hd-toolbar',
  templateUrl: './toolbar.component.html',
  styleUrls: ['./toolbar.component.scss'],
  standalone: false
})
export class ToolbarComponent implements OnInit {
  public transformation: Transformation | undefined;
  // Starts out incomplete: until the transformation is loaded there is nothing
  // that could be executed, and reporting it as complete would offer actions
  // that then silently do nothing.
  public incompleteFlag = true;

  private readonly _transformationId$ = new ReplaySubject<string>();
  private readonly _destroyRef = inject(DestroyRef);

  @Input()
  set transformationId(transformationId: string) {
    this._transformationId$.next(transformationId);
  }

  constructor(
    private readonly transformationStore: Store<TransformationState>,
    private readonly flowchartService: NgHetidaFlowchartService,
    private readonly transformationActionService: TransformationActionService,
    private readonly workflowEditorService: WorkflowEditorService
  ) {}

  ngOnInit(): void {
    // `incompleteFlag` used to be recomputed by a 100ms timer, which ran change
    // detection ten times a second for every open tab. It can only change when
    // the transformation does, and every edit is dispatched to the store, so
    // deriving it from the same subscription is both cheaper and more accurate.
    this._transformationId$
      .pipe(
        takeUntilDestroyed(this._destroyRef),
        switchMap(transformationId =>
          this.transformationStore.select(
            selectTransformationById(transformationId)
          )
        )
      )
      .subscribe(transformation => {
        this.transformation = transformation;
        this.incompleteFlag =
          this.transformationActionService.isIncomplete(transformation);
      });
  }

  private isActiveTab(): boolean {
    let isActive = false;

    this.transformationStore
      .select(selectActiveTabItem)
      .pipe(take(1)) // Take only the current value
      .subscribe(activeTabItem => {
        // Check if this toolbar's transformation matches the active tab
        isActive = activeTabItem?.transformationId === this.transformation?.id;
      });

    return isActive;
  }

  @HostListener('document:keydown.shift.enter', ['$event'])
  handleExecuteHotkey(event: KeyboardEvent) {
    event.preventDefault();

    // Only execute if this toolbar belongs to the active tab
    if (!this.isActiveTab()) {
      return;
    }

    if (!this.incompleteFlag && this.transformation) {
      this.execute();
    }
  }

  @HostListener('document:keydown.alt.enter', ['$event'])
  handleExecuteTestWiringHotkey(event: KeyboardEvent) {
    event.preventDefault();

    // Only execute if this toolbar belongs to the active tab
    if (!this.isActiveTab()) {
      return;
    }

    if (!this.incompleteFlag && this.transformation) {
      this.transformationActionService.execute(this.transformation, true);
    }
  }
  zoomIn() {
    this.flowchartService.zoomIn(this.transformation.id);
  }

  zoomOut() {
    this.flowchartService.zoomOut(this.transformation.id);
  }

  showWorkflow() {
    this.flowchartService.showEntireWorkflow(this.transformation.id);
  }

  get autoLayoutTooltip(): string {
    if (!this.isReleasedOrDeprecated()) {
      return 'Auto layout: arrange the operators from left to right along their links';
    }
    return 'Cannot change the layout of released workflows';
  }

  autoLayout(): void {
    if (!this.isReleasedOrDeprecated()) {
      this.workflowEditorService.autoLayout(this.transformation.id);
    }
  }

  showDocumentation() {
    this.transformationActionService.showDocumentation(this.transformation.id);
  }

  async execute() {
    await this.transformationActionService.execute(this.transformation);
  }

  get isComponent(): boolean {
    return this.transformation.type === TransformationType.COMPONENT;
  }

  get isWorkflow(): boolean {
    return this.transformation.type === TransformationType.WORKFLOW;
  }

  get isWorkflowWithoutIo(): boolean {
    return (
      isWorkflowTransformation(this.transformation) &&
      this.transformationActionService.isWorkflowWithoutIo(this.transformation)
    );
  }

  get publishTooltip(): string {
    if (!this.isReleasedOrDeprecated()) {
      return 'Publish';
    }
    return 'Already published';
  }

  get upgradeWorkflowOperatorsTooltip(): string {
    if (!this.isReleasedOrDeprecated()) {
      return [
        'Upgrade workflow operators',
        // prettier-ignore
        '- DRAFT operators => update to revision\'s current state',
        '- RELEASED / DISABLED operators => newest revision in revision group'
      ].join('\n');
    }
    return 'Cannot upgrade operators for released workflows';
  }

  get updateExpandTooltip(): string {
    if (!this.isReleasedOrDeprecated()) {
      return 'Update and Expand code (Wirings, Formatting, Documentation)';
    }
    return 'Cannot change code for released component';
  }

  get unitTestTooltip(): string {
    return 'Run Unit Tests defined in Component Code';
  }

  publish(): void {
    this.transformationActionService.publish(this.transformation);
  }

  upgradeWorkflowOperators(): void {
    this.transformationActionService.upgradeWorkflowOperators(
      this.transformation
    );
  }

  updateExpand(): void {
    this.transformationActionService.updateExpand(this.transformation);
  }

  unitTestComponent(): void {
    this.transformationActionService.unitTestComponent(this.transformation);
  }

  configureIO() {
    this.transformationActionService.configureIO(this.transformation);
    this.incompleteFlag = this.transformationActionService.isIncomplete(
      this.transformation
    );
  }

  get deprecateTooltip(): string {
    if (!this.isReleased()) {
      return `Deprecate is disabled, because the ${this.transformation.type.toLowerCase()} is not released.`;
    }
    return 'Deprecate';
  }

  deprecate(): void {
    this.transformationActionService.deprecate(this.transformation);
  }

  copy() {
    this.transformationActionService.copy(this.transformation);
  }

  get newRevisionTooltip(): string {
    if (!this.isReleasedOrDeprecated()) {
      return `New revision is disabled, because the ${this.transformation.type.toLowerCase()} is not released.`;
    }
    if (isBaseTransformation(this.transformation)) {
      const type = this.transformation.type.toLowerCase();
      return `New revision is disabled for base ${type}s. Use Copy to create your own ${type} from it.`;
    }
    return 'New revision';
  }

  isNewRevisionPossible(): boolean {
    return (
      this.isReleasedOrDeprecated() &&
      !isBaseTransformation(this.transformation)
    );
  }

  newRevision() {
    this.transformationActionService.newRevision(this.transformation);
  }

  isReleased() {
    return this.transformation.state === RevisionState.RELEASED;
  }

  isDeprecated() {
    return this.transformation.state === RevisionState.DISABLED;
  }

  isReleasedOrDeprecated() {
    return (
      this.transformation.state === RevisionState.RELEASED ||
      this.transformation.state === RevisionState.DISABLED
    );
  }

  get executeTooltip(): string {
    if (this.incompleteFlag === true) {
      return `Cannot execute, because the ${this.transformation.type.toLowerCase()} is incomplete.`;
    }
    return 'Execute (Shift+Enter) / Execute current test wiring (Alt + Enter)';
  }

  get deleteTooltip(): string {
    if (this.isReleasedOrDeprecated()) {
      return `Cannot delete this ${this.transformation.type.toLowerCase()}, because it is already released`;
    }
    return 'Delete';
  }

  delete() {
    this.transformationActionService.delete(this.transformation).subscribe();
  }

  editDetails(): void {
    this.transformationActionService.editDetails(this.transformation);
  }
}
