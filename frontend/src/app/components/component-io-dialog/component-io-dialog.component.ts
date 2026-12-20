import { CdkDragDrop, moveItemInArray } from '@angular/cdk/drag-drop';
import { ENTER } from '@angular/cdk/keycodes';
import { AfterViewInit, Component, Inject } from '@angular/core';
import {
  AbstractControl,
  FormArray,
  FormBuilder,
  FormControl,
  FormGroup,
  Validators
} from '@angular/forms';
import { MatChipInputEvent } from '@angular/material/chips';
import { MAT_DIALOG_DATA, MatDialogRef } from '@angular/material/dialog';
import {
  createReadOnlyConfig,
  FlowchartConfiguration,
  IOTypeOption,
  SVGManipulatorConfiguration
} from 'hetida-flowchart';
import { IOType } from 'hetida-flowchart/types/IOType';
import { FlowchartConverterService } from 'src/app/service/type-converter/flowchart-converter.service';
import { PythonIdentifierValidator } from 'src/app/validation/python-identifier-validator';
import { PythonKeywordBlacklistValidator } from 'src/app/validation/python-keyword-validator';
import { UniqueValueValidator } from 'src/app/validation/unique-value-validator';
import {
  EnumValuesValidator,
  EnumValueValidator,
  isValidEnumValue
} from 'src/app/validation/enum-validators';
import { v4 as UUID } from 'uuid';
import { ComponentTransformation } from '../../model/transformation';
import { IO } from 'hd-wiring';

export interface ComponentIoDialogData {
  componentTransformation: ComponentTransformation;
  editMode: boolean;
  actionOk: string;
  actionCancel: string;
}

/**
 * Why a value entered as allowed value of an ENUM input cannot be added, null if it can
 */
function enumValueRejection(
  value: string,
  enumValues: string[]
): string | null {
  if (value === 'null') {
    return '"null" stands for None and cannot be an allowed value';
  }
  if (enumValues.includes(value)) {
    return `"${value}" is already an allowed value`;
  }
  return null;
}

/**
 * The value the default value control of an input starts with
 *
 * The backend omits a default value None, and for ENUM inputs "null" is None as well. Both
 * are shown as the option null of the selection, whose value is null.
 */
function initialDefaultValue(io: IO): string | null {
  if (io.value === undefined) {
    return null;
  }
  return io.data_type === IOType.ENUM && io.value === 'null' ? null : io.value;
}

@Component({
  selector: 'hd-component-new-revision-modal',
  templateUrl: 'component-io-dialog.component.html',
  styleUrls: ['component-io-dialog.component.scss'],
  standalone: false
})
export class ComponentIODialogComponent implements AfterViewInit {
  componentTransformation: ComponentTransformation;

  _preview: FlowchartConfiguration = {
    id: '',
    components: [],
    io: [],
    links: []
  };

  _svgConfiguration: SVGManipulatorConfiguration;

  readonly _ioTypes = Object.keys(IOType);
  // ENUM is only available for inputs
  readonly _outputIoTypes: IOType[] = Object.values(IOType).filter(
    ioType => ioType !== IOType.ENUM
  );
  readonly _ioTypeOptions = Object.keys(IOTypeOption);
  // values may contain commas, so only enter separates them
  readonly _enumValueSeparatorKeyCodes = [ENTER] as const;

  // why values entered as allowed values were not added, by input form group
  private readonly _enumValueRejections = new WeakMap<
    AbstractControl,
    string
  >();

  _ioItemForm: FormGroup;

  get _ioItemInputsFormArray(): FormArray {
    return this._ioItemForm.get('inputs') as FormArray;
  }

  get _ioItemOutputsFormArray(): FormArray {
    return this._ioItemForm.get('outputs') as FormArray;
  }

  constructor(
    public dialogRef: MatDialogRef<ComponentIODialogComponent>,
    @Inject(MAT_DIALOG_DATA) public data: ComponentIoDialogData,
    // @ts-ignore
    private readonly _flowchartConverter: FlowchartConverterService,
    private readonly _formBuilder: FormBuilder
  ) {
    this.componentTransformation = this.data.componentTransformation;

    this._svgConfiguration = createReadOnlyConfig(
      new SVGManipulatorConfiguration()
    );
    this._svgConfiguration.allowPanning = false;
    this._svgConfiguration.allowZooming = false;
    this._svgConfiguration.showContextMenu = false;

    this._setupFormControl();
  }

  ngAfterViewInit(): void {
    this._createPreview();
  }

  private _setupFormControl(): void {
    const inputIOControls =
      this.componentTransformation.io_interface.inputs.map(
        this._createIOItemControl.bind(this)
      );
    const outputIOControls =
      this.componentTransformation.io_interface.outputs.map(
        this._createIOItemControl.bind(this)
      );

    this._ioItemForm = this._formBuilder.group({
      inputs: this._formBuilder.array(inputIOControls, {
        validators: UniqueValueValidator('name')
      }),
      outputs: this._formBuilder.array(outputIOControls, {
        validators: UniqueValueValidator('name')
      })
    });
  }

