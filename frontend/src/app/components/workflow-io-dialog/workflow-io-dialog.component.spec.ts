import { ComponentFixture, TestBed, waitForAsync } from '@angular/core/testing';
import { FormsModule, ReactiveFormsModule } from '@angular/forms';
import { MatDialogRef, MAT_DIALOG_DATA } from '@angular/material/dialog';
import { ErrorVisualDirective } from 'src/app/directives/error-visual.directive';
import { TransformationType } from 'src/app/enums/transformation-type';
import { RevisionState } from 'src/app/enums/revision-state';
import { MaterialModule } from 'src/app/material.module';
import { WorkflowIODialogComponent } from './workflow-io-dialog.component';
import { IOType } from 'hetida-flowchart';
import { NgHetidaFlowchartModule } from 'ng-hetida-flowchart';

describe('WorkflowIODialogComponent', () => {
  let component: WorkflowIODialogComponent;
  let fixture: ComponentFixture<WorkflowIODialogComponent>;

  beforeEach(waitForAsync(() => {
    TestBed.configureTestingModule({
      imports: [
        FormsModule,
        ReactiveFormsModule,
        MaterialModule,
        NgHetidaFlowchartModule
      ],
      declarations: [WorkflowIODialogComponent, ErrorVisualDirective],
      providers: [
        { provide: MatDialogRef, useValue: {} },
        {
          provide: MAT_DIALOG_DATA,
          useValue: {
            workflowTransformation: {
              id: 'mockId',
              revision_group_id: 'mockGroupId',
              name: 'mock',
              description: 'mock description',
              category: 'EXAMPLES',
              version_tag: '0.0.1',
              released_timestamp: new Date().toISOString(),
              disabled_timestamp: new Date().toISOString(),
              state: RevisionState.DRAFT,
              type: TransformationType.WORKFLOW,
              documentation: null,
              content: {
                operators: [],
                links: [],
                inputs: [],
                outputs: [],
                constants: []
              },
              io_interface: {
                inputs: [
                  {
                    id: 'mockId0',
                    name: 'mockInput',
                    data_type: IOType.ANY
                  }
                ],
                outputs: [
                  {
                    id: 'mockId0',
                    name: 'mockInput',
                    data_type: IOType.ANY
                  }
                ]
              },
              test_wiring: {
                input_wirings: [],
                output_wirings: []
              }
            }
          }
        }
      ]
    }).compileComponents();
  }));

  beforeEach(() => {
    fixture = TestBed.createComponent(WorkflowIODialogComponent);
    component = fixture.componentInstance;
    fixture.detectChanges();
  });

  it('should create', () => {
    expect(component).toBeTruthy();
  });
});

