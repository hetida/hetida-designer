/**
 * Describes the types of input or output we can handle
 */
export enum IOType {
  ANY = 'ANY',
  INT = 'INT',
  STRING = 'STRING',
  BOOLEAN = 'BOOLEAN',
  FLOAT = 'FLOAT',
  DATAFRAME = 'DATAFRAME',
  SERIES = 'SERIES',
  PLOTLYJSON = 'PLOTLYJSON',
  MULTITSFRAME = 'MULTITSFRAME',
  SINGLETSFRAME = 'SINGLETSFRAME',
  /**
   * A string from a fixed list of allowed values (enum_values of the input).
   * Only available for inputs.
   */
  ENUM = 'ENUM'
}

/**
 * Whether a link may connect a connector of the start data type to one of the end data type
 *
 * The data types must be the same, except if at least one of them is ANY. Additionally,
 * STRING outputs may be linked to ENUM inputs. Whether the actual value is one of the
 * allowed values of the ENUM input is checked during execution.
 */
export function linkDataTypesCompatible(
  startDataType: IOType,
  endDataType: IOType
): boolean {
  return (
    startDataType === endDataType ||
    startDataType === IOType.ANY ||
    endDataType === IOType.ANY ||
    (startDataType === IOType.STRING && endDataType === IOType.ENUM)
  );
}
