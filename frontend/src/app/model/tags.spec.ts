import { tagFromText, tagRejection } from './tags';

describe('Tags', () => {
  it('should take the spelling of an existing tag', () => {
    expect(tagFromText(' report ', ['Report'])).toBe('Report');
    expect(tagFromText('PRÜFUNG', ['Prüfung'])).toBe('Prüfung');
    // an umlaut consisting of two characters
    expect(tagFromText('Pru\u0308fung', [])).toBe('Prüfung');
  });

  it('should prefer the exact tag if there are several spellings', () => {
    expect(tagFromText('report', ['Report', 'report'])).toBe('report');
  });

  it('should keep the text if there is no such tag', () => {
    expect(tagFromText('Reports', ['Report'])).toBe('Reports');
    expect(tagFromText('  ', ['Report'])).toBe('');
  });

  ['Report', 'Prüfung', 'Größe_1', 'a.b-c', '2026', 'x'.repeat(30)].forEach(
    tag =>
      it(`should allow the tag "${tag}"`, () => {
        expect(tagRejection(tag)).toBeNull();
      })
  );

  [
    ['base', 'reserved'],
    ['BASE', 'reserved'],
    ['two words', 'no spaces'],
    ['a/b', 'letters, digits'],
    ['"quoted"', 'letters, digits'],
    ['x'.repeat(31), 'at most 30']
  ].forEach(([tag, reason]) =>
    it(`should reject the tag ${tag}`, () => {
      expect(tagRejection(tag)).toContain(reason);
    })
  );
});
