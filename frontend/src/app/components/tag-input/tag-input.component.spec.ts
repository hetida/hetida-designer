import { ComponentFixture, TestBed } from '@angular/core/testing';
import { FormControl } from '@angular/forms';
import { BasicTestModule } from 'src/app/basic-test.module';
import { TagInputComponent } from './tag-input.component';

describe('TagInputComponent', () => {
  let fixture: ComponentFixture<TagInputComponent>;
  let component: TagInputComponent;
  let input: HTMLInputElement;

  const create = (inputs: {
    tags?: string[];
    tagsInUse?: string[];
    filter?: boolean;
    disabled?: boolean;
  }) => {
    fixture = TestBed.createComponent(TagInputComponent);
    component = fixture.componentInstance;
    component.control = new FormControl({
      value: inputs.tags ?? [],
      disabled: inputs.disabled ?? false
    });
    component.tagsInUse = inputs.tagsInUse ?? [];
    component.filter = inputs.filter ?? false;
    component.testIdSuffix = 'test';
    fixture.detectChanges();
    input = fixture.nativeElement.querySelector('input');
  };

  const enter = (text: string) => {
    input.focus();
    input.dispatchEvent(new Event('focusin'));
    input.value = text;
    input.dispatchEvent(new Event('input'));
    fixture.detectChanges();
  };

  const press = (key: string, keyCode: number) => {
    const event = new KeyboardEvent('keydown', { key, bubbles: true });
    Object.defineProperty(event, 'keyCode', { get: () => keyCode });
    input.dispatchEvent(event);
    fixture.detectChanges();
  };
  const pressEnter = () => press('Enter', 13);
  const pressArrowDown = () => press('ArrowDown', 40);

  const options = (): HTMLElement[] =>
    Array.from(document.querySelectorAll('mat-option'));
  const optionTexts = () => options().map(option => option.textContent.trim());
  const rejection = (): string | undefined =>
    fixture.nativeElement.querySelector('[role="alert"]')?.textContent.trim();
  const removeButtons = (): HTMLElement[] =>
    Array.from(fixture.nativeElement.querySelectorAll('.mat-mdc-chip-remove'));

  beforeEach(() => {
    TestBed.configureTestingModule({
      imports: [BasicTestModule],
      declarations: [TagInputComponent]
    });
  });

  afterEach(() => fixture.destroy());

  describe('for the tags of a transformation', () => {
    it('should add a new tag with enter and clear the input', () => {
      create({ tags: ['daily'] });
      enter('Prüfung');
      pressEnter();

      expect(component.control.value).toEqual(['daily', 'Prüfung']);
      expect(input.value).toBe('');
    });

    it('should suggest matching tags in use which are not chosen yet, but not the base tag', () => {
      create({
        tags: ['Report'],
        tagsInUse: ['base', 'Report', 'Weekly-Report', 'daily']
      });
      enter('');
      expect(optionTexts()).toEqual(['Weekly-Report', 'daily']);

      enter('rep');
      expect(optionTexts()).toEqual(['Weekly-Report', 'Add new tag "rep"']);
    });

    it('should only add the suggestion when it is clicked, not the incomplete text', () => {
      create({ tagsInUse: ['Report'] });
      enter('rep');
      options()[0].click();
      fixture.detectChanges();

      expect(component.control.value).toEqual(['Report']);
      expect(input.value).toBe('');
    });

    it('should only add the suggestion chosen with the keyboard', () => {
      create({ tagsInUse: ['Report'] });
      enter('rep');
      pressArrowDown();
      expect(options()[0].className).toContain('mat-mdc-option-active');
      pressEnter();

      expect(component.control.value).toEqual(['Report']);
      expect(input.value).toBe('');
    });

    it('should take the spelling of a tag in use', () => {
      create({ tagsInUse: ['Report'] });
      enter('report');
      expect(optionTexts()).toEqual(['Report']);
      pressEnter();

      expect(component.control.value).toEqual(['Report']);
    });

    it('should not add a tag twice', () => {
      create({ tags: ['Report'] });
      enter('report');
      pressEnter();

      expect(component.control.value).toEqual(['Report']);
      expect(input.value).toBe('');
      expect(rejection()).toBeUndefined();
    });

    it('should show why a text cannot be added until it is changed', () => {
      create({});
      enter('two words');
      expect(optionTexts()).toEqual([]);
      pressEnter();

      expect(component.control.value).toEqual([]);
      expect(input.value).toBe('two words');
      expect(rejection()).toContain('no spaces');

      enter('two-words');
      expect(rejection()).toBeUndefined();
    });

    it('should neither add nor remove the base tag', () => {
      create({ tagsInUse: ['base'] });
      enter('Base');
      expect(optionTexts()).toEqual([]);
      pressEnter();
      expect(component.control.value).toEqual([]);
      expect(rejection()).toContain('reserved');
      fixture.destroy();

      create({ tags: ['base', 'Report'] });
      expect(removeButtons().map(b => b.getAttribute('aria-label'))).toEqual([
        'remove Report'
      ]);
    });

    it('should remove a tag', () => {
      create({ tags: ['daily', 'Report'] });
      removeButtons()[0].click();
      fixture.detectChanges();

      expect(component.control.value).toEqual(['Report']);
    });

    it('should tell whether the entered text could be added', () => {
      create({});
      expect(component.addEnteredText()).toBeTrue();
      enter('Report');
      expect(component.addEnteredText()).toBeTrue();
      enter('a b');
      expect(component.addEnteredText()).toBeFalse();
      expect(component.control.value).toEqual(['Report']);
    });

    it('should not be editable if the control is disabled', () => {
      create({ tags: ['Report'], disabled: true });
      expect(removeButtons()).toEqual([]);
      expect(input.disabled).toBeTrue();
    });
  });

  describe('as filter', () => {
    it('should also offer the base tag, but no new tags', () => {
      create({ tagsInUse: ['base', 'Report'], filter: true });
      enter('');
      expect(optionTexts()).toEqual(['base', 'Report']);

      enter('unknown');
      expect(optionTexts()).toEqual([]);
      pressEnter();
      expect(component.control.value).toEqual([]);
    });

    it('should add the first suggestion with enter', async () => {
      create({ tagsInUse: ['base', 'Report'], filter: true });
      enter('rep');
      await fixture.whenStable(); // the first option becomes active asynchronously
      fixture.detectChanges();
      pressEnter();

      expect(component.control.value).toEqual(['Report']);
    });

    it('should allow to remove the base tag', () => {
      create({ tags: ['base'], filter: true });
      removeButtons()[0].click();

      expect(component.control.value).toEqual([]);
    });
  });
});
