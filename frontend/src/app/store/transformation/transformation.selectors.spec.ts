import {
  selectAllTransformations,
  selectHashedTransformationLookupById,
  selectTagsInUse,
  selectTransformationById,
  selectTransformationsByCategory
} from './transformation.selectors';
import { TransformationType } from '../../enums/transformation-type';

import { RevisionState } from '../../enums/revision-state';
import { TransformationState } from './transformation.state';

describe('Transformation selectors', () => {
  function createMockEntityState(): TransformationState {
    return {
      loaded: true,
      ids: ['mockId0', 'mockId1', 'mockId2', 'mockId3', 'mockId4', 'mockId5'],
      entities: {
        mockId0: {
          id: 'mockId0',
          revision_group_id: 'mockGroupId',
          name: 'sum',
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
            inputs: [],
            outputs: []
          },
          test_wiring: {
            input_wirings: [],
            output_wirings: []
          }
        },
        mockId1: {
          id: 'mockId1',
          revision_group_id: 'mockGroupId',
          name: 'average',
          description: 'mock description',
          category: 'BASIC',
          version_tag: '0.0.1',
          released_timestamp: new Date().toISOString(),
          disabled_timestamp: new Date().toISOString(),
          state: RevisionState.RELEASED,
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
        mockId2: {
          id: 'mockId2',
          revision_group_id: 'mockGroupId',
          name: 'divide',
          description: 'mock description',
          category: 'BASIC',
          version_tag: '0.0.1',
          released_timestamp: new Date().toISOString(),
          disabled_timestamp: new Date().toISOString(),
          state: RevisionState.RELEASED,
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
        mockId3: {
          id: 'mockId3',
          revision_group_id: 'mockGroupId',
          name: 'LINEAR RUL',
          description: 'mock description',
          category: 'BASIC',
          version_tag: '0.0.1',
          released_timestamp: new Date().toISOString(),
          disabled_timestamp: new Date().toISOString(),
          state: RevisionState.RELEASED,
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
            inputs: [],
            outputs: []
          },
          test_wiring: {
            input_wirings: [],
            output_wirings: []
          }
        },
        mockId4: {
          id: 'mockId4',
          revision_group_id: 'mockGroupId',
          name: 'EXP RUL',
          description: 'mock description',
          category: 'BASIC',
          version_tag: '0.0.1',
          released_timestamp: new Date().toISOString(),
          disabled_timestamp: new Date().toISOString(),
          state: RevisionState.RELEASED,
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
            inputs: [],
            outputs: []
          },
          test_wiring: {
            input_wirings: [],
            output_wirings: []
          }
        },
        mockId5: {
          id: 'mockId5',
          revision_group_id: 'mockGroupId',
          name: 'OLD RUL',
          description: 'mock description',
          category: 'BASIC',
          version_tag: '0.0.1',
          released_timestamp: new Date().toISOString(),
          disabled_timestamp: new Date().toISOString(),
          state: RevisionState.DISABLED,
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
            inputs: [],
            outputs: []
          },
          test_wiring: {
            input_wirings: [],
            output_wirings: []
          }
        }
      }
    };
  }

  it('#selectTransformationsByCategory should filter for category "COMPONENT"', () => {
    // Arrange
    const mockEntityState = createMockEntityState();

    // Act
    const filteredTransformations = selectTransformationsByCategory({
      type: TransformationType.COMPONENT
    }).projector(mockEntityState);

    // Assert
    expect(filteredTransformations.EXAMPLES.length).toBe(1);
    expect(filteredTransformations.BASIC.length).toBe(2);
  });

  it('#selectTransformationsByCategory should filter for category "WORKFLOW"', () => {
    // Arrange
    const mockEntityState = createMockEntityState();

    // Act
    const filteredTransformations = selectTransformationsByCategory({
      type: TransformationType.WORKFLOW
    }).projector(mockEntityState);

    // Assert
    expect(filteredTransformations.BASIC.length).toBe(2);
  });

  it('#selectTransformationsByCategory should filter for category "COMPONENT" and name', () => {
    // Arrange
    const mockEntityState = createMockEntityState();
    const name = 'aver';

    // Act
    const filteredTransformations = selectTransformationsByCategory({
      type: TransformationType.COMPONENT,
      name
    }).projector(mockEntityState);

    // Assert
    expect(filteredTransformations.BASIC.length).toBe(1);
  });

  it('#selectTransformationsByCategory should filter for category "WORKFLOW" and name', () => {
    // Arrange
    const mockEntityState = createMockEntityState();
    const name = 'LIN';

    // Act
    const filteredTransformations = selectTransformationsByCategory({
      type: TransformationType.WORKFLOW,
      name
    }).projector(mockEntityState);

    // Assert
    expect(filteredTransformations.BASIC.length).toBe(1);
  });

  it('#selectTransformationsByCategory should filter out RevisionState "DISABLED"', () => {
    // Arrange
    const mockEntityState = createMockEntityState();
    const name = 'RUL';

    // Act
    const filteredTransformations = selectTransformationsByCategory({
      type: TransformationType.WORKFLOW,
      name
    }).projector(mockEntityState);

    // Assert
    expect(filteredTransformations.BASIC.length).toBe(2);
  });

  it('#selectTransformationsByCategory without type should merge the categories of components and workflows', () => {
    const mockEntityState = createMockEntityState();

    const transformationsByCategory = selectTransformationsByCategory(
      {}
    ).projector(mockEntityState);

    expect(transformationsByCategory.EXAMPLES.length).toBe(1);
    expect(transformationsByCategory.BASIC.map(({ type }) => type)).toEqual(
      jasmine.arrayWithExactContents([
        TransformationType.COMPONENT,
        TransformationType.COMPONENT,
        TransformationType.WORKFLOW,
        TransformationType.WORKFLOW
      ])
    );
  });

  describe('with tags', () => {
    const stateWithTags = (
      tagsById: Record<string, string[] | undefined>
    ): TransformationState => {
      const template = createMockEntityState().entities.mockId0;
      return {
        loaded: true,
        ids: Object.keys(tagsById),
        entities: Object.fromEntries(
          Object.entries(tagsById).map(([id, tags]) => [
            id,
            { ...template, id, name: id, tags }
          ])
        )
      };
    };

    // STORED_TAGS and FILTER_CASES in runtime/tests/test_tags.py, so that both filter equally
    const state = stateWithTags({
      none: [],
      report: ['report'],
      Report: ['Report'],
      re_port: ['re_port'],
      'Report-2': ['Report-2'],
      two: ['Report', 'wastewater'],
      three: ['Report', 'base', 'wastewater'],
      umlaut: ['Prüfung'],
      'umlaut lower': ['prüfung'],
      missing: undefined
    });

    const cases: [string[], 'or' | 'and', string[]][] = [
      [['report'], 'or', ['report']],
      [['Report'], 'or', ['Report', 'two', 'three']],
      [['Report'], 'and', ['Report', 'two', 'three']],
      [['Report', 'wastewater'], 'or', ['Report', 'two', 'three']],
      [['Report', 'wastewater'], 'and', ['two', 'three']],
      [['wastewater', 'base', 'Report'], 'and', ['three']],
      [['report', 're_port'], 'or', ['report', 're_port']],
      [['re_port'], 'or', ['re_port']],
      [['Repor_'], 'or', []],
      [['Report-2'], 'or', ['Report-2']],
      [['Prüfung'], 'or', ['umlaut']],
      [['PRÜFUNG'], 'or', []],
      [['unknown'], 'or', []],
      [['unknown', 'base'], 'or', ['three']],
      [['unknown', 'base'], 'and', []],
      // the sidebar without a tag filter
      [[], 'or', Object.keys(state.entities)],
      [[], 'and', Object.keys(state.entities)]
    ];

    cases.forEach(([tags, tagConjunction, expectedIds]) => {
      it(`#selectTransformationsByCategory should filter by "${tags}" with "${tagConjunction}"`, () => {
        const transformationsByCategory = selectTransformationsByCategory({
          tags,
          tagConjunction
        }).projector(state);

        expect(
          (transformationsByCategory.EXAMPLES ?? []).map(({ id }) => id)
        ).toEqual(jasmine.arrayWithExactContents(expectedIds));
      });
    });

    it('#selectTransformationsByCategory should combine tags with the other filters', () => {
      const transformationsByCategory = selectTransformationsByCategory({
        type: TransformationType.COMPONENT,
        name: 'two',
        tags: ['Report']
      }).projector(state);

      expect(transformationsByCategory.EXAMPLES.map(({ id }) => id)).toEqual([
        'two'
      ]);
    });

    it('#selectTagsInUse should return each tag once, the most frequently used first', () => {
      const tags = selectTagsInUse.projector(
        selectAllTransformations.projector(state)
      );

      expect(tags.slice(0, 2)).toEqual(['Report', 'wastewater']);
      expect(tags.slice(2)).toEqual(
        jasmine.arrayWithExactContents([
          'base',
          'Prüfung',
          'prüfung',
          'report',
          'Report-2',
          're_port'
        ])
      );
    });
  });

  it('#selectHashedTransformationLookupById should return a transformation lookup tabelle by id', () => {
    // Arrange
    const mockEntityState = createMockEntityState();
    const ids = ['mockId3', 'mockId4'];

    // Act
    const transformations = selectAllTransformations.projector(mockEntityState);
    const hashedTransformationLookupById =
      selectHashedTransformationLookupById.projector(transformations);

    // Assert
    expect(hashedTransformationLookupById.mockId3.id).toBe(ids[0]);
    expect(hashedTransformationLookupById.mockId4.id).toBe(ids[1]);
    expect(Object.keys(hashedTransformationLookupById)).toEqual(
      mockEntityState.ids as string[]
    );
  });

  it('#selectTransformationById should return a transformation selected by id', () => {
    // Arrange
    const mockEntityState = createMockEntityState();
    const id = 'mockId3';

    // Act
    const transformationById =
      selectTransformationById(id).projector(mockEntityState);

    // Assert
    expect(transformationById.id).toBe(id);
  });
});