describe('WorkflowIODialogComponent with ENUM inputs', () => {
  let component: WorkflowIODialogComponent;
  let fixture: ComponentFixture<WorkflowIODialogComponent>;

  const enumValues = ['sum', 'mean', 'max'];
  const operatorInput = (id: string, name: string) => ({
    id,
    name,
    data_type: IOType.ENUM,
    enum_values: enumValues,
    exposed: true,
    position: { x: 0, y: 0 }
  });
  const workflowInput = {
    operator_id: 'operatorId',
    operator_name: 'operator',
    position: { x: 0, y: 0 },
    data_type: IOType.ENUM
  };

  beforeEach(waitForAsync(() => {
    TestBed.configureTestingModule({
      imports: [
        FormsModule,
        ReactiveFormsModule,
        MaterialModule,
        NgHetidaFlowchartModule
      ],
      declarations: [WorkflowIODialogComponent, ErrorVisualDirective],
      providers: [
        { provide: MatDialogRef, useValue: {} },
        {
          provide: MAT_DIALOG_DATA,
          useValue: {
            editMode: true,
            workflowTransformation: {
              id: 'mockId',
              revision_group_id: 'mockGroupId',
              name: 'mock',
              description: 'mock description',
              category: 'EXAMPLES',
              version_tag: '0.0.1',
              released_timestamp: null,
              disabled_timestamp: null,
              state: RevisionState.DRAFT,
              type: TransformationType.WORKFLOW,
              documentation: null,
              content: {
                operators: [
                  {
                    id: 'operatorId',
                    name: 'operator',
                    inputs: [
                      operatorInput('connectorId0', 'method'),
                      operatorInput('connectorId1', 'mode')
                    ],
                    outputs: [],
                    position: { x: 0, y: 0 }
                  }
                ],
                links: [],
                inputs: [
                  {
                    ...workflowInput,
                    id: 'inputId',
                    name: 'wf_method',
                    connector_id: 'connectorId0',
                    connector_name: 'method',
                    type: 'OPTIONAL',
                    value: null
                  }
                ],
                outputs: [],
                constants: [
                  {
                    ...workflowInput,
                    id: 'constantId',
                    name: null,
                    connector_id: 'connectorId1',
                    connector_name: 'mode',
                    value: 'mean'
                  }
                ]
              },
              io_interface: { inputs: [], outputs: [] },
              test_wiring: { input_wirings: [], output_wirings: [] }
            }
          }
        }
      ]
    }).compileComponents();
  }));

  beforeEach(() => {
    fixture = TestBed.createComponent(WorkflowIODialogComponent);
    component = fixture.componentInstance;
    fixture.detectChanges();
  });

  it('should offer the allowed values of the operator inputs', () => {
    const [input, constant] = component.ioItemInputsArray.controls;
    expect(component._isEnum(input)).toBe(true);
    expect(component._enumValues(input)).toEqual(enumValues);
    expect(component._enumValues(constant)).toEqual(enumValues);
    expect(component._typeTitle(input)).toEqual('ENUM: sum, mean, max');
  });

  it('should accept the default value null of an optional ENUM input', () => {
    const input = component.ioItemInputsArray.at(0);
    expect(input.get('value').value).toBeNull();
    expect(component.valid).toBe(true);

    input.get('value').setValue('median');
    expect(input.get('value').errors).toEqual({ noEnumValue: true });
    input.get('value').setValue('max');
    expect(component.valid).toBe(true);
  });

  it('should show and select the default value null of an optional ENUM input', async () => {
    const input = component.ioItemInputsArray.at(0);
    await render();
    expect(selectedDefaultValue()).toEqual('null');

    input.get('value').setValue('max');
    fixture.detectChanges();
    expect(selectedDefaultValue()).toEqual('max');

    await selectDefaultValueOption('null');
    expect(input.get('value').value).toBeNull();
    expect(selectedDefaultValue()).toEqual('null');
  });

  // mat-select selects the option of its initial value asynchronously
  const render = async () => {
    fixture.detectChanges();
    await fixture.whenStable();
    fixture.detectChanges();
  };

  const defaultValueSelect = (): HTMLElement =>
    (fixture.nativeElement as HTMLElement).querySelector(
      'mat-select[data-testid$="-optional-input-default-value-workflow-io-dialog"]'
    );

  const selectedDefaultValue = (): string =>
    defaultValueSelect()
      .querySelector('.mat-mdc-select-value-text')
      ?.textContent.trim() ?? '';

  const selectDefaultValueOption = async (optionText: string) => {
    defaultValueSelect()
      .querySelector<HTMLElement>('.mat-mdc-select-trigger')
      .click();
    fixture.detectChanges();
    await fixture.whenStable();
    Array.from(document.querySelectorAll<HTMLElement>('mat-option'))
      .find(option => option.textContent.trim() === optionText)
      .click();
    fixture.detectChanges();
  };

  it('should only accept allowed values as constants', () => {
    const constant = component.ioItemInputsArray.at(1);
    expect(constant.get('constant').value).toEqual('mean');
    expect(component.valid).toBe(true);

    constant.get('constant').setValue('median');
    expect(constant.get('constant').errors).toEqual({ noEnumValue: true });
  });
});
