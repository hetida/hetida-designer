import { CommonModule } from '@angular/common';
import {
  provideHttpClient,
  withInterceptorsFromDi
} from '@angular/common/http';
import { Component, EventEmitter } from '@angular/core';
import { ComponentFixture, TestBed, waitForAsync } from '@angular/core/testing';
import { FormGroup, FormsModule, ReactiveFormsModule } from '@angular/forms';
import {
  MAT_DIALOG_DATA,
  MatDialog,
  MatDialogRef
} from '@angular/material/dialog';
import { NoopAnimationsModule } from '@angular/platform-browser/animations';
import { IOType, IOTypeOption } from 'hetida-flowchart';
import { of } from 'rxjs';
import {
  Adapter,
  AdapterDataType,
  AdapterHttpService,
  InputWiring,
  SourceSinkNode
} from '../adapter-http.service';
import { JsonEditorComponent, JsonEditorModalData } from '../json-editor';
import { MaterialModule } from '../material.module';
import { NodeClickEvent } from '../node-click/node-click';
import { WiringChangeEvent } from '../node-wiring-context-menu';
import {
  UiItemWiring,
  WiringDialogComponent,
  WiringItem
} from './wiring-dialog.component';

@Component({
  selector: 'hd-tree-node-modal',
  template: '',
  standalone: false
})
class TestTreeNodeModalComponent {
  // Arrange
  nodeClickEvent: NodeClickEvent = {
    event: {
      clientX: 0,
      clientY: 0
    } as any,
    adapterUrl: 'dummyUrl',
    nodeSourceType: 'SOURCE',
    node: {
      id: 'testNodeId1',
      expandable: false,
      level: 0,
      loading: false,
      name: 'testNodeFromEvent',
      parentId: 'oneThingNodeId',
      path: 'Plant A / Pickling Unit / Influx',
      thingNodeId: 'oneThingNodeId',
      type: AdapterDataType.STRING
    }
  };
  nodeClick = of(this.nodeClickEvent);

  wiringChangeEvent: WiringChangeEvent = {
    checked: true,
    ioItemId: 'mockInput1Id'
  };
  wiringChange = of(this.wiringChangeEvent);

  nodeMetaDataClick = new EventEmitter();
}

