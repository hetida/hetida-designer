import { HttpClient } from '@angular/common/http';
import { ComponentFixture, TestBed, waitForAsync } from '@angular/core/testing';
import { MatDialog } from '@angular/material/dialog';
import { MockStore, provideMockStore } from '@ngrx/store/testing';
import { of } from 'rxjs';
import { BasicTestModule } from 'src/app/basic-test.module';
import { TransformationActionService } from 'src/app/service/transformation/transformation-action.service';
import { TabItemService } from 'src/app/service/tab-item/tab-item.service';
import { HomeTabComponent } from './home-tab.component';
import { selectHashedTransformationLookupById } from 'src/app/store/transformation/transformation.selectors';
import { ImportTrafosButtonComponent } from '../import-trafo/import-trafos-button.component';
import { ImportDialogComponent } from '../import-trafo/import-trafo-dialog.component';
import { ConfigService } from 'src/app/service/configuration/config.service';
import { McpSetupDialogComponent } from '../mcp-setup-dialog/mcp-setup-dialog.component';

describe('HomeTabComponent', () => {
  let component: HomeTabComponent;
  let fixture: ComponentFixture<HomeTabComponent>;

  const mockTransformationActionService = jasmine.createSpy();
  const mockTabItemService = jasmine.createSpy();
  const httpClientSpy = jasmine.createSpyObj('HttpClient', ['get']);
  const mockMatDialog = jasmine.createSpyObj('MatDialog', ['open']);
  const mockConfigService = {
    getConfig: () =>
      of({
        apiEndpoint: '/hdapi',
        authEnabled: true,
        authConfig: {
          authority: 'https://auth.example.com/realms/hetida',
          clientId: 'hetida-designer',
          userNameAttribute: 'preferred_username'
        }
      })
  };

  beforeEach(waitForAsync(() => {
    TestBed.configureTestingModule({
      imports: [BasicTestModule],
      providers: [
        provideMockStore(),
        {
          provide: TransformationActionService,
          useValue: mockTransformationActionService
        },
        {
          provide: TabItemService,
          useValue: mockTabItemService
        },
        {
          provide: HttpClient,
          useValue: httpClientSpy
        },
        {
          provide: MatDialog,
          useValue: mockMatDialog
        },
        {
          provide: ConfigService,
          useValue: mockConfigService
        }
      ],
      declarations: [
        HomeTabComponent,
        ImportTrafosButtonComponent,
        ImportDialogComponent
      ]
    }).compileComponents();
  }));

  beforeEach(() => {
    const mockStore = TestBed.inject(MockStore);
    mockStore.overrideSelector(selectHashedTransformationLookupById, {});
    httpClientSpy.get.and.returnValue(of('1.0'));
    fixture = TestBed.createComponent(HomeTabComponent);
    component = fixture.componentInstance;
    fixture.detectChanges();
  });

  it('should create', () => {
    expect(component).toBeTruthy();
  });

  it('opens the MCP setup with the connection values of this instance', () => {
    (
      fixture.nativeElement.querySelector(
        '[data-testid="open-mcp-setup"]'
      ) as HTMLElement
    ).click();
    expect(mockMatDialog.open).toHaveBeenCalledWith(
      McpSetupDialogComponent,
      jasmine.objectContaining({
        data: jasmine.objectContaining({
          url: `${window.location.origin}/hdapi/mcp`,
          authEnabled: true,
          clientId: 'hetida-designer',
          authServerMetadataUrl:
            'https://auth.example.com/realms/hetida/.well-known/openid-configuration'
        })
      })
    );
  });
});
