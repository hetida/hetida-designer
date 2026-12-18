import { CdkDragDrop } from '@angular/cdk/drag-drop';
import { ComponentFixture, TestBed, waitForAsync } from '@angular/core/testing';
import { FormsModule, ReactiveFormsModule } from '@angular/forms';
import { MAT_DIALOG_DATA, MatDialogRef } from '@angular/material/dialog';
import { MatChipInputEvent } from '@angular/material/chips';
import { IOType } from 'hetida-flowchart';
import { NgHetidaFlowchartModule } from 'ng-hetida-flowchart';
import { BasicTestModule } from 'src/app/basic-test.module';
import { ErrorVisualDirective } from 'src/app/directives/error-visual.directive';
import { RevisionState } from 'src/app/enums/revision-state';
import { TransformationType } from 'src/app/enums/transformation-type';
import { ComponentIODialogComponent } from './component-io-dialog.component';

describe('ComponentIODialogComponent', () => {
  let component: ComponentIODialogComponent;
  let fixture: ComponentFixture<ComponentIODialogComponent>;

  beforeEach(waitForAsync(() => {
    TestBed.configureTestingModule({
      imports: [
        BasicTestModule,
        FormsModule,
        ReactiveFormsModule,
        NgHetidaFlowchartModule
      ],
      declarations: [ComponentIODialogComponent, ErrorVisualDirective],
      providers: [
        { provide: MatDialogRef, useValue: {} },
        {
          provide: MAT_DIALOG_DATA,
          useValue: {
            componentTransformation: {
              id: 'mockId0',
              revision_group_id: 'mockGroupId',
              name: 'mock',
              description: 'mock description',
              category: 'EXAMPLES',
              version_tag: '0.0.1',
              released_timestamp: new Date().toISOString(),
              disabled_timestamp: new Date().toISOString(),
              state: RevisionState.DRAFT,
              type: TransformationType.COMPONENT,
              documentation: null,
              content: 'python code',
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
            },
            editMode: true
          }
        }
      ]
    }).compileComponents();
  }));

  beforeEach(() => {
    fixture = TestBed.createComponent(ComponentIODialogComponent);
    component = fixture.componentInstance;
    fixture.detectChanges();
  });

  it('should create', () => {
    expect(component).toBeTruthy();
  });

  it('should move inputs and outputs and keep the io interface in their order', () => {
    const drop = (previousIndex: number, currentIndex: number) =>
      ({ previousIndex, currentIndex }) as CdkDragDrop<unknown>;
    const { io_interface: ioInterface } = component.componentTransformation;
    const inputNames = () => ({
      rows: component._ioItemInputsFormArray.controls.map(
        ioItem => ioItem.get('name').value
      ),
      ioInterface: ioInterface.inputs.map(io => io.name)
    });
    const outputNames = () => ({
      rows: component._ioItemOutputsFormArray.controls.map(
        ioItem => ioItem.get('name').value
      ),
      ioInterface: ioInterface.outputs.map(io => io.name)
    });
    const inBoth = (names: string[]) => ({ rows: names, ioInterface: names });

    component._inputAdd();
    component._inputAdd();
    component._outputAdd();
    component._moveInput(drop(2, 0));
    component._moveOutput(drop(0, 1));
    expect(inputNames()).toEqual(
      inBoth(['new_input_2', 'mockInput', 'new_input_1'])
    );
    expect(outputNames()).toEqual(inBoth(['new_output_1', 'mockInput']));

    // a moved input keeps its control, adding an input keeps the order
    const movedInput = component._ioItemInputsFormArray.at(1);
    component._moveInput(drop(1, 2));
    expect(component._ioItemInputsFormArray.at(2)).toBe(movedInput);
    component._inputAdd();
    expect(inputNames()).toEqual(
      inBoth(['new_input_2', 'new_input_1', 'mockInput', 'new_input_3'])
    );

    // the preview shows the new order
    expect(
      component._preview.components[0].inputs.map(input => input.name)
    ).toEqual(['new_input_2', 'new_input_1', 'mockInput', 'new_input_3']);
  });

  it('should only offer to move inputs and outputs in edit mode', () => {
    const element = fixture.nativeElement as HTMLElement;
    const dragHandles = () =>
      element.querySelectorAll(
        '[data-testid$="-move-input-component-io-dialog"], [data-testid$="-move-output-component-io-dialog"]'
      );
    expect(dragHandles().length).toBe(2);

    component.data.editMode = false;
    fixture.detectChanges();
    expect(dragHandles().length).toBe(0);
  });

  it('should offer ENUM only for inputs', () => {
    expect(component._ioTypes).toContain(IOType.ENUM);
    expect(component._outputIoTypes).not.toContain(IOType.ENUM);
  });

  it('should require allowed values for ENUM inputs and keep them in the io', () => {
    const input = component.componentTransformation.io_interface.inputs[0];
    const ioItem = component._ioItemInputsFormArray.at(0);

    ioItem.get('data_type').setValue(IOType.ENUM);
    expect(component._ioItemForm.valid).toBe(false);
    expect(ioItem.get('enum_values').errors).toEqual({ noEnumValues: true });

    ioItem.get('enum_values').setValue(['sum', 'mean']);
    expect(component._ioItemForm.valid).toBe(true);
    expect(input.enum_values).toEqual(['sum', 'mean']);

    ioItem.get('type').setValue('OPTIONAL');
    ioItem.get('value').setValue('max');
    expect(ioItem.get('value').errors).toEqual({ noEnumValue: true });
    ioItem.get('value').setValue('mean');
    expect(component._ioItemForm.valid).toBe(true);

    // a removed default value is reset
    component._removeEnumValue('mean', ioItem);
    expect(input.enum_values).toEqual(['sum']);
    expect(ioItem.get('value').value).toBeNull();

    // other data types have no allowed values
    ioItem.get('data_type').setValue(IOType.STRING);
    expect(input.enum_values).toBeUndefined();
    expect(component._ioItemForm.valid).toBe(true);
  });

  it('should show and select the default value null of an optional ENUM input', async () => {
    const ioItem = component._ioItemInputsFormArray.at(0);
    ioItem.get('data_type').setValue(IOType.ENUM);
    ioItem.get('enum_values').setValue(['sum', 'mean']);
    ioItem.get('type').setValue('OPTIONAL');
    await render();
    expect(ioItem.get('value').value).toBeNull();
    expect(selectedDefaultValue()).toEqual('null');

    ioItem.get('value').setValue('mean');
    fixture.detectChanges();
    expect(selectedDefaultValue()).toEqual('mean');

    await selectDefaultValueOption('null');
    expect(ioItem.get('value').value).toBeNull();
    expect(selectedDefaultValue()).toEqual('null');
  });

  it('should not add null or a value twice as allowed value and say why', () => {
    const ioItem = component._ioItemInputsFormArray.at(0);
    ioItem.get('data_type').setValue(IOType.ENUM);
    ioItem.get('enum_values').setValue(['sum']);
    fixture.detectChanges();

    const enter = (value: string) => {
      const clearInput = jasmine.createSpy('clear');
      component._addEnumValue(
        {
          value,
          chipInput: { clear: clearInput }
        } as unknown as MatChipInputEvent,
        ioItem
      );
      fixture.detectChanges();
      return clearInput;
    };
    const rejection = (): string =>
      (fixture.nativeElement as HTMLElement)
        .querySelector(
          '[data-testid$="-enum-value-rejection-component-io-dialog"]'
        )
        ?.textContent.trim() ?? '';

    // the rejected value stays in the input to be corrected
    let clear = enter('null');
    expect(ioItem.get('enum_values').value).toEqual(['sum']);
    expect(clear).not.toHaveBeenCalled();
    expect(rejection()).toEqual(
      '"null" stands for None and cannot be an allowed value'
    );

    clear = enter(' sum ');
    expect(ioItem.get('enum_values').value).toEqual(['sum']);
    expect(clear).not.toHaveBeenCalled();
    expect(rejection()).toEqual('"sum" is already an allowed value');

    // the reason stays until the value is edited or a value is added
    enter('');
    expect(rejection()).toEqual('"sum" is already an allowed value');
    component._clearEnumValueRejection(ioItem);
    fixture.detectChanges();
    expect(rejection()).toEqual('');

    enter('null');
    clear = enter(' mean ');
    expect(ioItem.get('enum_values').value).toEqual(['sum', 'mean']);
    expect(clear).toHaveBeenCalled();
    expect(rejection()).toEqual('');
  });

  // mat-select selects the option of its initial value asynchronously
  const render = async () => {
    fixture.detectChanges();
    await fixture.whenStable();
    fixture.detectChanges();
  };

  const defaultValueSelect = (): HTMLElement =>
    (fixture.nativeElement as HTMLElement).querySelector(
      'mat-select[data-testid$="-optional-input-default-value-component-io-dialog"]'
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
});

describe('ComponentIODialogComponent with ENUM inputs as loaded from the backend', () => {
  let component: ComponentIODialogComponent;
  let fixture: ComponentFixture<ComponentIODialogComponent>;

  // the backend omits values which are None, so a default value None has no value key
  const enumInput = (name: string, type: string, extra: object = {}) => ({
    id: `${name}Id`,
    name,
    data_type: IOType.ENUM,
    enum_values: ['sum', 'mean'],
    type,
    ...extra
  });

  beforeEach(waitForAsync(() => {
    TestBed.configureTestingModule({
      imports: [
        BasicTestModule,
        FormsModule,
        ReactiveFormsModule,
        NgHetidaFlowchartModule
      ],
      declarations: [ComponentIODialogComponent, ErrorVisualDirective],
      providers: [
        { provide: MatDialogRef, useValue: {} },
        {
          provide: MAT_DIALOG_DATA,
          useValue: {
            componentTransformation: {
              id: 'mockId0',
              revision_group_id: 'mockGroupId',
              name: 'mock',
              description: 'mock description',
              category: 'EXAMPLES',
              version_tag: '0.0.1',
              state: RevisionState.DRAFT,
              type: TransformationType.COMPONENT,
              documentation: null,
              content: 'python code',
              io_interface: {
                inputs: [
                  enumInput('method', 'OPTIONAL'),
                  enumInput('mode', 'REQUIRED'),
                  // "null" is parsed as None as well
                  enumInput('kind', 'OPTIONAL', { value: 'null' })
                ],
                outputs: [
                  { id: 'resultId', name: 'result', data_type: IOType.ANY }
                ]
              },
              test_wiring: { input_wirings: [], output_wirings: [] }
            },
            editMode: true
          }
        }
      ]
    }).compileComponents();
  }));

  beforeEach(() => {
    fixture = TestBed.createComponent(ComponentIODialogComponent);
    component = fixture.componentInstance;
    fixture.detectChanges();
  });

  // mat-select selects the option of its initial value asynchronously
  const render = async () => {
    fixture.detectChanges();
    await fixture.whenStable();
    fixture.detectChanges();
  };

  const selectedDefaultValue = (inputName: string): string =>
    (fixture.nativeElement as HTMLElement)
      .querySelector(
        `mat-select[data-testid="${inputName}-optional-input-default-value-component-io-dialog"]`
      )
      .querySelector('.mat-mdc-select-value-text')
      ?.textContent.trim() ?? '';

  it('should show the default value null of optional ENUM inputs', async () => {
    await render();
    expect(selectedDefaultValue('method')).toEqual('null');
    expect(selectedDefaultValue('kind')).toEqual('null');
    expect(component._ioItemForm.valid).toBe(true);
  });

  it('should show the default value null when an ENUM input becomes optional', async () => {
    component._ioItemInputsFormArray.at(1).get('type').setValue('OPTIONAL');
    await render();
    expect(selectedDefaultValue('mode')).toEqual('null');
  });
});
