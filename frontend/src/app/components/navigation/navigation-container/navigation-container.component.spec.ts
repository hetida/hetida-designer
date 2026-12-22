import { ComponentFixture, TestBed, waitForAsync } from '@angular/core/testing';
import { FormsModule, ReactiveFormsModule } from '@angular/forms';
import { BrowserAnimationsModule } from '@angular/platform-browser/animations';
import { provideMockStore } from '@ngrx/store/testing';
import { of } from 'rxjs';
import { BasicTestModule } from 'src/app/basic-test.module';
import { RevisionState } from 'src/app/enums/revision-state';
import { TransformationType } from 'src/app/enums/transformation-type';
import { TransformationActionService } from 'src/app/service/transformation/transformation-action.service';
import { TransformationService } from 'src/app/service/transformation/transformation.service';
import { AuthService } from '../../../auth/auth.service';
import { TabItemService } from '../../../service/tab-item/tab-item.service';
import { NavigationCategoryComponent } from '../navigation-category/navigation-category.component';
import { TagInputComponent } from '../../tag-input/tag-input.component';
import { NavigationItemComponent } from '../navigation-item/navigation-item.component';
import { NavigationContainerComponent } from './navigation-container.component';
import { Transformation } from '../../../model/transformation';

describe('NavigationContainerComponent', () => {
  let component: NavigationContainerComponent;
  let fixture: ComponentFixture<NavigationContainerComponent>;

  const transformation = (
    name: string,
    type: TransformationType,
    tags: string[]
  ) =>
    ({
      id: name,
      name,
      type,
      tags,
      category: 'Checks',
      version_tag: '1.0.0',
      state: RevisionState.RELEASED
    }) as Transformation;
  const transformations = [
    transformation('workflow', TransformationType.WORKFLOW, ['Report']),
    transformation('component', TransformationType.COMPONENT, [
      'Report',
      'Wasser'
    ]),
    transformation('untagged', TransformationType.COMPONENT, [])
  ];

  const mockTransformationService = jasmine.createSpyObj<TransformationService>(
    'TransformationService',
    ['fetchAllTransformations']
  );

  const mockAuthService = jasmine.createSpyObj<AuthService>('AuthService', {
    isAuthenticated$: of(true)
  });

  const mockTransformationActionService = jasmine.createSpy();

  beforeEach(waitForAsync(() => {
    TestBed.configureTestingModule({
      imports: [
        FormsModule,
        ReactiveFormsModule,
        BasicTestModule,
        BrowserAnimationsModule
      ],
      declarations: [
        NavigationContainerComponent,
        NavigationCategoryComponent,
        NavigationItemComponent,
        TagInputComponent
      ],
      providers: [
        provideMockStore({
          initialState: {
            tabItems: { ids: [], entities: {}, activeTabItemId: null },
            transformations: {
              loaded: true,
              ids: transformations.map(({ id }) => id),
              entities: Object.fromEntries(
                transformations.map(entity => [entity.id, entity])
              )
            }
          }
        }),
        {
          provide: TransformationService,
          useValue: mockTransformationService
        },
        {
          provide: TransformationActionService,
          useValue: mockTransformationActionService
        },
        { provide: TabItemService, useValue: {} },
        {
          provide: AuthService,
          useValue: mockAuthService
        }
      ]
    }).compileComponents();
  }));

  beforeEach(() => {
    fixture = TestBed.createComponent(NavigationContainerComponent);
    component = fixture.componentInstance;
    fixture.detectChanges();
  });

  afterEach(() => {
    fixture.destroy();
  });

  const shownNames = () =>
    Object.values(component.transformationsByCategory)
      .flat()
      .map(({ name }) => name);
  const byTestId = (testId: string): HTMLElement | null =>
    fixture.nativeElement.querySelector(
      `[data-testid="${testId}-navigation-container"]`
    );
  const isAddButtonShown = (type: string) => byTestId(`add ${type}`) !== null;
  const click = (element: HTMLElement) => {
    element.click();
    fixture.detectChanges();
  };

  it('should create', () => {
    expect(component).toBeTruthy();
  });

  it('should show components and workflows together by default', () => {
    expect(shownNames()).toEqual(['component', 'untagged', 'workflow']);
    expect(isAddButtonShown('workflow')).toBeTrue();
    expect(isAddButtonShown('component')).toBeTrue();
  });

  it('should only show workflows or components if chosen', () => {
    click(byTestId('workflows').querySelector('button'));
    expect(shownNames()).toEqual(['workflow']);
    expect(isAddButtonShown('workflow')).toBeTrue();
    expect(isAddButtonShown('component')).toBeFalse();

    click(byTestId('components').querySelector('button'));
    expect(shownNames()).toEqual(['component', 'untagged']);
    expect(isAddButtonShown('workflow')).toBeFalse();
    expect(isAddButtonShown('component')).toBeTrue();
  });

  it('should filter by any or all of the chosen tags', () => {
    component.tagFilter.setValue(['Report']);
    fixture.detectChanges();
    expect(shownNames()).toEqual(['component', 'workflow']);
    expect(byTestId('tag-conjunction')).toBeNull();

    component.tagFilter.setValue(['Report', 'Wasser']);
    fixture.detectChanges();
    expect(shownNames()).toEqual(['component', 'workflow']);

    const [, all] = Array.from(
      byTestId('tag-conjunction').querySelectorAll('button')
    );
    click(all);
    expect(shownNames()).toEqual(['component']);
  });

  it('should render the entries of a category only once it is opened', async () => {
    const items = () =>
      fixture.nativeElement.querySelectorAll('hd-navigation-item').length;
    expect(items()).toBe(0);

    click(fixture.nativeElement.querySelector('mat-expansion-panel-header'));
    await fixture.whenStable();
    expect(items()).toBe(3);
  });
});
