import {
  provideHttpClient,
  withInterceptorsFromDi
} from '@angular/common/http';
import {
  ComponentFixture,
  fakeAsync,
  TestBed,
  tick,
  waitForAsync
} from '@angular/core/testing';
import { MatDialogModule } from '@angular/material/dialog';
import { MatDividerModule } from '@angular/material/divider';
import { MatIconModule } from '@angular/material/icon';
import { MatSnackBarModule } from '@angular/material/snack-bar';
import { StoreModule } from '@ngrx/store';
import { IOType } from 'hetida-flowchart';
import {
  NgHetidaFlowchartModule,
  NgHetidaFlowchartService
} from 'ng-hetida-flowchart';
import { of } from 'rxjs';
import { RevisionState } from 'src/app/enums/revision-state';
import { TransformationType } from 'src/app/enums/transformation-type';
import {
  UpdatedTransformation,
  WorkflowTransformation
} from 'src/app/model/transformation';
import { TransformationService } from 'src/app/service/transformation/transformation.service';
import { WorkflowEditorService } from 'src/app/service/workflow-editor/workflow-editor.service';
import { appReducers } from 'src/app/store/app.reducers';
import { WorkflowEditorComponent } from './workflow-editor.component';

/** A workflow with an operator A linked to an operator B, which is drawn left of A */
function messyWorkflow(state: RevisionState): WorkflowTransformation {
  const operator = (id: string, x: number) => ({
    id,
    revision_group_id: 'group',
    name: id,
    type: TransformationType.COMPONENT,
    state: RevisionState.RELEASED,
    version_tag: '1.0.0',
    transformation_id: 'component',
    inputs: [
      { id: 'in', name: 'in', data_type: IOType.ANY, position: { x: 0, y: 0 } }
    ],
    outputs: [
      {
        id: 'out',
        name: 'out',
        data_type: IOType.ANY,
        position: { x: 0, y: 0 }
      }
    ],
    position: { x, y: 0 }
  });
  const connector = (id: string) => ({
    id,
    name: id,
    data_type: IOType.ANY,
    position: { x: 0, y: 0 }
  });
  return {
    id: 'workflow',
    revision_group_id: 'workflow group',
    name: 'workflow',
    category: 'Test',
    version_tag: '1.0.0',
    state,
    type: TransformationType.WORKFLOW,
    io_interface: { inputs: [], outputs: [] },
    test_wiring: { input_wirings: [], output_wirings: [] },
    content: {
      operators: [operator('A', 600), operator('B', 0)],
      links: [
        {
          id: 'link',
          start: { operator: 'A', connector: connector('out') },
          end: { operator: 'B', connector: connector('in') },
          path: [{ x: 100, y: 100 }]
        }
      ],
      inputs: [],
      outputs: [],
      constants: []
    }
  };
}
describe('WorkflowEditorComponent', () => {
  let component: WorkflowEditorComponent;
  let fixture: ComponentFixture<WorkflowEditorComponent>;

  beforeEach(waitForAsync(() => {
    TestBed.configureTestingModule({
      declarations: [WorkflowEditorComponent],
      imports: [
        NgHetidaFlowchartModule,
        StoreModule.forRoot(appReducers),
        MatIconModule,
        MatDividerModule,
        MatSnackBarModule,
        MatDialogModule
      ],
      providers: [provideHttpClient(withInterceptorsFromDi())]
    }).compileComponents();
  }));

  beforeEach(() => {
    fixture = TestBed.createComponent(WorkflowEditorComponent);
    component = fixture.componentInstance;
    fixture.detectChanges();
  });

  it('should create', () => {
    expect(component).toBeTruthy();
  });

  describe('auto layout', () => {
    let updateTransformation: jasmine.Spy;
    let showEntireWorkflow: jasmine.Spy;

    beforeEach(() => {
      updateTransformation = spyOn(
        TestBed.inject(TransformationService),
        'updateTransformation'
      ).and.callFake(workflow => of(workflow as UpdatedTransformation));
      showEntireWorkflow = spyOn(
        TestBed.inject(NgHetidaFlowchartService),
        'showEntireWorkflow'
      );
    });

    const savedPositions = () =>
      (
        updateTransformation.calls.mostRecent()
          .args[0] as WorkflowTransformation
      ).content.operators.map(operator => [operator.id, operator.position.x]);

    it('should lay out and save the workflow, then show all of it', fakeAsync(() => {
      // Arrange
      component.workflowTransformation = messyWorkflow(RevisionState.DRAFT);

      // Act
      TestBed.inject(WorkflowEditorService).autoLayout('workflow');
      tick();

      // Assert
      expect(updateTransformation).toHaveBeenCalledTimes(1);
      // B moves right of A, A to where B was
      expect(savedPositions()).toEqual([
        ['A', 0],
        ['B', 500]
      ]);
      expect(showEntireWorkflow).toHaveBeenCalledOnceWith('workflow');
    }));

    it('should ignore the auto layout of other workflows', () => {
      // Arrange
      component.workflowTransformation = messyWorkflow(RevisionState.DRAFT);

      // Act
      TestBed.inject(WorkflowEditorService).autoLayout('other workflow');

      // Assert
      expect(updateTransformation).not.toHaveBeenCalled();
    });

    for (const state of [RevisionState.RELEASED, RevisionState.DISABLED]) {
      it(`should not lay out a ${state} workflow`, () => {
        // Arrange
        const workflow = messyWorkflow(state);
        component.workflowTransformation = workflow;

        // Act
        component.autoLayout();

        // Assert
        expect(updateTransformation).not.toHaveBeenCalled();
        expect(workflow.content.operators[0].position.x).toBe(600);
      });
    }
  });
});
