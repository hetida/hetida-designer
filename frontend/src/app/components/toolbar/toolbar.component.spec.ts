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

  describe('new revision', () => {
    const newRevisionOf = (
      state: RevisionState,
      tags?: string[]
    ): { possible: boolean; tooltip: string } => {
      component.transformation = {
        id: 'component',
        type: TransformationType.COMPONENT,
        state,
        tags
      } as Transformation;
      return {
        possible: component.isNewRevisionPossible(),
        tooltip: component.newRevisionTooltip
      };
    };

    for (const tags of [undefined, [], ['Report', 'database']]) {
      it(`should be possible for released components with tags ${tags}`, () => {
        expect(newRevisionOf(RevisionState.RELEASED, tags)).toEqual({
          possible: true,
          tooltip: 'New revision'
        });
      });
    }

    for (const state of [RevisionState.RELEASED, RevisionState.DISABLED]) {
      it(`should not be possible for ${state} base components`, () => {
        const { possible, tooltip } = newRevisionOf(state, ['base', 'Report']);
        expect(possible).toBeFalse();
        expect(tooltip).toContain('disabled for base components');
      });
    }

    it('should not be possible for drafts', () => {
      const { possible, tooltip } = newRevisionOf(RevisionState.DRAFT);
      expect(possible).toBeFalse();
      expect(tooltip).toContain('not released');
    });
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
