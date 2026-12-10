import {
  Directive,
  ElementRef,
  Input,
  OnChanges,
  OnDestroy,
  SimpleChanges
} from '@angular/core';
import { FormControl } from '@angular/forms';
import { Subscription } from 'rxjs';

@Directive({
  selector: '[hdErrorVisual]',
  standalone: false
})
export class ErrorVisualDirective implements OnChanges, OnDestroy {
  @Input('hdErrorVisual') control: FormControl;

  private _statusSubscription: Subscription | undefined;

  constructor(private readonly element: ElementRef<HTMLElement>) {}

  /**
   * Follows the bound form control, also if it is replaced by another one, e.g. when the
   * form of a dialog is set up again while its rendered elements are reused
   */
  public ngOnChanges(changes: SimpleChanges): void {
    if (!('control' in changes)) {
      return;
    }
    this._statusSubscription?.unsubscribe();
    this._statusSubscription = undefined;
    if (!this.control) {
      return;
    }
    this._setMessageIfControlIsInvalid();
    this._statusSubscription = this.control.statusChanges.subscribe(() =>
      this._setMessageIfControlIsInvalid()
    );
  }

  public ngOnDestroy(): void {
    this._statusSubscription?.unsubscribe();
  }

  private _setMessageIfControlIsInvalid(): void {
    if (this.control.status === 'VALID') {
      this.element.nativeElement.style.visibility = 'none';
    } else {
      this.element.nativeElement.style.visibility = 'visible';
      const errorString = Object.entries(this.control.errors ?? '')
        .map(([error, details]) => {
          switch (error) {
            case 'pythonIdentifier':
              return 'Not a valid python identifier';
            case 'pythonKeywordBlacklist':
              return 'Is a python keyword';
            case 'revisionTag':
              return 'Tag is not unique';
            case 'uniqueValue':
              return 'Name is not unique';
            case 'required':
              return 'Cannot be empty';
            case 'maxlength':
              return `Too many characters (max. ${details.requiredLength})`;
            case 'noBooleanValue':
              return 'Enter a boolean value';
            case 'noIntegerValue':
              return 'Enter a integer value';
            case 'noFloatValue':
              return 'Enter a float value';
            case 'notOnlyWhitespaces':
              return 'At least one non-whitespace character required';
            case 'allowedChars':
              return 'Some of these characters are invalid';
            case 'noEnumValues':
              return 'Add at least one allowed value';
            case 'nullEnumValue':
              return '"null" stands for None and cannot be an allowed value';
            case 'noEnumValue':
              return 'Select one of the allowed values';
            default:
              return `Unknown error: ${error}`;
          }
        })
        .join('. ');
      this.element.nativeElement.innerText = errorString;
    }
  }
}
