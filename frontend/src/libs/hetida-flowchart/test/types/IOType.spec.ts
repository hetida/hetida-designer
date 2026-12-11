import { IOType, linkDataTypesCompatible } from '../../Types';

describe('linkDataTypesCompatible', () => {
  it('allows links between the same data types', () => {
    expect(linkDataTypesCompatible(IOType.SERIES, IOType.SERIES)).toBe(true);
    expect(linkDataTypesCompatible(IOType.ENUM, IOType.ENUM)).toBe(true);
  });

  it('allows links from and to ANY', () => {
    expect(linkDataTypesCompatible(IOType.ANY, IOType.ENUM)).toBe(true);
    expect(linkDataTypesCompatible(IOType.FLOAT, IOType.ANY)).toBe(true);
  });

  it('allows links from STRING outputs to ENUM inputs, but not vice versa', () => {
    expect(linkDataTypesCompatible(IOType.STRING, IOType.ENUM)).toBe(true);
    expect(linkDataTypesCompatible(IOType.ENUM, IOType.STRING)).toBe(false);
  });

  it('refuses links between other different data types', () => {
    expect(linkDataTypesCompatible(IOType.FLOAT, IOType.ENUM)).toBe(false);
    expect(linkDataTypesCompatible(IOType.INT, IOType.STRING)).toBe(false);
  });
});
