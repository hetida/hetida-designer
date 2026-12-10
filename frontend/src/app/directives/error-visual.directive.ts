import { Directive, ElementRef, Input, OnInit } from '@angular/core';
import { FormControl } from '@angular/forms';

@Directive({
  selector: '[hdErrorVisual]',
  standalone: false
})
export class ErrorVisualDirective implements OnInit {
  @Input('hdErrorVisual') control: FormControl;

  constructor(private readonly element: ElementRef<HTMLElement>) {}

  public ngOnInit(): void {
    this._setMessageIfControlIsInvalid();
    this.control.statusChanges.subscribe(() =>
      this._setMessageIfControlIsInvalid()
    );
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
              return 'null is not allowed as allowed value';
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