describe('WiringDialogComponent', () => {
  // Arrange
  let component: WiringDialogComponent;
  let fixture: ComponentFixture<WiringDialogComponent>;
  let mockMatDialog: MatDialog;
  const mockAdapterService = jasmine.createSpyObj<AdapterHttpService>(
    'AdapterHttpService',
    ['getNodesOfAdapter', 'getOneSource', 'getOneSink']
  );

  beforeEach(waitForAsync(() => {
    const mockTransformation: WiringItem = {
      id: 'mockWiringId1',
      test_wiring: {
        input_wirings: [],
        output_wirings: []
      },
      io_interface: {
        inputs: [
          {
            id: 'mockInput1Id',
            name: 'mockInput1',
            data_type: IOType.STRING,
            type: IOTypeOption.REQUIRED
          }
        ],
        outputs: []
      },
      name: 'mockWiring',
      version_tag: '1.1.1.mock'
    };

    mockMatDialog = jasmine.createSpyObj<MatDialog>('MatDialog', ['open']);

    TestBed.configureTestingModule({
      declarations: [WiringDialogComponent],
      imports: [
        CommonModule,
        FormsModule,
        ReactiveFormsModule,
        MaterialModule,
        NoopAnimationsModule
      ],
      providers: [
        {
          provide: AdapterHttpService,
          useValue: mockAdapterService
        },
        {
          provide: MatDialog,
          useValue: mockMatDialog
        },
        { provide: MatDialogRef, useValue: {} },
        {
          provide: MAT_DIALOG_DATA,
          useValue: {
            title: 'test',
            wiringItem: mockTransformation,
            adapterList: []
          }
        },
        provideHttpClient(withInterceptorsFromDi())
      ]
    }).compileComponents();
  }));

  it('should create', () => {
    // Act
    fixture = TestBed.createComponent(WiringDialogComponent);
    component = fixture.componentInstance;
    component.adapterList = [];
    fixture.detectChanges();

    // Assert
    expect(component).toBeTruthy();
  });

  it('input form control created with no wiring', () => {
    // Act
    fixture = TestBed.createComponent(WiringDialogComponent);
    component = fixture.componentInstance;
    component.adapterList = [];
    fixture.detectChanges();

    const formGroup = component.inputFormArray.controls[0] as FormGroup;
    const uiWiring: UiItemWiring = formGroup.getRawValue();

    // Assert
    expect(component.inputFormArray.length).toBe(1);
    expect(uiWiring.ioItemId).toBe('mockInput1Id');
  });

  it('should from control created with manual wiring', () => {
    // the name of io item is used to associate the wiring with his io item
    // wiring.workflowInputName <=> input.name

    // Arrange
    const MOCK_INPUT_WIRING_NAME = 'mockWiringInput';

    const mockTransformation: WiringItem = {
      id: 'mockWiringId1',
      test_wiring: {
        input_wirings: [
          {
            workflow_input_name: MOCK_INPUT_WIRING_NAME,
            adapter_id: 'direct_provisioning',
            ref_id: 'inputWiring1',
            type: AdapterDataType.STRING,
            filters: {
              value: 'testRawValue'
            }
          }
        ],
        output_wirings: []
      },
      io_interface: {
        inputs: [
          {
            id: 'mockInput1Id',
            name: MOCK_INPUT_WIRING_NAME,
            data_type: IOType.STRING,
            type: IOTypeOption.REQUIRED
          }
        ],
        outputs: []
      },
      name: 'mockWiring',
      version_tag: '1.1.1.mock'
    };

    const data = {
      title: 'test20',
      wiringItem: mockTransformation,
      adapterList: [] as string[]
    };

    // Act
    TestBed.overrideProvider(MAT_DIALOG_DATA, {
      useValue: data
    });

    fixture = TestBed.createComponent(WiringDialogComponent);
    component = fixture.componentInstance;
    component.adapterList = [];
    fixture.detectChanges();

    const formGroup = component.inputFormArray.controls[0] as FormGroup;
    const uiWiring: UiItemWiring = formGroup.getRawValue();

    // Assert
    expect(component.inputFormArray.length).toBe(1);
    expect(uiWiring.ioItemId).toBe('mockInput1Id');
    expect(uiWiring.rawValue).toBe('testRawValue');
  });

  const createComponentWithOneInputOfType = (
    dataType: IOType,
    inputWirings: InputWiring[] = [],
    adapterList: Adapter[] = []
  ): {
    fixture: ComponentFixture<WiringDialogComponent>;
    component: WiringDialogComponent;
  } => {
    const mockTransformation: WiringItem = {
      id: 'mockWiringId1',
      test_wiring: {
        input_wirings: inputWirings,
        output_wirings: []
      },
      io_interface: {
        inputs: [
          {
            id: 'mockInput1Id',
            name: 'mockInput1',
            data_type: dataType,
            type: IOTypeOption.REQUIRED
          }
        ],
        outputs: []
      },
      name: 'mockWiring',
      version_tag: '1.1.1.mock'
    };
    TestBed.overrideProvider(MAT_DIALOG_DATA, {
      useValue: {
        title: 'test',
        wiringItem: mockTransformation,
        adapterList
      }
    });
    const fixtureLocal = TestBed.createComponent(WiringDialogComponent);
    const componentLocal = fixtureLocal.componentInstance;
    componentLocal.adapterList = adapterList;
    fixtureLocal.detectChanges();
    return { fixture: fixtureLocal, component: componentLocal };
  };

  for (const dataType of [
    IOType.SERIES,
    IOType.DATAFRAME,
    IOType.MULTITSFRAME,
    IOType.SINGLETSFRAME,
    IOType.ANY
  ]) {
    it(`should enter a manual ${dataType} input in the json editor`, () => {
      // Arrange
      (mockMatDialog.open as jasmine.Spy).and.returnValue({
        afterClosed: () => of('{}')
      });
      const { fixture: fixtureLocal } =
        createComponentWithOneInputOfType(dataType);
      const valueInput: HTMLInputElement =
        fixtureLocal.nativeElement.querySelector(
          '[data-testid="mockinput1-value-input-wiring-dialog"]'
        );

      // Act
      valueInput.click();

      // Assert
      expect(valueInput.readOnly).toBeTrue();
      expect(mockMatDialog.open).toHaveBeenCalledTimes(1);
      const [dialogComponent, dialogConfig] = (
        mockMatDialog.open as jasmine.Spy
      ).calls.mostRecent().args;
      expect(dialogComponent).toBe(JsonEditorComponent);
      const dialogData = dialogConfig.data as JsonEditorModalData;
      expect(dialogData.dataType).toBe(dataType);
      expect(JSON.parse(dialogData.exampleValue ?? 'null')).not.toBeNull();
    });
  }

  for (const dataType of [
    IOType.SERIES,
    IOType.DATAFRAME,
    IOType.MULTITSFRAME,
    IOType.SINGLETSFRAME
  ]) {
    it(`should reject a manual ${dataType} input which is no json`, () => {
      // Arrange
      const { component: componentLocal } =
        createComponentWithOneInputOfType(dataType);
      const rawValueControl =
        componentLocal.inputFormArray.controls[0].get('rawValue');

      // Act
      rawValueControl?.setValue('{"timestamp": [');

      // Assert
      expect(rawValueControl?.errors?.message).toBe('invalid JSON');
    });
  }

  for (const [dataType, adapterDataType] of [
    [IOType.SERIES, AdapterDataType.TIME_SERIES_FLOAT],
    [IOType.MULTITSFRAME, AdapterDataType.MULTITSFRAME],
    [IOType.SINGLETSFRAME, AdapterDataType.SINGLETSFRAME]
  ] as const) {
    it(`should keep the timestamp range of a ${dataType} input from an adapter`, () => {
      // Arrange
      const adapterList: Adapter[] = [
        { id: 'testid', name: 'my test adapter', url: 'https://dummy.de' }
      ];
      mockAdapterService.getOneSource.and.returnValue(
        of({
          id: 'someNodeId',
          name: 'testMockNode',
          thingNodeId: 'oneTestThingNodeId',
          type: adapterDataType,
          visible: true,
          path: 'some/test/path'
        })
      );
      const { component: componentLocal } = createComponentWithOneInputOfType(
        dataType,
        [
          {
            workflow_input_name: 'mockInput1',
            adapter_id: adapterList[0].id,
            ref_id: 'someNodeId',
            ref_id_type: 'SOURCE',
            type: adapterDataType,
            filters: { timestampFrom: 'now - 1d', timestampTo: 'now' }
          }
        ],
        adapterList
      );
      const confirmSpy = spyOn(componentLocal.confirmClick, 'emit');

      // Act
      componentLocal._onOk();

      // Assert
      const inputWiring =
        confirmSpy.calls.mostRecent().args[0]?.test_wiring.input_wirings[0];
      expect(inputWiring?.filters).toEqual({
        timestampFrom: 'now - 1d',
        timestampTo: 'now'
      });
    });
  }

  it('should create form control with wiring from adapter', () => {
    // the name of io item is used to associate the wiring with his io item
    // wiring.workflowInputName <=> input.name

    // Arrange
    const MOCK_INPUT_WIRING_NAME = 'mockWiringInput';

    const adapterList: Adapter[] = [
      {
        id: 'testid',
        name: 'my test adapter',
        url: 'https://dummy.de'
      }
    ];

    const mockTransformation: WiringItem = {
      id: 'mockWiringId1',
      test_wiring: {
        input_wirings: [
          {
            workflow_input_name: MOCK_INPUT_WIRING_NAME,
            adapter_id: adapterList[0].id,
            ref_id: 'someNodeId',
            ref_id_type: 'SOURCE',
            type: AdapterDataType.STRING,
            filters: {
              value: 'testRawValue'
            }
          }
        ],
        output_wirings: []
      },
      io_interface: {
        inputs: [
          {
            id: 'mockInput1Id',
            name: MOCK_INPUT_WIRING_NAME,
            data_type: IOType.STRING,
            type: IOTypeOption.REQUIRED
          }
        ],
        outputs: []
      },
      name: 'mockWiring',
      version_tag: '1.1.1.mock'
    };

    const data = {
      title: 'test20',
      wiringItem: mockTransformation,
      adapterList
    };

    // Act
    TestBed.overrideProvider(MAT_DIALOG_DATA, {
      useValue: data
    });

    mockAdapterService.getOneSource.and.returnValue(
      of({
        id: 'someNodeId',
        name: 'testMockNode',
        thingNodeId: 'oneTestThingNodeId',
        type: AdapterDataType.STRING,
        visible: true,
        path: 'some/test/path'
      })
    );

    const fixtureLocal = TestBed.createComponent(WiringDialogComponent);
    const componentLocal = fixtureLocal.componentInstance;
    componentLocal.adapterList = adapterList;
    fixtureLocal.detectChanges();

    const formGroup = componentLocal.inputFormArray.controls[0] as FormGroup;
    const uiWiring: UiItemWiring = formGroup.getRawValue();

    // Assert
    expect(componentLocal.inputFormArray.length).toBe(1);
    expect(uiWiring.ioItemId).toBe('mockInput1Id');
    expect(uiWiring.nodeId).toBe('someNodeId');
    expect(uiWiring.nodePath).toBe('some/test/path');
    expect(componentLocal._selectionHint(formGroup)).toBe('some/test/path');
    expect(componentLocal._selectionTooltip(formGroup)).toBe(
      'ID: someNodeId\nPath: some/test/path'
    );
  });

  it('should not show a hint if the adapter provides no path', () => {
    // Arrange
    const MOCK_INPUT_WIRING_NAME = 'mockWiringInput';

    const adapterList: Adapter[] = [
      {
        id: 'testid',
        name: 'my test adapter',
        url: 'https://dummy.de'
      }
    ];

    const mockTransformation: WiringItem = {
      id: 'mockWiringId1',
      test_wiring: {
        input_wirings: [
          {
            workflow_input_name: MOCK_INPUT_WIRING_NAME,
            adapter_id: adapterList[0].id,
            ref_id: 'someNodeId',
            ref_id_type: 'SOURCE',
            type: AdapterDataType.STRING,
            filters: {
              value: 'testRawValue'
            }
          }
        ],
        output_wirings: []
      },
      io_interface: {
        inputs: [
          {
            id: 'mockInput1Id',
            name: MOCK_INPUT_WIRING_NAME,
            data_type: IOType.STRING,
            type: IOTypeOption.REQUIRED
          }
        ],
        outputs: []
      },
      name: 'mockWiring',
      version_tag: '1.1.1.mock'
    };

    // Act
    TestBed.overrideProvider(MAT_DIALOG_DATA, {
      useValue: {
        title: 'test20',
        wiringItem: mockTransformation,
        adapterList
      }
    });

    // the path attribute is optional for generic rest adapters
    mockAdapterService.getOneSource.and.returnValue(
      of({
        id: 'someNodeId',
        name: 'testMockNode',
        thingNodeId: 'oneTestThingNodeId',
        type: AdapterDataType.STRING,
        visible: true
      } as SourceSinkNode)
    );

    const fixtureLocal = TestBed.createComponent(WiringDialogComponent);
    const componentLocal = fixtureLocal.componentInstance;
    componentLocal.adapterList = adapterList;
    fixtureLocal.detectChanges();

    const formGroup = componentLocal.inputFormArray.controls[0] as FormGroup;
    const uiWiring: UiItemWiring = formGroup.getRawValue();

    // Assert
    expect(uiWiring.nodePath).toBeNull();
    expect(componentLocal._selectionHint(formGroup)).toBe('');
    expect(componentLocal._selectionTooltip(formGroup)).toBe('someNodeId');
  });

  it('should offer hint and tooltip for a free text filter', () => {
    // Arrange
    const MOCK_INPUT_WIRING_NAME = 'mockWiringInput';

    const adapterList: Adapter[] = [
      {
        id: 'testid',
        name: 'my test adapter',
        url: 'https://dummy.de'
      }
    ];

    const mockTransformation: WiringItem = {
      id: 'mockWiringId1',
      test_wiring: {
        input_wirings: [
          {
            workflow_input_name: MOCK_INPUT_WIRING_NAME,
            adapter_id: adapterList[0].id,
            ref_id: 'someNodeId',
            ref_id_type: 'SOURCE',
            type: AdapterDataType.STRING,
            filters: {}
          }
        ],
        output_wirings: []
      },
      io_interface: {
        inputs: [
          {
            id: 'mockInput1Id',
            name: MOCK_INPUT_WIRING_NAME,
            data_type: IOType.STRING,
            type: IOTypeOption.REQUIRED
          }
        ],
        outputs: []
      },
      name: 'mockWiring',
      version_tag: '1.1.1.mock'
    };

    // Act
    TestBed.overrideProvider(MAT_DIALOG_DATA, {
      useValue: {
        title: 'test20',
        wiringItem: mockTransformation,
        adapterList
      }
    });

    mockAdapterService.getOneSource.and.returnValue(
      of({
        id: 'someNodeId',
        name: 'testMockNode',
        thingNodeId: 'oneTestThingNodeId',
        type: AdapterDataType.STRING,
        visible: true,
        path: 'some/test/path',
        filters: {
          frequency: {
            name: 'frequency',
            type: 'free_text',
            required: false,
            default_value: '5min',
            description: 'resampling frequency'
          },
          offset: {
            name: 'offset',
            type: 'free_text',
            required: false
          }
        }
      } as unknown as SourceSinkNode)
    );

    const fixtureLocal = TestBed.createComponent(WiringDialogComponent);
    const componentLocal = fixtureLocal.componentInstance;
    componentLocal.adapterList = adapterList;
    fixtureLocal.detectChanges();

    const formGroup = componentLocal.inputFormArray.controls[0] as FormGroup;
    const filterControls = componentLocal._textFiltersFormArray(formGroup)
      .controls as FormGroup[];
    const frequencyFilter = filterControls[0];
    const offsetFilter = filterControls[1];

    // Assert
    expect(frequencyFilter.get('value_frequency')?.value).toBe('5min');
    expect(componentLocal._filterHint(frequencyFilter)).toBe(
      'resampling frequency'
    );
    expect(componentLocal._filterTooltip(frequencyFilter)).toBe(
      'Default: 5min\nresampling frequency'
    );

    // a filter without default value and description has nothing to show
    expect(componentLocal._filterHint(offsetFilter)).toBe('');
    expect(componentLocal._filterTooltip(offsetFilter)).toBe('');
  });

  describe('filters with allowed values', () => {
    const MOCK_INPUT_WIRING_NAME = 'mockWiringInput';
    const adapterList: Adapter[] = [
      {
        id: 'testid',
        name: 'my test adapter',
        url: 'https://dummy.de'
      }
    ];

    const render = (
      storedFilters: Record<string, string>,
      filters: Record<string, unknown>
    ) => {
      const mockTransformation: WiringItem = {
        id: 'mockWiringId1',
        test_wiring: {
          input_wirings: [
            {
              workflow_input_name: MOCK_INPUT_WIRING_NAME,
              adapter_id: adapterList[0].id,
              ref_id: 'someNodeId',
              ref_id_type: 'SOURCE',
              type: AdapterDataType.STRING,
              filters: storedFilters
            }
          ],
          output_wirings: []
        },
        io_interface: {
          inputs: [
            {
              id: 'mockInput1Id',
              name: MOCK_INPUT_WIRING_NAME,
              data_type: IOType.STRING,
              type: IOTypeOption.REQUIRED
            }
          ],
          outputs: []
        },
        name: 'mockWiring',
        version_tag: '1.1.1.mock'
      };
      TestBed.overrideProvider(MAT_DIALOG_DATA, {
        useValue: { title: 'test', wiringItem: mockTransformation, adapterList }
      });
      mockAdapterService.getOneSource.and.returnValue(
        of({
          id: 'someNodeId',
          name: 'testMockNode',
          thingNodeId: 'oneTestThingNodeId',
          type: AdapterDataType.STRING,
          visible: true,
          path: 'some/test/path',
          filters
        } as unknown as SourceSinkNode)
      );

      const fixtureLocal = TestBed.createComponent(WiringDialogComponent);
      const componentLocal = fixtureLocal.componentInstance;
      componentLocal.adapterList = adapterList;
      fixtureLocal.detectChanges();

      const formGroup = componentLocal.inputFormArray.controls[0] as FormGroup;
      const filterControls = componentLocal._textFiltersFormArray(formGroup)
        .controls as FormGroup[];
      return { fixtureLocal, componentLocal, formGroup, filterControls };
    };

    const sourceFilters = {
      method: {
        name: 'method',
        type: 'free_text',
        required: true,
        enum_values: ['sum', 'mean', 'max']
      },
      mode: {
        name: 'mode',
        type: 'free_text',
        required: false,
        default_value: 'b',
        enum_values: ['a', 'b']
      },
      offset: { name: 'offset', type: 'free_text', required: false }
    };

    it('should offer the allowed values of a filter for selection', () => {
      const { fixtureLocal, componentLocal, filterControls } = render(
        {},
        sourceFilters
      );
      const [method, mode, offset] = filterControls;

      expect(componentLocal._filterEnumValues(method)).toEqual([
        'sum',
        'mean',
        'max'
      ]);
      expect(componentLocal._filterEnumValues(mode)).toEqual(['a', 'b']);
      expect(mode.get('value_mode')?.value).toBe('b');
      // filters without allowed values stay free text filters
      expect(componentLocal._filterEnumValues(offset)).toBeNull();

      const element = fixtureLocal.nativeElement as HTMLElement;
      expect(
        element.querySelector(
          'mat-select[data-testid="mockwiringinput-method-enum-filter-input-wiring-dialog"]'
        )
      ).not.toBeNull();
      expect(
        element.querySelector(
          'mat-select[data-testid="mockwiringinput-mode-enum-filter-input-wiring-dialog"]'
        )
      ).not.toBeNull();
      expect(
        element.querySelectorAll(
          'input[data-testid="mockwiringinput-free-text-filter-input-wiring-dialog"]'
        ).length
      ).toBe(1);
    });

    it('should only accept allowed values or no value for a filter', () => {
      const { componentLocal, filterControls } = render({}, sourceFilters);
      const methodValue = filterControls[0].get('value_method');

      // no value is sent as empty string like for free text filters
      expect(methodValue?.value).toBe('');
      expect(methodValue?.valid).toBeTrue();
      methodValue?.setValue('median');
      expect(methodValue?.errors?.noEnumValue).toBeTruthy();
      expect(componentLocal.inputFormArray.invalid).toBeTrue();
      methodValue?.setValue('max');
      expect(methodValue?.valid).toBeTrue();
    });

    it('should keep the stored value of a filter with allowed values', () => {
      const { filterControls } = render(
        { method: 'max', mode: 'c', offset: '1h' },
        sourceFilters
      );
      const [method, mode, offset] = filterControls;

      expect(method.get('value_method')?.value).toBe('max');
      expect(method.get('value_method')?.valid).toBeTrue();
      // a value the adapter does not allow (any more) has to be changed
      expect(mode.get('value_mode')?.value).toBe('c');
      expect(mode.get('value_mode')?.invalid).toBeTrue();
      expect(offset.get('value_offset')?.value).toBe('1h');
    });

    it('should keep the allowed values when the adapter is set again', () => {
      // as after selecting a source in the source dialog
      const { componentLocal, formGroup, filterControls } = render(
        {},
        sourceFilters
      );
      formGroup.get('adapterId')?.setValue(adapterList[0].id);

      expect(componentLocal._filterEnumValues(filterControls[0])).toEqual([
        'sum',
        'mean',
        'max'
      ]);
    });

    it('should show the empty value as no value', () => {
      const { componentLocal } = render({}, sourceFilters);
      expect(componentLocal._filterEnumValueLabel('')).toBe('(no value)');
      expect(componentLocal._filterEnumValueLabel('mean')).toBe('mean');
    });

    it('should treat invalid allowed values as free text filter', () => {
      const { componentLocal, filterControls } = render(
        {},
        {
          empty: {
            name: 'empty',
            type: 'free_text',
            required: false,
            enum_values: []
          },
          numbers: {
            name: 'numbers',
            type: 'free_text',
            required: false,
            enum_values: [1, 2]
          }
        }
      );
      expect(componentLocal._filterEnumValues(filterControls[0])).toBeNull();
      expect(componentLocal._filterEnumValues(filterControls[1])).toBeNull();
    });
  });

  describe('optional ENUM inputs with the default value None', () => {
    // the backend omits values which are None, so the default value None has no value key
    const render = (inputWirings: InputWiring[]) => {
      const mockTransformation: WiringItem = {
        id: 'mockWiringId1',
        test_wiring: { input_wirings: inputWirings, output_wirings: [] },
        io_interface: {
          inputs: [
            {
              id: 'methodId',
              name: 'method',
              data_type: IOType.ENUM,
              enum_values: ['sum', 'mean'],
              type: IOTypeOption.OPTIONAL
            }
          ],
          outputs: []
        },
        name: 'mockWiring',
        version_tag: '1.1.1.mock'
      };
      TestBed.overrideProvider(MAT_DIALOG_DATA, {
        useValue: {
          title: 'test',
          wiringItem: mockTransformation,
          adapterList: []
        }
      });
      const fixtureLocal = TestBed.createComponent(WiringDialogComponent);
      const componentLocal = fixtureLocal.componentInstance;
      componentLocal.adapterList = [];
      fixtureLocal.detectChanges();
      return componentLocal.inputFormArray.controls[0] as FormGroup;
    };

    for (const [description, inputWirings] of [
      ['without wiring', []],
      [
        'with a wiring using the default value',
        [
          {
            workflow_input_name: 'method',
            adapter_id: 'direct_provisioning',
            filters: { value: '' },
            use_default_value: true
          }
        ]
      ]
    ] as [string, InputWiring[]][]) {
      it(`should show the default value null ${description}`, () => {
        const formGroup = render(inputWirings);
        const rawValue = formGroup.get('rawValue');
        expect(formGroup.get('useDefaultValue')?.value).toBeTrue();
        expect(rawValue?.value).toBe('null');

        // the default value is the starting point for another value
        formGroup.get('useDefaultValue')?.setValue(false);
        expect(rawValue?.value).toBe('null');
        expect(rawValue?.valid).toBeTrue();
      });
    }
  });

  it('should create form control with io item | wire to a source node', () => {
    // the name of io item is used to associate the wiring with his io item
    // wiring.workflowInputName <=> input.name

    // Arrange
    const MOCK_INPUT_WIRING_NAME = 'mockWiringInput';

    const adapterList: Adapter[] = [
      {
        id: 'direct_provisioning',
        name: 'my test adapter',
        url: 'https://dummy.de'
      }
    ];

    const mockTransformation: WiringItem = {
      id: 'mockWiringId1',
      test_wiring: {
        input_wirings: [],
        output_wirings: []
      },
      io_interface: {
        inputs: [
          {
            id: 'mockInput1Id',
            name: MOCK_INPUT_WIRING_NAME,
            data_type: IOType.STRING,
            type: IOTypeOption.REQUIRED
          }
        ],
        outputs: []
      },
      name: 'mockWiring',
      version_tag: '1.1.1.mock'
    };

    const data = {
      title: 'test20',
      wiringItem: mockTransformation,
      adapterList
    };

    // Act
    TestBed.overrideProvider(MAT_DIALOG_DATA, {
      useValue: data
    });

    const testTreeNodeModalComponent = new TestTreeNodeModalComponent();

    TestBed.overrideProvider(MatDialog, {
      useValue: {
        open: () => {
          return {
            componentInstance: testTreeNodeModalComponent
          };
        }
      }
    });

    const fixtureLocal = TestBed.createComponent(WiringDialogComponent);
    const componentLocal = fixtureLocal.componentInstance;
    componentLocal.adapterList = adapterList;
    fixtureLocal.detectChanges();

    let formGroup = componentLocal.inputFormArray.controls[0] as FormGroup;
    let uiWiring: UiItemWiring = formGroup.getRawValue();

    componentLocal._openAdapterTreeDialog(
      'SOURCE',
      IOType.STRING,
      adapterList[0].id,
      'INPUT_WIRING'
    );
    formGroup = componentLocal.inputFormArray.controls[0] as FormGroup;
    uiWiring = formGroup.getRawValue();

    // Assert
    expect(componentLocal.inputFormArray.length).toBe(1);
    expect(uiWiring.ioItemId).toBe('mockInput1Id');
    expect(uiWiring.adapterId).toBe(adapterList[0].id);
    expect(uiWiring.nodeId).toBe('testNodeId1');
    expect(uiWiring.nodePath).toBe('Plant A / Pickling Unit / Influx');
    expect(componentLocal._selectionHint(formGroup)).toBe(
      'Plant A / Pickling Unit / Influx'
    );
  });

  it('should not offer a reset without release wiring', () => {
    // Act
    fixture = TestBed.createComponent(WiringDialogComponent);
    component = fixture.componentInstance;
    fixture.detectChanges();

    // Assert
    expect(component._hasReleaseWiring()).toBeFalse();
    expect(
      fixture.nativeElement.querySelector(
        '[data-testid="reset-to-release-wiring-wiring-dialog"]'
      )
    ).toBeNull();
  });

  it('should reset the form to the release wiring', () => {
    // Arrange
    const MOCK_INPUT_WIRING_NAME = 'mockWiringInput';

    const adapterList: Adapter[] = [
      {
        id: 'testid',
        name: 'my test adapter',
        url: 'https://dummy.de'
      }
    ];

    const mockTransformation: WiringItem = {
      id: 'mockWiringId1',
      test_wiring: {
        input_wirings: [
          {
            workflow_input_name: MOCK_INPUT_WIRING_NAME,
            adapter_id: 'direct_provisioning',
            filters: {
              value: 'testValue'
            }
          }
        ],
        output_wirings: []
      },
      release_wiring: {
        input_wirings: [
          {
            workflow_input_name: MOCK_INPUT_WIRING_NAME,
            adapter_id: adapterList[0].id,
            ref_id: 'releaseNodeId',
            ref_id_type: 'SOURCE',
            type: AdapterDataType.STRING,
            filters: {}
          }
        ],
        output_wirings: []
      },
      io_interface: {
        inputs: [
          {
            id: 'mockInput1Id',
            name: MOCK_INPUT_WIRING_NAME,
            data_type: IOType.STRING,
            type: IOTypeOption.REQUIRED
          }
        ],
        outputs: []
      },
      name: 'mockWiring',
      version_tag: '1.1.1.mock'
    };

    TestBed.overrideProvider(MAT_DIALOG_DATA, {
      useValue: {
        title: 'test20',
        wiringItem: mockTransformation,
        adapterList
      }
    });

    mockAdapterService.getOneSource.and.returnValue(
      of({
        id: 'releaseNodeId',
        name: 'releaseNode',
        thingNodeId: 'oneTestThingNodeId',
        type: AdapterDataType.STRING,
        visible: true,
        path: 'release/node/path'
      } as unknown as SourceSinkNode)
    );

    const fixtureLocal = TestBed.createComponent(WiringDialogComponent);
    const componentLocal = fixtureLocal.componentInstance;
    fixtureLocal.detectChanges();

    componentLocal.inputFormArray.controls[0]
      .get('rawValue')
      ?.setValue('changedValue');

    // Act
    const resetButton: HTMLButtonElement =
      fixtureLocal.nativeElement.querySelector(
        '[data-testid="reset-to-release-wiring-wiring-dialog"]'
      );
    resetButton.click();

    const uiWiring: UiItemWiring = (
      componentLocal.inputFormArray.controls[0] as FormGroup
    ).getRawValue();

    // Assert
    expect(mockAdapterService.getOneSource).toHaveBeenCalledWith(
      'releaseNodeId',
      adapterList[0].url
    );
    expect(uiWiring.adapterId).toBe(adapterList[0].id);
    expect(uiWiring.nodeId).toBe('releaseNodeId');
    expect(uiWiring.displayName).toBe('releaseNode');
    expect(uiWiring.nodePath).toBe('release/node/path');
    expect(uiWiring.rawValue).toBeNull();
  });

  it('should not keep the metadata type of a sink when switching to drop', () => {
    // Arrange
    const MOCK_OUTPUT_WIRING_NAME = 'mockWiringOutput';

    const adapterList: Adapter[] = [
      {
        id: 'testid',
        name: 'my test adapter',
        url: 'https://dummy.de'
      },
      {
        id: 'drop',
        name: 'Drop Result',
        url: ''
      }
    ];

    const mockTransformation: WiringItem = {
      id: 'mockWiringId1',
      test_wiring: {
        input_wirings: [],
        output_wirings: [
          {
            workflow_output_name: MOCK_OUTPUT_WIRING_NAME,
            adapter_id: adapterList[0].id,
            ref_id: 'someSinkId',
            ref_id_type: 'SINK',
            ref_key: 'someMetadataKey',
            type: AdapterDataType.METADATA_ANY,
            filters: {}
          }
        ]
      },
      io_interface: {
        inputs: [],
        outputs: [
          {
            id: 'mockOutput1Id',
            name: MOCK_OUTPUT_WIRING_NAME,
            data_type: IOType.ANY,
            type: IOTypeOption.REQUIRED
          }
        ]
      },
      name: 'mockWiring',
      version_tag: '1.1.1.mock'
    };

    TestBed.overrideProvider(MAT_DIALOG_DATA, {
      useValue: {
        title: 'test20',
        wiringItem: mockTransformation,
        adapterList
      }
    });

    mockAdapterService.getOneSink.and.returnValue(
      of({
        id: 'someSinkId',
        name: 'someSink',
        thingNodeId: 'oneTestThingNodeId',
        type: AdapterDataType.METADATA_ANY,
        visible: true
      } as SourceSinkNode)
    );

    const fixtureLocal = TestBed.createComponent(WiringDialogComponent);
    const componentLocal = fixtureLocal.componentInstance;
    fixtureLocal.detectChanges();

    const confirmSpy = spyOn(componentLocal.confirmClick, 'emit');

    // Act
    componentLocal.outputFormArray.controls[0]
      .get('adapterId')
      ?.setValue('drop');
    componentLocal._onOk();

    // Assert
    expect(confirmSpy).toHaveBeenCalledTimes(1);
    const outputWiring =
      confirmSpy.calls.mostRecent().args[0]?.test_wiring.output_wirings[0];
    expect(outputWiring?.adapter_id).toBe('drop');
    expect(outputWiring?.ref_id).toBeUndefined();
    expect(outputWiring?.ref_id_type).toBeUndefined();
    expect(outputWiring?.ref_key).toBeUndefined();
    expect(outputWiring?.type).toBeUndefined();
  });

  describe('metadata of a thing node', () => {
    const adapterList: Adapter[] = [
      {
        id: 'demo-adapter-python',
        name: 'Python-Demo-Adapter',
        url: 'https://dummy.de'
      }
    ];

    /** Both plants offer the metadata "Temperature Unit" with a filter */
    const temperatureUnitOf = (plant: string): SourceSinkNode => ({
      id: `root.${plant}.plant_temperature_unit`,
      name: 'Temperature Unit',
      thingNodeId: `root.${plant}`,
      type: AdapterDataType.METADATA_STRING,
      visible: true,
      path: plant,
      metadataKey: 'Temperature Unit',
      filters: {
        latex_mode: { name: 'Latex', type: 'free_text', required: false }
      } as unknown as SourceSinkNode['filters']
    });

    const metadataWiring = (
      inputName: string,
      plant: string,
      key: string,
      filters: Record<string, string>
    ): InputWiring => ({
      workflow_input_name: inputName,
      adapter_id: 'demo-adapter-python',
      ref_id: `root.${plant}`,
      ref_id_type: 'THINGNODE',
      ref_key: key,
      type: AdapterDataType.METADATA_STRING,
      filters
    });

    const openWith = (inputWirings: InputWiring[]): WiringDialogComponent => {
      TestBed.overrideProvider(MAT_DIALOG_DATA, {
        useValue: {
          title: 'test',
          wiringItem: {
            id: 'mockWiringId1',
            test_wiring: { input_wirings: inputWirings, output_wirings: [] },
            io_interface: {
              inputs: inputWirings.map(wiring => ({
                id: `${wiring.workflow_input_name}Id`,
                name: wiring.workflow_input_name,
                data_type: IOType.STRING,
                type: IOTypeOption.REQUIRED
              })),
              outputs: []
            },
            name: 'mockWiring',
            version_tag: '1.1.1.mock'
          },
          adapterList
        }
      });
      // The structure below a plant
      mockAdapterService.getNodesOfAdapter.and.callFake(
        (_url: string, parentThingNodeId?: string) =>
          of({
            id: 0,
            name: 'plant',
            thingNodes: [],
            sources: [
              temperatureUnitOf((parentThingNodeId ?? '').split('.')[1])
            ],
            sinks: []
          })
      );

      const fixtureLocal = TestBed.createComponent(WiringDialogComponent);
      fixtureLocal.detectChanges();
      return fixtureLocal.componentInstance;
    };

    const uiWiringOf = (
      componentLocal: WiringDialogComponent,
      index: number
    ): { uiWiring: UiItemWiring; filters: unknown[] } => {
      const formGroup = componentLocal.inputFormArray.controls[
        index
      ] as FormGroup;
      return {
        uiWiring: formGroup.getRawValue(),
        filters: componentLocal._textFiltersFormArray(formGroup).getRawValue()
      };
    };

    const confirmedInputWirings = (
      componentLocal: WiringDialogComponent
    ): InputWiring[] | undefined => {
      const confirmSpy = spyOn(componentLocal.confirmClick, 'emit');
      componentLocal._onOk();
      return confirmSpy.calls.mostRecent().args[0]?.test_wiring.input_wirings;
    };

    it('should keep the filter values of the source standing for it', () => {
      // Arrange
      const inputWirings = [
        metadataWiring('unitA', 'plantA', 'Temperature Unit', {
          latex_mode: 'yes'
        }),
        metadataWiring('unitB', 'plantB', 'Temperature Unit', {
          latex_mode: 'no'
        })
      ];

      // Act
      const componentLocal = openWith(inputWirings);

      // Assert
      expect(mockAdapterService.getNodesOfAdapter).toHaveBeenCalledWith(
        'https://dummy.de',
        'root.plantA'
      );
      const unitA = uiWiringOf(componentLocal, 0);
      expect(unitA.uiWiring.displayName).toBe('Temperature Unit');
      expect(unitA.uiWiring.nodePath).toBe('plantA');
      expect(unitA.filters).toEqual([
        jasmine.objectContaining({ value_latex_mode: 'yes' })
      ]);
      const unitB = uiWiringOf(componentLocal, 1);
      expect(unitB.uiWiring.nodePath).toBe('plantB');
      expect(unitB.filters).toEqual([
        jasmine.objectContaining({ value_latex_mode: 'no' })
      ]);
      const confirmed = confirmedInputWirings(componentLocal);
      expect(confirmed?.[0]).toEqual(jasmine.objectContaining(inputWirings[0]));
      expect(confirmed?.[1]).toEqual(jasmine.objectContaining(inputWirings[1]));
    });

    it('should not miss a source when the metadata has none', () => {
      // Arrange: wired via the metadata menu of the thing node
      const inputWiring = metadataWiring('name', 'plantA', 'Plant Name', {});

      // Act
      const componentLocal = openWith([inputWiring]);

      // Assert
      expect(mockMatDialog.open).not.toHaveBeenCalled();
      const name = uiWiringOf(componentLocal, 0);
      expect(name.uiWiring.displayName).toBe('Plant Name');
      expect(name.filters).toEqual([]);
      expect(confirmedInputWirings(componentLocal)?.[0]).toEqual(
        jasmine.objectContaining(inputWiring)
      );
    });
  });
});
