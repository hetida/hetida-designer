import {
  provideHttpClient,
  withInterceptorsFromDi
} from '@angular/common/http';
import { ComponentFixture, TestBed, waitForAsync } from '@angular/core/testing';
import { MatDialogModule } from '@angular/material/dialog';
import { MatDividerModule } from '@angular/material/divider';
import { MatIconModule } from '@angular/material/icon';
import { MatSnackBarModule } from '@angular/material/snack-bar';
import { StoreModule } from '@ngrx/store';
import { appReducers } from 'src/app/store/app.reducers';
import { ToolbarComponent } from './toolbar.component';
import { RouterModule } from '@angular/router';
import { RevisionState } from 'src/app/enums/revision-state';
import { TransformationType } from 'src/app/enums/transformation-type';
import { Transformation } from 'src/app/model/transformation';
import { WorkflowEditorService } from 'src/app/service/workflow-editor/workflow-editor.service';

describe('ToolbarComponent', () => {
  let component: ToolbarComponent;
  let fixture: ComponentFixture<ToolbarComponent>;

  beforeEach(waitForAsync(() => {
    TestBed.configureTestingModule({
      declarations: [ToolbarComponent],
      imports: [
        MatIconModule,
        MatDividerModule,
        MatDialogModule,
        StoreModule.forRoot(appReducers),
        MatSnackBarModule,
        RouterModule.forRoot([])
      ],
      providers: [provideHttpClient(withInterceptorsFromDi())]
    }).compileComponents();
  }));

  beforeEach(() => {
    fixture = TestBed.createComponent(ToolbarComponent);
    component = fixture.componentInstance;
    fixture.detectChanges();
  });

  it('should create', () => {
    expect(component).toBeTruthy();
  });

  describe('auto layout', () => {
    const autoLayoutOf = (state: RevisionState): string[] => {
      const requested: string[] = [];
      TestBed.inject(WorkflowEditorService).autoLayout$.subscribe(id =>
        requested.push(id)
      );
      component.transformation = {
        id: 'workflow',
        type: TransformationType.WORKFLOW,
        state
      } as Transformation;
      component.autoLayout();
      return requested;
    };

    it('should ask the editor of a draft workflow to lay it out', () => {
      expect(autoLayoutOf(RevisionState.DRAFT)).toEqual(['workflow']);
    });

    for (const state of [RevisionState.RELEASED, RevisionState.DISABLED]) {
      it(`should not lay out a ${state} workflow`, () => {
        expect(autoLayoutOf(state)).toEqual([]);
      });
    }
  });
});
