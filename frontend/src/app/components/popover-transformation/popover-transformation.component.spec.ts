import {
  provideHttpClient,
  withInterceptorsFromDi
} from '@angular/common/http';
import { ComponentFixture, TestBed, waitForAsync } from '@angular/core/testing';
import { FormsModule, ReactiveFormsModule } from '@angular/forms';
import { MatAutocompleteModule } from '@angular/material/autocomplete';
import { MatDividerModule } from '@angular/material/divider';
import { MatFormFieldModule } from '@angular/material/form-field';
import { MatIconModule } from '@angular/material/icon';
import { MatInputModule } from '@angular/material/input';
import { StoreModule } from '@ngrx/store';
import { NgHetidaFlowchartModule } from 'ng-hetida-flowchart';
import { appReducers } from 'src/app/store/app.reducers';
import { PopoverTransformationComponent } from './popover-transformation.component';
import { RouterModule } from '@angular/router';
import { TransformationType } from 'src/app/enums/transformation-type';
import { Transformation } from 'src/app/model/transformation';

describe('PopoverTransformationComponent', () => {
  let component: PopoverTransformationComponent;
  let fixture: ComponentFixture<PopoverTransformationComponent>;

  beforeEach(waitForAsync(() => {
    TestBed.configureTestingModule({
      declarations: [PopoverTransformationComponent],
      imports: [
        MatIconModule,
        NgHetidaFlowchartModule,
        MatDividerModule,
        MatFormFieldModule,
        MatInputModule,
        FormsModule,
        ReactiveFormsModule,
        MatAutocompleteModule,
        StoreModule.forRoot(appReducers),
        RouterModule.forRoot([])
      ],
      providers: [provideHttpClient(withInterceptorsFromDi())]
    }).compileComponents();
  }));

  beforeEach(() => {
    fixture = TestBed.createComponent(PopoverTransformationComponent);
    component = fixture.componentInstance;
    fixture.detectChanges();
  });

  it('should create', () => {
    expect(component).toBeTruthy();
  });

  it('should show the tags in a higher popover, if there are any', () => {
    const show = (tags: string[]) => {
      component.transformation = {
        id: 'mockId',
        type: TransformationType.COMPONENT,
        tags
      } as Transformation;
      component.showPopoverData = {
        itemId: 'mockId',
        posX: 0,
        posY: 0,
        extendRight: true,
        showPreview: false,
        visible: true
      };
      fixture.changeDetectorRef.markForCheck();
      fixture.detectChanges();
      return {
        height: parseInt(component.displayHeight, 10),
        tags: fixture.nativeElement.querySelector('#tags')?.value
      };
    };

    const withoutTags = show([]);
    const withTags = show(['Report', 'Wasser']);

    expect(withoutTags.tags).toBeUndefined();
    expect(withTags.tags).toBe('Report, Wasser');
    expect(withTags.height).toBeGreaterThan(withoutTags.height);
  });
});