  private _createIOItemControl(input: IO): FormGroup {
    const ioItemControl = this._formBuilder.group({
      name: this._createNameControl(input),
      data_type: this._createDataTypeControl(input),
      type: this._createTypeControl(input),
      enum_values: this._createEnumValuesControl(input),
      value: this._createValueControl(input),
      id: this._formBuilder.control({ value: input.id, disabled: true })
    });

    ioItemControl
      .get('data_type')
      .valueChanges.subscribe((dataType: IOType) =>
        this._dataTypeChanged(dataType, input, ioItemControl)
      );
    // whether the default value is validated depends on the input type
    ioItemControl
      .get('type')
      .valueChanges.subscribe(() =>
        ioItemControl.get('value').updateValueAndValidity()
      );
    ioItemControl.get('enum_values').valueChanges.subscribe(() => {
      // a default value which was removed from the allowed values is reset
      const valueControl = ioItemControl.get('value');
      if (
        input.data_type === IOType.ENUM &&
        !isValidEnumValue(valueControl.value, input.enum_values, true)
      ) {
        valueControl.setValue(null);
      }
      valueControl.updateValueAndValidity();
    });

    return ioItemControl;
  }

  /**
   * Keeps the allowed values and the default value consistent with the data type
   */
  private _dataTypeChanged(
    dataType: IOType,
    io: IO,
    ioItemControl: FormGroup
  ): void {
    const enumValuesControl = ioItemControl.get('enum_values');
    if (dataType === IOType.ENUM) {
      // a default value of another data type is no allowed value
      ioItemControl.get('value').setValue(null);
      enumValuesControl.setValue(io.enum_values ?? []);
    } else {
      enumValuesControl.setValue([]);
    }
    enumValuesControl.updateValueAndValidity();
    ioItemControl.get('value').updateValueAndValidity();
  }

  _isEnum(ioItem: AbstractControl): boolean {
    return ioItem.get('data_type').value === IOType.ENUM;
  }

  _enumValues(ioItem: AbstractControl): string[] {
    return ioItem.get('enum_values').value ?? [];
  }

  _addEnumValue(event: MatChipInputEvent, ioItem: AbstractControl): void {
    const value = (event.value ?? '').trim();
    const enumValues = this._enumValues(ioItem);
    if (value === '') {
      event.chipInput.clear();
      return;
    }
    const rejection = enumValueRejection(value, enumValues);
    if (rejection !== null) {
      // the value stays in the input to be corrected
      this._enumValueRejections.set(ioItem, rejection);
      return;
    }
    this._enumValueRejections.delete(ioItem);
    ioItem.get('enum_values').setValue([...enumValues, value]);
    event.chipInput.clear();
  }

  /**
   * Removes the reason why an entered value was not added once the value is edited
   *
   * Not already when leaving the input, since removing the reason moves the fields below,
   * e.g. while clicking into one of them.
   */
  _clearEnumValueRejection(ioItem: AbstractControl): void {
    this._enumValueRejections.delete(ioItem);
  }

  /**
   * Why the value last entered as allowed value of an input was not added, if it was not
   */
  _enumValueRejection(ioItem: AbstractControl): string | null {
    return this._enumValueRejections.get(ioItem) ?? null;
  }

  _removeEnumValue(value: string, ioItem: AbstractControl): void {
    ioItem
      .get('enum_values')
      .setValue(
        this._enumValues(ioItem).filter(enumValue => enumValue !== value)
      );
  }

  _removeInput(index: number, ioId: string) {
    this._ioItemInputsFormArray.removeAt(index);
    this.componentTransformation.io_interface.inputs =
      this.componentTransformation.io_interface.inputs.filter(
        ioItem => ioItem.id !== ioId
      );
    this._createPreview();
  }

  _removeOutput(index: number, ioId: string) {
    this._ioItemOutputsFormArray.removeAt(index);
    this.componentTransformation.io_interface.outputs =
      this.componentTransformation.io_interface.outputs.filter(
        ioItem => ioItem.id !== ioId
      );
    this._createPreview();
  }

  _moveInput(event: CdkDragDrop<unknown>): void {
    this._moveIOItem(
      this._ioItemInputsFormArray,
      this.componentTransformation.io_interface.inputs,
      event
    );
  }

  _moveOutput(event: CdkDragDrop<unknown>): void {
    this._moveIOItem(
      this._ioItemOutputsFormArray,
      this.componentTransformation.io_interface.outputs,
      event
    );
  }

