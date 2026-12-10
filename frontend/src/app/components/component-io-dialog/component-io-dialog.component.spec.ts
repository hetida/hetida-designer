import { ComponentFixture, TestBed, waitForAsync } from '@angular/core/testing';
import { FormsModule, ReactiveFormsModule } from '@angular/forms';
import { MAT_DIALOG_DATA, MatDialogRef } from '@angular/material/dialog';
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
