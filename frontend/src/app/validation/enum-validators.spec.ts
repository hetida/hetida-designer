import { FormControl } from '@angular/forms';
import {
  EnumValuesValidator,
  EnumValueValidator,
  isValidEnumValue
} from './enum-validators';

describe('EnumValidators', () => {
  const enumValues = ['sum', 'mean'];

  it('isValidEnumValue accepts allowed values only', () => {
    expect(isValidEnumValue('mean', enumValues, false)).toBe(true);
    expect(isValidEnumValue('max', enumValues, false)).toBe(false);
    expect(isValidEnumValue(null, enumValues, false)).toBe(false);
    expect(isValidEnumValue('null', enumValues, false)).toBe(false);
  });

  it('isValidEnumValue accepts null and "null" if nullable', () => {
    expect(isValidEnumValue(null, enumValues, true)).toBe(true);
    expect(isValidEnumValue(undefined, enumValues, true)).toBe(true);
    expect(isValidEnumValue('null', enumValues, true)).toBe(true);
    expect(isValidEnumValue('max', enumValues, true)).toBe(false);
  });

  it('EnumValuesValidator requires at least one allowed value for ENUM', () => {
    expect(
      new FormControl(
        [],
        EnumValuesValidator(() => true)
      ).errors
    ).toEqual({ noEnumValues: true });
    expect(
      new FormControl(
        [],
        EnumValuesValidator(() => false)
      ).valid
    ).toBe(true);
    expect(
      new FormControl(
        ['sum'],
        EnumValuesValidator(() => true)
      ).valid
    ).toBe(true);
  });

  it('EnumValuesValidator rejects null as allowed value', () => {
    expect(
      new FormControl(
        ['sum', 'null'],
        EnumValuesValidator(() => true)
      ).errors
    ).toEqual({ nullEnumValue: true });
  });

  it('EnumValueValidator validates against the current allowed values', () => {
    let currentEnumValues: string[] | null = enumValues;
    const control = new FormControl(
      'max',
      EnumValueValidator(() => currentEnumValues, false)
    );
    expect(control.errors).toEqual({ noEnumValue: true });

    currentEnumValues = [...enumValues, 'max'];
    control.updateValueAndValidity();
    expect(control.valid).toBe(true);

    // not an ENUM input
    currentEnumValues = null;
    control.setValue('anything');
    expect(control.valid).toBe(true);
  });

  it('EnumValueValidator can be skipped', () => {
    const control = new FormControl(
      'max',
      EnumValueValidator(
        () => enumValues,
        true,
        () => false
      )
    );
    expect(control.valid).toBe(true);
  });
});