  /**
   * Moves an input or output to the position it was dropped at
   *
   * The controls and the ios are kept in the same order, since adding an input or output
   * creates the controls from the ios again.
   */
  private _moveIOItem(
    ioItemsFormArray: FormArray,
    ios: IO[],
    { previousIndex, currentIndex }: CdkDragDrop<unknown>
  ): void {
    if (previousIndex === currentIndex) {
      return;
    }
    const ioItemControl = ioItemsFormArray.at(previousIndex);
    ioItemsFormArray.removeAt(previousIndex, { emitEvent: false });
    ioItemsFormArray.insert(currentIndex, ioItemControl);
    moveItemInArray(ios, previousIndex, currentIndex);
    this._createPreview();
  }

  _inputAdd(): void {
    const io: IO = {
      id: UUID().toString(),
      name: this._computeNextAvailableName(
        'new_input',
        this.componentTransformation.io_interface.inputs
      ),
      data_type: IOType.ANY,
      type: IOTypeOption.REQUIRED,
      value: null,
      exposed: false
    };
    this.componentTransformation.io_interface.inputs.push(io);
    this._createPreview();
    this._setupFormControl();
  }

  _outputAdd(): void {
    const io: IO = {
      id: UUID().toString(),
      name: this._computeNextAvailableName(
        'new_output',
        this.componentTransformation.io_interface.outputs
      ),
      data_type: IOType.ANY,
      type: IOTypeOption.REQUIRED,
      value: ''
    };
    this.componentTransformation.io_interface.outputs.push(io);
    this._createPreview();
    this._setupFormControl();
  }

  _onOk(): void {
    if (this.data.editMode === false) {
      this.dialogRef.close();
    } else {
      this.dialogRef.close(this.componentTransformation);
    }
  }

  _onCancel(): void {
    this.dialogRef.close();
  }

  _isDefaultParameter(ioItem: AbstractControl): boolean {
    return ioItem.get('type').value === IOTypeOption.OPTIONAL;
  }

  _ioTypeOptionChanged(event: IOTypeOption, ioItem: AbstractControl) {
    if (event === IOTypeOption.REQUIRED) {
      ioItem.patchValue({
        value: null
      });
    }
  }

  private _createPreview(): void {
    if (this.componentTransformation === undefined) {
      return;
    }
    this._preview = this._flowchartConverter.convertComponentToFlowchart(
      this.componentTransformation
    );
  }

  private _computeNextAvailableName(prefix: string, list: IO[]) {
    if (list === undefined) {
      return `${prefix}_1`;
    }

    let count = 1;
    while (list.find(io => io.name === `${prefix}_${count}`) !== undefined) {
      count++;
    }
    return `${prefix}_${count}`;
  }

  private _createNameControl(io: IO) {
    const control = this._formBuilder.control(
      {
        value: io.name,
        disabled: !this.data.editMode
      },
      [
        Validators.required,
        Validators.maxLength(60),
        PythonIdentifierValidator(false),
        PythonKeywordBlacklistValidator()
      ]
    );
    control.valueChanges.subscribe(changes => {
      io.name = changes;
      this._createPreview();
    });
    return control;
  }

  private _createDataTypeControl(io: IO) {
    const control = this._formBuilder.control(
      {
        value: io.data_type,
        disabled: !this.data.editMode
      },
      [Validators.required]
    );
    control.valueChanges.subscribe(changes => {
      io.data_type = changes;
      this._createPreview();
    });
    return control;
  }

  private _createTypeControl(io: IO) {
    const control = this._formBuilder.control({
      value: io.type ?? IOTypeOption.REQUIRED,
      disabled: !this.data.editMode
    });
    control.valueChanges.subscribe(changes => {
      io.type = changes;
      this._createPreview();
    });
    return control;
  }

  private _createEnumValuesControl(io: IO): FormControl {
    const control = this._formBuilder.control(
      {
        value: io.enum_values ?? [],
        disabled: !this.data.editMode
      },
      [EnumValuesValidator(() => io.data_type === IOType.ENUM)]
    );
    control.valueChanges.subscribe((enumValues: string[]) => {
      // allowed values are only set for ENUM inputs
      if (io.data_type === IOType.ENUM) {
        io.enum_values = [...(enumValues ?? [])];
      } else {
        delete io.enum_values;
      }
    });
    return control;
  }

  private _createValueControl(io: IO) {
    const control = this._formBuilder.control(
      {
        value: initialDefaultValue(io),
        disabled: !this.data.editMode
      },
      [
        // only optional inputs have a default value
        EnumValueValidator(
          () => (io.data_type === IOType.ENUM ? (io.enum_values ?? []) : null),
          true,
          () => io.type === IOTypeOption.OPTIONAL
        )
      ]
    );
    control.valueChanges.subscribe(changes => {
      io.value = changes;
      this._createPreview();
    });
    return control;
  }
}
