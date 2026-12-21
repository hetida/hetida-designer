import { ComponentFixture, TestBed } from '@angular/core/testing';
import { AdapterDataType, SourceSinkNode } from '../adapter-http.service';
import { HD_WIRING_CONFIG } from '../hd-wiring-config';
import { MaterialModule } from '../material.module';
import { NodeClickEvent } from '../node-click/node-click';
import { NodeSearchComponent } from './node-search.component';

describe('NodeSearchComponent', () => {
  let component: NodeSearchComponent;
  let fixture: ComponentFixture<NodeSearchComponent>;

  beforeEach(async () => {
    await TestBed.configureTestingModule({
      imports: [MaterialModule],
      declarations: [NodeSearchComponent],
      providers: [
        {
          provide: HD_WIRING_CONFIG,
          useValue: {}
        }
      ]
    }).compileComponents();
  });

  beforeEach(() => {
    fixture = TestBed.createComponent(NodeSearchComponent);
    component = fixture.componentInstance;
    component.nodeSourceType = 'SOURCE';
    fixture.detectChanges();
  });

  it('should create', () => {
    expect(component).toBeTruthy();
  });

  describe('click on a search result', () => {
    const searchResult: SourceSinkNode = {
      id: 'root.plantA.plant_temperature_unit',
      name: 'Temperature Unit',
      thingNodeId: 'root.plantA',
      type: AdapterDataType.METADATA_STRING,
      visible: true,
      path: 'Plant A'
    };

    const clickOn = (sourceSinkNode: SourceSinkNode): NodeClickEvent => {
      const emitted: NodeClickEvent[] = [];
      component.nodeClick.subscribe(event => emitted.push(event));
      component._nodeClick(sourceSinkNode, new MouseEvent('click'));
      expect(emitted.length).toBe(1);
      return emitted[0];
    };

    it('should wire a source with metadataKey as metadata of its thing node', () => {
      // Act
      const event = clickOn({
        ...searchResult,
        metadataKey: 'Temperature Unit'
      });

      // Assert
      expect(event.nodeSourceType).toBe('THINGNODE');
      expect(event.node.thingNodeId).toBe('root.plantA');
      expect(event.node.metadataKey).toBe('Temperature Unit');
    });

    it('should wire a source without metadataKey directly, whatever its type', () => {
      // Act
      const event = clickOn(searchResult);

      // Assert
      expect(event.nodeSourceType).toBe('SOURCE');
      expect(event.node.id).toBe('root.plantA.plant_temperature_unit');
    });
  });
});
