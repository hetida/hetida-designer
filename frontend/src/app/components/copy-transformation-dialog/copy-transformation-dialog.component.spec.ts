import { ComponentFixture, TestBed, waitForAsync } from '@angular/core/testing';
import { FormsModule, ReactiveFormsModule } from '@angular/forms';
import { MAT_DIALOG_DATA, MatDialogRef } from '@angular/material/dialog';
import { MockStore, provideMockStore } from '@ngrx/store/testing';
import { BasicTestModule } from 'src/app/basic-test.module';
import { ErrorVisualDirective } from 'src/app/directives/error-visual.directive';
import { TransformationType } from 'src/app/enums/transformation-type';
import { RevisionState } from 'src/app/enums/revision-state';
import { CopyTransformationDialogComponent } from './copy-transformation-dialog.component';
import { selectAllTransformations } from 'src/app/store/transformation/transformation.selectors';
import { RouterModule } from '@angular/router';
import { TagInputComponent } from '../tag-input/tag-input.component';
import { Transformation } from '../../model/transformation';
import { ConfigService } from '../../service/configuration/config.service';
import { of } from 'rxjs';

describe('CopyTransformationDialogComponent', () => {
  let component: CopyTransformationDialogComponent;
  let fixture: ComponentFixture<CopyTransformationDialogComponent>;
  let mockConfigService: jasmine.SpyObj<ConfigService>;
  let dialogRef: jasmine.SpyObj<
    MatDialogRef<CopyTransformationDialogComponent>
  >;

  const createConfigServiceMock = () =>
    jasmine.createSpyObj<ConfigService>('ConfigService', {
      getConfig: of({
        apiEndpoint: '/api'
      })
    });

  beforeEach(waitForAsync(() => {
    mockConfigService = createConfigServiceMock();
    dialogRef = jasmine.createSpyObj('MatDialogRef', ['close']);

    TestBed.configureTestingModule({
      imports: [
        BasicTestModule,
        FormsModule,
        ReactiveFormsModule,
        RouterModule.forRoot([])
      ],
      declarations: [
        CopyTransformationDialogComponent,
        ErrorVisualDirective,
        TagInputComponent
      ],
      providers: [
        provideMockStore(),
        { provide: MatDialogRef, useValue: dialogRef },
        {
          provide: ConfigService,
          useValue: mockConfigService
        },
        {
          provide: MAT_DIALOG_DATA,
          useValue: {
            title: 'MOCK',
            content: 'MOCK',
            actionOk: 'MOCK',
            actionCancel: 'MOCK',
            transformation: {
              id: 'mockId1',
              revision_group_id: 'mockGroupId',
              name: 'mock1',
              description: 'mock description',
              category: 'EXAMPLES',
              version_tag: '0.0.1',
              tags: ['report'],
              released_timestamp: new Date().toISOString(),
              disabled_timestamp: new Date().toISOString(),
              state: RevisionState.DRAFT,
              type: TransformationType.COMPONENT,
              documentation: null,
              content: 'python code',
              io_interface: {
                inputs: [],
                outputs: []
              },
              test_wiring: {
                input_wirings: [],
                output_wirings: []
              }
            },
            disabledState: {
              name: true,
              category: true,
              description: true,
              tag: true,
              tags: false
            }
          }
        }
      ]
    }).compileComponents();
  }));

  beforeEach(() => {
    const mockStore = TestBed.inject(MockStore);
    // the dialog edits a copy of the transformation in the store
    mockStore.overrideSelector(selectAllTransformations, [
      TestBed.inject(MAT_DIALOG_DATA).transformation,
      { id: 'mockId2', tags: ['Wasser', 'base'] } as Transformation
    ]);
    fixture = TestBed.createComponent(CopyTransformationDialogComponent);
    component = fixture.componentInstance;
    fixture.detectChanges();
  });

  const enterTag = (text: string) => {
    const input: HTMLInputElement = fixture.nativeElement.querySelector(
      '[data-testid="tag-input-copy-transformation-dialog"]'
    );
    input.value = text;
    input.dispatchEvent(new Event('input'));
    fixture.detectChanges();
  };
  const removeTag = () => {
    fixture.nativeElement.querySelector('.mat-mdc-chip-remove').click();
    fixture.detectChanges();
  };

  it('should create', () => {
    expect(component).toBeTruthy();
  });

  it('should distinguish the version tag from the tags', () => {
    const labels = Array.from<HTMLElement>(
      fixture.nativeElement.querySelectorAll('mat-label')
    ).map(label => label.textContent);

    expect(labels.slice(-2)).toEqual(['Version tag', 'Tags']);
  });

  it('should close with the changed tags', () => {
    removeTag();
    enterTag('wasser');
    // without pressing enter in the input before
    component._onOk();

    expect(dialogRef.close.calls.mostRecent().args[0].tags).toEqual(['Wasser']);
  });

  it('should not close if the entered tag is invalid', () => {
    enterTag('two words');
    component._onOk();
    fixture.detectChanges();

    expect(dialogRef.close).not.toHaveBeenCalled();
    expect(
      fixture.nativeElement.querySelector('[role="alert"]').textContent
    ).toContain('no spaces');
  });

  it('should allow to correct the spelling of a tag only this transformation has', () => {
    removeTag();
    enterTag('Report');
    component._onOk();

    expect(dialogRef.close.calls.mostRecent().args[0].tags).toEqual(['Report']);
  });
});
