import { COMMA, ENTER } from '@angular/cdk/keycodes';
import { Component, Input, ViewChild } from '@angular/core';
import { FormControl } from '@angular/forms';
import {
  MatAutocompleteSelectedEvent,
  MatAutocompleteTrigger
} from '@angular/material/autocomplete';
import { MatChipInput } from '@angular/material/chips';
import {
  isBaseTag,
  MAX_TAG_LENGTH,
  tagFromText,
  tagRejection
} from '../../model/tags';

/**
 * Chips with auto-completion for tags
 *
 * Either for the tags of a transformation or for choosing tags to filter by. Only the former
 * allows new tags, and there the reserved base tag can neither be added nor removed.
 */
@Component({
  selector: 'hd-tag-input',
  templateUrl: './tag-input.component.html',
  styleUrls: ['./tag-input.component.scss'],
  standalone: false
})
export class TagInputComponent {
  @Input({ required: true })
  control: FormControl<string[]>;

  /**
   * The tags in use, in the order they are offered
   */
  @Input()
  tagsInUse: string[] = [];

  /**
   * Whether this only chooses from the tags in use
   */
  @Input()
  filter = false;

  @Input()
  testIdSuffix = '';

  @ViewChild(MatAutocompleteTrigger)
  private readonly autocompleteTrigger: MatAutocompleteTrigger;

  @ViewChild(MatChipInput)
  private readonly chipInput: MatChipInput;

  readonly _separatorKeyCodes = [ENTER, COMMA] as const;

  readonly _maxTagLength = MAX_TAG_LENGTH;

  // No form control, since the auto-completion inside of a chip grid does not clear the input
  // when the value of its form control is cleared.
  private text = '';

  /**
   * Why the entered text was not added, if it was not
   */
  _rejection: string | null = null;

  get _tags(): string[] {
    return this.control.value ?? [];
  }

  get _suggestions(): string[] {
    const text = this.text.trim().normalize('NFC').toLowerCase();
    return this.tagsInUse.filter(
      tag =>
        !this._tags.includes(tag) &&
        (this.filter || !isBaseTag(tag)) &&
        tag.toLowerCase().includes(text)
    );
  }

  /**
   * The tag the entered text would add if no transformation has it yet, otherwise null
   */
  get _newTag(): string | null {
    const tag = this._tagFromText();
    return this.filter ||
      tag === '' ||
      this._knownTags.includes(tag) ||
      tagRejection(tag) !== null
      ? null
      : tag;
  }

  _onInput(event: Event): void {
    this.text = (event.target as HTMLInputElement).value;
    this._rejection = null;
  }

  _isRemovable(tag: string): boolean {
    return this.filter || !isBaseTag(tag);
  }

  _remove(tag: string): void {
    this.control.setValue(this._tags.filter(otherTag => otherTag !== tag));
  }

  _select(event: MatAutocompleteSelectedEvent): void {
    this._add(event.option.value);
  }

  _onSeparatorKey(): void {
    if (
      this.autocompleteTrigger.panelOpen &&
      this.autocompleteTrigger.activeOption
    ) {
      return; // the key selects this option instead of adding the incomplete text
    }
    this.addEnteredText();
  }

  /**
   * Adds the text entered, but not yet added as a tag, e.g. when saving without pressing enter.
   * Returns whether there is none left. Otherwise the reason is shown.
   */
  addEnteredText(): boolean {
    const tag = this._tagFromText();
    if (tag === '') {
      this.clearText();
      return true;
    }
    if (this.filter) {
      if (this.tagsInUse.includes(tag)) {
        this._add(tag);
      }
      return true;
    }
    this._rejection = tagRejection(tag);
    if (this._rejection !== null) {
      return false; // the text stays to be corrected
    }
    this._add(tag);
    return true;
  }

  private get _knownTags(): string[] {
    // the tags already chosen first, so that no second spelling of them is added
    return [...this._tags, ...this.tagsInUse];
  }

  private _tagFromText(): string {
    return tagFromText(this.text, this._knownTags);
  }

  private _add(tag: string): void {
    this._rejection = null;
    this.clearText();
    if (!this._tags.includes(tag)) {
      this.control.setValue([...this._tags, tag]);
    }
  }

  private clearText(): void {
    this.text = '';
    this.chipInput.clear();
  }
}
