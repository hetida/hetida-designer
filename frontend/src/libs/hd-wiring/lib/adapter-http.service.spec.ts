import { IOType } from 'hetida-flowchart';
import {
  AdapterDataType,
  AdapterHttpService,
  PrimitiveDataType
} from './adapter-http.service';

// Which sources and sinks the wiring dialog offers for an input or output of a data type.
describe('AdapterHttpService type matching', () => {
  describe('getIOTypeFromAdapterType', () => {
    for (const [adapterType, ioType] of [
      [AdapterDataType.METADATA_ANY, IOType.ANY],
      [AdapterDataType.METADATA_BOOL, IOType.BOOLEAN],
      [AdapterDataType.METADATA_FLOAT, IOType.FLOAT],
      [AdapterDataType.METADATA_INT, IOType.INT],
      [AdapterDataType.METADATA_STRING, IOType.STRING],
      [AdapterDataType.TIME_SERIES_FLOAT, IOType.SERIES],
      [AdapterDataType.SERIES_INT, IOType.SERIES],
      [AdapterDataType.DATA_FRAME, IOType.DATAFRAME],
      [AdapterDataType.MULTITSFRAME, IOType.MULTITSFRAME],
      [AdapterDataType.SINGLETSFRAME, IOType.SINGLETSFRAME],
      // data types of metadata offered via the metadata menu of a thing node, source or sink
      [PrimitiveDataType.ANY, IOType.ANY],
      [PrimitiveDataType.FLOAT, IOType.FLOAT]
    ] as [AdapterDataType | PrimitiveDataType, IOType][]) {
      it(`should map ${adapterType} to ${ioType}`, () => {
        expect(AdapterHttpService.getIOTypeFromAdapterType(adapterType)).toBe(
          ioType
        );
      });
    }
  });

  describe('isIncompatibleWithIoType', () => {
    it('should offer metadata(any) only to ANY inputs and outputs', () => {
      for (const ioType of Object.values(IOType)) {
        expect(
          AdapterHttpService.isIncompatibleWithIoType(
            AdapterDataType.METADATA_ANY,
            ioType
          )
        )
          .withContext(ioType)
          .toBe(ioType !== IOType.ANY);
      }
    });

    it('should offer only metadata(any) to an ANY input', () => {
      for (const adapterType of [
        AdapterDataType.METADATA_BOOL,
        AdapterDataType.METADATA_FLOAT,
        AdapterDataType.METADATA_INT,
        AdapterDataType.METADATA_STRING,
        AdapterDataType.TIME_SERIES_FLOAT
      ]) {
        expect(
          AdapterHttpService.isIncompatibleWithIoType(adapterType, IOType.ANY)
        )
          .withContext(adapterType)
          .toBeTrue();
      }
    });

    it('should not convert between numeric types', () => {
      expect(
        AdapterHttpService.isIncompatibleWithIoType(
          AdapterDataType.METADATA_INT,
          IOType.FLOAT
        )
      ).toBeTrue();
      expect(
        AdapterHttpService.isIncompatibleWithIoType(
          AdapterDataType.METADATA_FLOAT,
          IOType.INT
        )
      ).toBeTrue();
      expect(
        AdapterHttpService.isIncompatibleWithIoType(
          AdapterDataType.METADATA_FLOAT,
          IOType.FLOAT
        )
      ).toBeFalse();
    });

    it('should offer metadata(string) to STRING and ENUM inputs', () => {
      for (const ioType of [IOType.STRING, IOType.ENUM]) {
        expect(
          AdapterHttpService.isIncompatibleWithIoType(
            AdapterDataType.METADATA_STRING,
            ioType
          )
        )
          .withContext(ioType)
          .toBeFalse();
      }
    });
  });

  describe('filterNodesByIoType', () => {
    const nodes: { name: string; type?: AdapterDataType }[] = [
      { name: 'thing node' },
      { name: 'any', type: AdapterDataType.METADATA_ANY },
      { name: 'string', type: AdapterDataType.METADATA_STRING },
      { name: 'float', type: AdapterDataType.METADATA_FLOAT },
      { name: 'series', type: AdapterDataType.TIME_SERIES_FLOAT }
    ];
    const filteredNames = (ioType?: IOType) =>
      AdapterHttpService.filterNodesByIoType(nodes, ioType).map(
        node => node.name
      );

    it('should keep all nodes without a data type to filter by', () => {
      expect(filteredNames(undefined)).toEqual(nodes.map(node => node.name));
    });

    it('should keep nodes without data type, like thing nodes', () => {
      expect(filteredNames(IOType.ANY)).toEqual(['thing node', 'any']);
      expect(filteredNames(IOType.FLOAT)).toEqual(['thing node', 'float']);
      expect(filteredNames(IOType.SERIES)).toEqual(['thing node', 'series']);
    });

    it('should offer STRING sources to ENUM inputs', () => {
      expect(filteredNames(IOType.ENUM)).toEqual(['thing node', 'string']);
    });
  });
});
