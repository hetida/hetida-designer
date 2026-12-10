import { AbstractControl, ValidationErrors, ValidatorFn } from '@angular/forms';

/**
 * Whether a value is valid for an input of type ENUM with the given allowed values
 *
 * For optional inputs (nullable), null, undefined and 'null' (which is parsed as None)
 * are valid as well.
 */
export function isValidEnumValue(
  value: string | null | undefined,
  enumValues: string[] | null | undefined,
  nullable: boolean
): boolean {
  if (value === null || value === undefined || value === 'null') {
    return nullable;
  }
  return (enumValues ?? []).includes(value);
}

/**
 * Validates the list of allowed values of an input of type ENUM
 *
 * They must not be empty and must not contain 'null', since for optional inputs
 * it is interpreted as None. isEnum allows to skip validation if the input is
 * currently not of type ENUM.
 */
export function EnumValuesValidator(isEnum: () => boolean): ValidatorFn {
  return (control: AbstractControl): ValidationErrors | null => {
    if (!isEnum()) {
      return null;
    }
    const enumValues: string[] = control.value ?? [];
    if (enumValues.length === 0) {
      return { noEnumValues: true };
    }
    if (enumValues.includes('null')) {
      return { nullEnumValue: true };
    }
    return null;
  };
}

/**
 * Validates that the value of a control is one of the allowed values of an ENUM input
 *
 * The allowed values are obtained when validating, so that the validator can be used
 * while they are edited. If they are undefined, the input is not of type ENUM and
 * every value is valid. applies allows to skip validation, e.g. of the default value
 * of a required input, which is not used.
 */
export function EnumValueValidator(
  enumValues: () => string[] | null | undefined,
  nullable: boolean,
  applies: (control: AbstractControl) => boolean = () => true
): ValidatorFn {
  return (control: AbstractControl): ValidationErrors | null => {
    const currentEnumValues = enumValues();
    if (
      currentEnumValues === null ||
      currentEnumValues === undefined ||
      !applies(control)
    ) {
      return null;
    }
    return isValidEnumValue(control.value, currentEnumValues, nullable)
      ? null
      : { noEnumValue: true };
  };
}
