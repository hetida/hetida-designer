import { Component, Input } from '@angular/core';
import { ComponentFixture, TestBed } from '@angular/core/testing';
import {
  FormControl,
  FormGroup,
  ReactiveFormsModule,
  Validators
} from '@angular/forms';
import { ErrorVisualDirective } from './error-visual.directive';

describe('ErrorVisualDirective', () => {
  let fixture: ComponentFixture<TestComponent>;

  @Component({
    template: ` <form [formGroup]="formGroup">
      <input formControlName="name" matInput type="text" />
      <mat-error id="error" [hdErrorVisual]="formGroup.get('name')"></mat-error>
    </form>`,
    standalone: false
  })
  class TestComponent {
    @Input()
    public formGroup: FormGroup;
  }

  beforeEach(() => {
    TestBed.configureTestingModule({
      declarations: [TestComponent, ErrorVisualDirective],
      imports: [ReactiveFormsModule]
    });
    fixture = TestBed.createComponent(TestComponent);
  });

  it('should be invisible if form control is valid', () => {
    fixture.componentInstance.formGroup = new FormGroup({
      name: new FormControl('valid name', Validators.required)
    });
    fixture.detectChanges();
    const errorElement: HTMLElement =
      fixture.debugElement.nativeElement.querySelector('#error');
    expect(errorElement.style.visibility).toBe('');
  });

  it('should be visible if form control is invalid', () => {
    fixture.componentInstance.formGroup = new FormGroup({
      name: new FormControl('', Validators.required)
    });
    fixture.detectChanges();
    const errorElement: HTMLElement =
      fixture.debugElement.nativeElement.querySelector('#error');
    expect(errorElement.style.visibility).toBe('visible');
  });

  it('should show error text if form control is invalid', () => {
    fixture.componentInstance.formGroup = new FormGroup({
      name: new FormControl('', Validators.required)
    });
    fixture.detectChanges();
    const errorElement: HTMLElement =
      fixture.debugElement.nativeElement.querySelector('#error');
    expect(errorElement.innerText).toBe('Cannot be empty');
  });

  it('should show the errors of a replaced form control', () => {
    // as after the form of a dialog is set up again, reusing the rendered elements
    const oldControl = new FormControl('', Validators.required);
    fixture.componentInstance.formGroup = new FormGroup({ name: oldControl });
    fixture.detectChanges();
    const errorElement: HTMLElement =
      fixture.debugElement.nativeElement.querySelector('#error');
    expect(errorElement.innerText).toBe('Cannot be empty');

    const newControl = new FormControl('', Validators.maxLength(3));
    fixture.componentInstance.formGroup = new FormGroup({ name: newControl });
    fixture.detectChanges();

    newControl.setValue('too long');
    expect(errorElement.innerText).toBe('Too many characters (max. 3)');

    // the replaced control no longer changes the error text
    oldControl.setValue('');
    expect(errorElement.innerText).toBe('Too many characters (max. 3)');
  });
});
